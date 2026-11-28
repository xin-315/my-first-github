"""Course guide generation with real protocol envelopes and isolated provider transport."""

import asyncio
import base64
import copy
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

from backend.app.models.workspace import GuideOverview, GuideSection, ModelConfig
from backend.app.services import workspace_ai, workspace_guide
from backend.app.services.workspace_store import WorkspaceStore
from tests.test_workspace import course, pptx, register, upload

KEY = 'test-only-user-key-never-persist'
CONFIG = {'progressive': False, 'model_config_override': {'api_key': KEY, 'api_url': 'https://llm.example/v1', 'model': 'student-model'}}


@pytest.fixture(autouse=True)
def isolate_existing_draft_review_protocol(monkeypatch):
    """These tests isolate drafting/review; curriculum has its own full-pipeline suite."""
    async def already_planned(*args, **kwargs):
        return
    monkeypatch.setattr(workspace_guide, 'prepare_curriculum', already_planned)


def section_output(sources):
    ids = list(dict.fromkeys(source['id'] for source in sources))
    return dict(title_zh='概念与应用', title_en='Concepts and applications', summary_zh='整理上传资料中的知识。',
                summary_en='Knowledge from the uploaded material.', points=[dict(
                    title_zh='课件概念', title_en='Source concept', explanation_zh='依据原文解释定义和适用条件。',
                    explanation_en='Explain the definition and conditions using the source.',
                    takeaway_zh='对照课件理解条件。', takeaway_en='Check conditions in the source.',
                    pitfalls_zh='公式布局请核对原页。', pitfalls_en='Check formula layout in the original page.', source_ids=ids)],
                coverage=[dict(source_id=id, disposition='knowledge', note_zh='本页正文已处理。',
                               note_en='Page content has been processed.') for id in ids],
                learning_layers=[dict(stage=stage, goal_zh='理解资料中的概念。', goal_en='Understand the source concept.',
                    activity_zh='对照原文完成练习。', activity_en='Study and practise using the source.',
                    question_zh='这个概念有哪些适用条件？', question_en='What conditions apply?', source_ids=ids)
                    for stage in ['foundation', 'connections', 'application', 'reflection']])


def review_output():
    return dict(summary_zh='已对照资料检查教学内容，仍需结合原文核对。', summary_en='Checked against the source; review the original.',
        checks=[dict(aspect=aspect, result='pass', note_zh='模型检查未发现不一致。', note_en='No inconsistency found by the model.')
                for aspect in ['source_alignment', 'symbols', 'solution_steps', 'learning_path']], revised_section=None)


def overview_output():
    return dict(summary_zh='课程概念及相互联系。', summary_en='Course concepts and their connections.',
                prerequisites_zh=['先理解定义。'], prerequisites_en=['Understand the definitions first.'],
                review_checklist_zh=['复述概念并核对适用条件。'], review_checklist_en=['Explain concepts and check their conditions.'])


@pytest.mark.parametrize('model,optimized', [
    ('gpt-6.1-sol', True), ('gpt-6.2-sol', True), ('gpt-6.2-sol-2026-11-01', True),
    ('gpt-6.3-sol', False), ('prefix-gpt-6.2-sol', False), ('student-model', False)])
def test_guide_latency_parameters_are_limited_to_supported_alias_candidates(monkeypatch, model, optimized):
    original = httpx.AsyncClient
    received = []
    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'
    def respond(request):
        received.append(json.loads(request.content))
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(overview_output())}}],
                                       'usage': {'prompt_tokens': 100, 'completion_tokens': 40,
                                                 'completion_tokens_details': {'reasoning_tokens': 12},
                                                 'prompt_tokens_details': {'cached_tokens': 20}}})
    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(respond)))
    record = {}
    asyncio.run(workspace_ai.call_json('Summarize', [], GuideOverview,
        ModelConfig(api_key=KEY, api_url='https://llm.example/v1', model=model), optimize_latency=True, telemetry=record))
    payload = received[0]
    prompt = json.loads(payload['messages'][1]['content'])
    compact = prompt['output_schema']
    assert compact['properties']['summary_zh']['maxLength'] == 2200
    assert 'summary_zh' in compact['required']
    assert 'title' not in compact['properties']['summary_zh']
    if optimized:
        assert payload['reasoning_effort'] == 'low' and payload['response_format'] == {'type': 'json_object'}
        assert payload['max_completion_tokens'] == 10000
        assert 'temperature' not in payload and 'max_tokens' not in payload
    else:
        assert 'reasoning_effort' not in payload and 'response_format' not in payload
        assert payload['max_tokens'] == 6000
    assert record['completion_tokens'] == 40 and record['prompt_tokens'] == 100
    assert record['reasoning_tokens'] == 12 and record['cached_input_tokens'] == 20
    assert record['prompt_characters'] > 0
    assert KEY not in str(record)


def test_model_sources_remove_only_exact_duplicate_parser_text():
    blocks = [dict(id='p1:b1', kind='section_header', text='条件概率'),
              dict(id='p1:b2', kind='text', text='必须明确条件事件的概率大于零。'),
              dict(id='p1:b3', kind='formula', text=r'P(A \mid B)=P(A \cap B)/P(B)'),
              dict(id='p1:b4', kind='formula', text='B', inline=True)]
    text = '\n\n'.join(r'\[' + b['text'] + r'\]' if b['kind'] == 'formula' else b['text']
                         for b in blocks if not b.get('inline'))
    sources = [dict(id='p1', text=text, blocks=blocks),
               dict(id='p2', text='Only plain text'),
               dict(id='p3', text=text + '\nExtra source text', blocks=blocks),
               dict(id='p4', text='Important page', blocks=[])]
    original = copy.deepcopy(sources)
    request_sources = workspace_guide.model_sources(sources)
    assert sources == original
    assert request_sources[0]['text'] == '' and request_sources[0]['text_in_blocks'] is True
    assert request_sources[0]['blocks'] == original[0]['blocks']  # Includes inline formula evidence.
    assert request_sources[1:] == original[1:]  # No loss when reconstruction is incomplete.
    assert len(json.dumps(request_sources, ensure_ascii=False)) < len(json.dumps(sources, ensure_ascii=False))


def test_short_citations_round_trip_without_rewriting_text_or_inventing_ids():
    sources = [dict(id='owned-material:p1', text='First definition', blocks=[
        dict(id='owned-material:p1:b1', kind='text', text='First definition')]),
        dict(id='owned-material:p2', text='Conditions', blocks=[
        dict(id='owned-material:p2:b1', kind='text', text='Conditions')])]
    evidence = workspace_guide.GuideEvidence(sources)
    assert [s['id'] for s in evidence.sources] == ['s1', 's2']
    assert [s['blocks'][0]['id'] for s in evidence.sources] == ['b1', 'b2']
    draft = dict(source_id='owned-material:p1', source_ids=['owned-material:p1', 'owned-material:p2'],
        points=[dict(source_ids=['owned-material:p2'], source_block_ids=['owned-material:p2:b1'],
                     explanation_zh='Quoted literal owned-material:p1 stays unchanged.')],
        formulas=[dict(source_ids=['owned-material:p1'], source_block_ids=['owned-material:p1:b1'], latex=r'P(A \mid B)')],
        page_images=[dict(source_id='owned-material:p2', data_url='data:image/png;base64,AA==', figure_id='original-figure')])
    original = copy.deepcopy(draft)
    encoded = evidence.references(draft)
    assert encoded['points'][0]['source_block_ids'] == ['b2']
    assert encoded['page_images'][0]['source_id'] == 's2'
    assert evidence.references(encoded, decode=True) == draft == original
    assert evidence.references(dict(source_ids=['s99'], source_block_ids=['b99']), decode=True) == dict(source_ids=['s99'], source_block_ids=['b99'])


def test_short_citations_keep_repeated_page_and_block_identities():
    source = dict(id='course:p1', text='Definition', blocks=[dict(id='course:p1:b1', kind='text', text='Definition')])
    evidence = workspace_guide.GuideEvidence([dict(source, segment=1), dict(source, segment=2)])
    assert [s['id'] for s in evidence.sources] == ['s1', 's1']
    assert [s['blocks'][0]['id'] for s in evidence.sources] == ['b1', 'b1']


@pytest.mark.parametrize('status,error,attempts', [
    (400, {'param': 'reasoning_effort', 'code': 'unsupported_parameter'}, 2),
    (422, {'message': 'Unsupported value for response_format'}, 2),
    (400, {'param': 'max_completion_tokens', 'message': 'This parameter is not supported'}, 2),
    (400, {'message': 'Bad source content'}, 1),
    (401, {'param': 'reasoning_effort', 'code': 'unsupported_parameter'}, 1),
    (429, {'param': 'reasoning_effort', 'code': 'unsupported_parameter'}, 1),
])
def test_latency_negotiation_retries_only_explicit_parameter_rejections(monkeypatch, status, error, attempts):
    original_client, payloads = httpx.AsyncClient, []

    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'

    def respond(request):
        payloads.append(json.loads(request.content))
        if len(payloads) == 1:
            return httpx.Response(status, json={'error': dict(error, private=KEY)})
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(overview_output())}}]})

    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original_client(**kwargs, transport=httpx.MockTransport(respond)))
    record = {}
    run = workspace_ai.call_json('Summarize', [], GuideOverview,
        ModelConfig(api_key=KEY, api_url='https://llm.example/v1', model='gpt-6.2-sol'), optimize_latency=True, telemetry=record)
    if attempts == 2:
        assert asyncio.run(run)['summary_zh'] == overview_output()['summary_zh']
        assert payloads[0]['reasoning_effort'] == 'low'
        assert 'reasoning_effort' not in payloads[1] and payloads[1]['max_tokens'] == 6000
        assert record['compatibility_fallback'] is True
        assert 'reasoning_effort' not in record and 'json_mode' not in record
    else:
        with pytest.raises(workspace_ai.ModelUnavailable) as caught:
            asyncio.run(run)
        assert KEY not in str(caught.value)
    assert len(payloads) == record['provider_attempts'] == attempts
    assert KEY not in str(record)


def test_latency_negotiation_shares_one_total_deadline(monkeypatch):
    original_client, calls = httpx.AsyncClient, []

    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'

    async def respond(request):
        calls.append(json.loads(request.content))
        await asyncio.sleep(0.03)
        if len(calls) == 1:
            return httpx.Response(400, json={'error': {'param': 'reasoning_effort', 'code': 'unsupported_parameter'}})
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(overview_output())}}]})

    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original_client(**kwargs, transport=httpx.MockTransport(respond)))
    record = {}
    with pytest.raises(workspace_ai.ModelUnavailable, match='超时'):
        asyncio.run(workspace_ai.call_json('Summarize', [], GuideOverview,
            ModelConfig(api_key=KEY, api_url='https://llm.example/v1', model='gpt-6.2-sol'),
            optimize_latency=True, telemetry=record, timeout_seconds=0.05))
    assert len(calls) == 2 and record['failure_kind'] == 'timeout'


def test_schema_diagnostics_do_not_leak_model_content_or_credentials(monkeypatch):
    original = httpx.AsyncClient
    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'
    def respond(request):
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps({'summary_zh': KEY})}, 'finish_reason': 'length'}]})
    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(respond)))
    record = {}
    with pytest.raises(workspace_ai.ModelUnavailable, match='被截断') as error:
        asyncio.run(workspace_ai.call_json('Teach', [], GuideOverview, ModelConfig(**CONFIG['model_config_override']), telemetry=record))
    assert record['output_truncated'] is True and 'missing' in record['validation_types']
    assert 'summary_en' in record['validation_fields']
    assert KEY not in str(error.value) + str(record)


@pytest.fixture
def provider(monkeypatch):
    # This provider exercises the pre-existing drafting/review protocol, including
    # consumers importing the fixture from other test modules.
    async def already_planned(*args, **kwargs):
        return
    monkeypatch.setattr(workspace_guide, 'prepare_curriculum', already_planned)
    monkeypatch.setattr(workspace_guide, 'GUIDE_CONCURRENCY', 1)
    calls = []
    behavior = {'fail_at': None, 'bad_citation': False, 'omit_coverage': False, 'status': 429}
    original_client = httpx.AsyncClient

    async def endpoint(url):
        assert url == CONFIG['model_config_override']['api_url']
        return url + '/chat/completions'

    def respond(request):
        payload = json.loads(request.content)
        data = json.loads(payload['messages'][-1]['content'])
        calls.append(dict(url=str(request.url), auth=request.headers['authorization'], payload=payload, data=data))
        if behavior['fail_at'] == len(calls):
            return httpx.Response(behavior['status'], json={'error': {'message': KEY, 'code': behavior.get('error_code')}})
        title = data['output_schema']['title']
        if title == 'GuideSection':
            result = section_output(data['sources'])
            if behavior.get('teaching_formula'):
                source_id = data['sources'][0]['id']
                result['formulas'] = [dict(name_zh='标准差条件', name_en='Standard deviation condition',
                    latex=r'\sigma>0', meaning_zh='标准差严格为正。', meaning_en='The standard deviation is positive.',
                    conditions_zh='适用于当前正态模型。', conditions_en='For this normal model.',
                    evidence='text', source_ids=[source_id])]
                result['points'][0]['reading_blocks'] = [dict(kind='conditions',
                    text_zh='先检查标准差参数。', text_en='First check the standard deviation.', formula_indices=[0])]
            if behavior['bad_citation']:
                result['points'][0]['source_ids'] = ['invented-page']
            if behavior['omit_coverage']:
                result['coverage'] = result['coverage'][:1]
        elif title == 'GuideDigest':
            result = dict(summary_zh='已合并这些章节的知识要点。', summary_en='Consolidated knowledge from these sections.')
        elif title == 'GuideOverview':
            result = overview_output()
        elif title == 'GuideReview':
            result = copy.deepcopy(behavior.get('review') or review_output())
            if behavior.get('overlong_review_notes', 0):
                behavior['overlong_review_notes'] -= 1
                result['revised_section'] = section_output(data['sources'])
                result['revised_section']['coverage'][0]['note_en'] = 'Reference bibliography. ' * 50
        else:
            result = {'message': 'Connection successful.'}
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(result)}}]})

    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original_client(
        **kwargs, transport=httpx.MockTransport(respond)))
    return calls, behavior


def setup_course(client, pages=5):
    payload, headers = register(client)
    cid = course(client, headers)
    material = upload(client, headers, cid, pptx([f'知识点 {i}\nPrimary key and foreign key topic {i}' for i in range(pages)]), 'chapter.pptx').json()
    return payload, headers, cid, material, f'/api/workspace/courses/{cid}'


def test_guide_uses_own_key_covers_all_sources_and_persists_without_credentials(client, provider, isolated_workspace):
    calls, _ = provider
    _, headers, cid, material, root = setup_course(client)
    started = client.post(root + '/guide', headers=headers, json=CONFIG)
    assert started.status_code == 202
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready'
    assert guide['overview']['summary_en']
    assert guide['total_batches'] == guide['completed_batches'] == 2
    assert {id for section in guide['sections'] for id in section['source_ids']} == {page['id'] for page in material['pages']}
    assert all(call['auth'] == 'Bearer ' + KEY for call in calls)
    assert all(call['url'] == 'https://llm.example/v1/chat/completions' for call in calls)
    assert all(call['payload']['model'] == 'student-model' for call in calls)
    assert len(calls) == 5
    assert 'summary_cache' not in guide and 'fingerprint' not in guide
    persisted = isolated_workspace.guide(cid)
    assert KEY not in json.dumps(persisted)
    assert 'api_key' not in json.dumps(persisted)
    assert WorkspaceStore(isolated_workspace.path).guide(cid)['overview'] == persisted['overview']
    client.post(root + '/guide', headers=headers, json=CONFIG)
    assert len(calls) == 5, 'already completed requests must not spend another model call'


def test_module_formula_paragraph_links_are_requested_reviewed_and_persisted(client, provider, isolated_workspace):
    calls, behavior = provider
    behavior['teaching_formula'] = True
    _, headers = register(client)
    cid = course(client, headers)
    upload(client, headers, cid, pptx(['正态模型的标准差条件：sigma > 0']), 'conditions.pptx')
    root = f'/api/workspace/courses/{cid}'
    assert client.post(root + '/guide', headers=headers, json=CONFIG).status_code == 202
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready'
    section = guide['sections'][0]
    assert section['teaching_schema_version'] == 1
    assert section['points'][0]['reading_blocks'][0]['formula_indices'] == [0]
    assert section['formulas'][0]['latex'] == r'\sigma>0'
    assert isolated_workspace.guide(cid)['sections'][0]['points'][0]['reading_blocks'][0]['formula_indices'] == [0]
    assert 'formula_indices' in calls[0]['data']['task']
    assert 'paragraph' in calls[1]['data']['task']
    assert KEY not in json.dumps(guide)


def test_failed_batch_resumes_without_repeating_saved_batches(client, provider):
    calls, behavior = provider
    _, headers, _, material, root = setup_course(client)
    behavior['fail_at'] = 3
    client.post(root + '/guide', headers=headers, json=CONFIG)
    partial = client.get(root, headers=headers).json()['guide']
    assert partial['status'] == 'partial' and partial['completed_batches'] == 1
    assert len(partial['sections']) == 1
    assert '429' in partial['message'] and KEY not in json.dumps(partial)
    behavior['fail_at'] = None
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready' and len(guide['sections']) == 2
    first_page = material['pages'][0]['id']
    assert sum(first_page in [item.get('id') for item in call['data']['sources']] for call in calls if call['data']['output_schema']['title'] == 'GuideSection') == 1
    assert len(calls) == 6


def test_summary_failure_keeps_all_points_and_only_retries_summary(client, provider):
    calls, behavior = provider
    _, headers, _, _, root = setup_course(client, pages=1)
    behavior['fail_at'] = 3
    client.post(root + '/guide', headers=headers, json=CONFIG)
    partial = client.get(root, headers=headers).json()['guide']
    assert partial['completed_batches'] == partial['total_batches'] == 1
    assert partial['status'] == 'partial'
    behavior['fail_at'] = None
    client.post(root + '/guide', headers=headers, json=CONFIG)
    assert client.get(root, headers=headers).json()['guide']['status'] == 'ready'
    assert [call['data']['output_schema']['title'] for call in calls] == ['GuideSection', 'GuideReview', 'GuideOverview', 'GuideOverview']


def test_review_failure_resumes_persisted_draft_without_extracting_again(client, provider, isolated_workspace):
    calls, behavior = provider
    _, headers, cid, _, root = setup_course(client, pages=1)
    behavior['fail_at'] = 2
    client.post(root + '/guide', headers=headers, json=CONFIG)
    public = client.get(root, headers=headers).json()['guide']
    assert public['status'] == 'failed' and public['sections'] == []
    assert 'pending_section' not in public and KEY not in json.dumps(public)
    persisted = isolated_workspace.guide(cid)
    assert '0' in persisted['pending_sections'] and KEY not in json.dumps(persisted)
    behavior['fail_at'] = None
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready' and guide['sections'][0]['review']['checks']
    assert not isolated_workspace.guide(cid)['pending_sections']
    assert [call['data']['output_schema']['title'] for call in calls] == ['GuideSection', 'GuideReview', 'GuideReview', 'GuideOverview']


def test_overlong_review_note_retries_schema_without_dropping_content_or_redrafting(client, provider, isolated_workspace):
    calls, behavior = provider
    behavior['overlong_review_notes'] = 1
    _, headers, cid, _, root = setup_course(client, pages=1)
    client.post(root + '/guide', headers=headers, json=CONFIG)
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'ready'
    assert [call['data']['output_schema']['title'] for call in calls] == ['GuideSection', 'GuideReview', 'GuideReview', 'GuideOverview']
    assert 'FORMAT RETRY' in calls[2]['data']['task']
    assert 'revised_section.coverage.0.note_en' in calls[2]['data']['task']
    assert saved['sections'][0]['points']
    assert [r['attempt'] for r in saved['request_metrics'] if r['phase'] == 'reviewing'] == [1, 2]
    assert KEY not in json.dumps(saved)


def test_persistently_malformed_review_is_isolated_and_resume_reuses_valid_draft(client, provider, isolated_workspace):
    calls, behavior = provider
    behavior['overlong_review_notes'] = 2
    _, headers, cid, _, root = setup_course(client, pages=9)
    client.post(root + '/guide', headers=headers, json=CONFIG)
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'partial'
    assert saved['completed_batch_indexes'] == [1, 2]
    assert set(saved['batch_errors']) == {'0'} and set(saved['pending_sections']) == {'0'}
    assert 'GuideOverview' not in [call['data']['output_schema']['title'] for call in calls]
    client.post(root + '/guide', headers=headers, json=CONFIG)
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'ready' and saved['completed_batches'] == 3
    assert not saved['batch_errors'] and not saved['pending_sections']
    assert sum(call['data']['output_schema']['title'] == 'GuideSection' for call in calls) == 3


@pytest.mark.parametrize('problem', ['none', 'foreign_source', 'duplicate_checks'])
def test_review_corrections_are_validated_before_publication(client, provider, problem):
    _, behavior = provider
    _, headers, _, material, root = setup_course(client, pages=1)
    section = section_output(material['pages'])
    section['points'][0]['explanation_zh'] = '复核后补全了适用条件。'
    review = review_output()
    review['revised_section'] = section
    if problem == 'foreign_source':
        section['learning_layers'][0]['source_ids'] = ['other-course:p1']
    elif problem == 'duplicate_checks':
        review['checks'][0]['aspect'] = review['checks'][1]['aspect']
    behavior['review'] = review
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    if problem == 'none':
        assert guide['status'] == 'ready'
        assert guide['sections'][0]['points'][0]['explanation_zh'] == section['points'][0]['explanation_zh']
    else:
        assert guide['status'] == 'failed' and guide['sections'] == []


def rich_section():
    return GuideSection.model_validate_json((Path(__file__).parent / 'fixtures/layered_section.json').read_text()).model_dump()


@pytest.mark.parametrize('problem', ['none', 'foreign_source', 'formula_index', 'duplicate', 'missing', 'both'])
def test_review_point_replacements_preserve_draft_and_recheck_evidence(client, provider, isolated_workspace, problem):
    calls, behavior = provider
    _, headers, cid, material, root = setup_course(client, pages=1)
    original = section_output(material['pages'])
    point = copy.deepcopy(original['points'][0])
    point['explanation_zh'] = '复核后补全了定义与适用条件。'
    point['explanation_en'] = 'The definition and conditions were clarified.'
    review = dict(review_output(), point_revisions=[dict(index=0, point=point)])
    if problem == 'foreign_source':
        point['source_ids'] = ['other-course:p1']
    elif problem == 'formula_index':
        point['reading_blocks'] = [dict(kind='conditions', text_zh='适用条件。', text_en='Conditions.', formula_indices=[0])]
    elif problem == 'duplicate':
        review['point_revisions'] *= 2
    elif problem == 'missing':
        review['point_revisions'][0]['index'] = 1
    elif problem == 'both':
        review['revised_section'] = original
    behavior['review'] = review
    client.post(root + '/guide', headers=headers, json=CONFIG)
    saved = isolated_workspace.guide(cid)
    if problem == 'none':
        assert saved['status'] == 'ready'
        section = saved['sections'][0]
        assert section['points'][0]['explanation_zh'] == point['explanation_zh']
        assert section['coverage'] == original['coverage']
        assert section['summary_zh'] == original['summary_zh']
        assert section['learning_layers'] == original['learning_layers']
        assert 'point_revisions' not in section['review']
        assert [c['data']['output_schema']['title'] for c in calls] == ['GuideSection', 'GuideReview', 'GuideOverview']
        assert 'ONLY those complete replacement points' in calls[1]['data']['task']
    else:
        assert saved['status'] == 'failed' and not saved['sections']
        assert saved['pending_sections']['0']['points'][0]['explanation_zh'] == original['points'][0]['explanation_zh']


def test_local_review_changes_leave_every_other_point_and_formula_untouched():
    section = rich_section()
    section['points'].append(copy.deepcopy(section['points'][0]))
    original = copy.deepcopy(section)
    point = copy.deepcopy(section['points'][0])
    point['explanation_zh'] = '仅修正这个知识点。'
    review = dict(review_output(), point_revisions=[dict(index=0, point=point)])
    merged = workspace_guide.apply_review(section, review)
    assert section == original
    assert merged['points'][0] == point
    assert merged['points'][1:] == original['points'][1:]
    assert {k: v for k, v in merged.items() if k != 'points'} == {k: v for k, v in original.items() if k != 'points'}


def test_math_and_solutions_need_actual_page_image_evidence_for_flattened_layout():
    section = rich_section()
    sources = [dict(id='sample:p1', quality={'formula_layout': True})]
    workspace_guide.validate_section(section, sources, {'sample:p1'})
    with pytest.raises(workspace_ai.ModelUnavailable, match='布局尚未核对'):
        workspace_guide.validate_section(section, sources)
    section['formulas'][0]['evidence'] = 'page_image'
    with pytest.raises(workspace_ai.ModelUnavailable, match='未提供的原页图片'):
        workspace_guide.validate_section(section, sources)
    workspace_guide.validate_section(section, sources, {'sample:p1'})
    section['formulas'][0].update(evidence='needs_review', latex='')
    section['worked_examples'][0].update(status='needs_review', steps=[])
    workspace_guide.validate_section(section, sources)


@pytest.mark.parametrize('problem', ['missing_layer', 'duplicate_layer', 'foreign_source', 'empty_formula', 'guessed_formula', 'empty_solution'])
def test_teaching_structure_rejects_incomplete_or_unsupported_content(problem):
    section = rich_section()
    if problem == 'missing_layer':
        section['learning_layers'].pop()
    elif problem == 'duplicate_layer':
        section['learning_layers'][0]['stage'] = 'reflection'
    elif problem == 'foreign_source':
        section['worked_examples'][0]['source_ids'] = ['foreign:p1']
    elif problem == 'empty_formula':
        section['formulas'][0]['latex'] = ''
    elif problem == 'guessed_formula':
        section['formulas'][0]['evidence'] = 'needs_review'
    else:
        section['worked_examples'][0]['steps'] = []
    with pytest.raises(workspace_ai.ModelUnavailable):
        workspace_guide.validate_section(section, [dict(id='sample:p1')])


def test_page_images_are_opt_in_and_scoped_to_the_owner(client, isolated_workspace, monkeypatch):
    from tests.test_workspace import pdf_with_math_cmap
    payload, headers = register(client)
    _, other_headers = register(client, 'Image Other Student')
    cid = course(client, headers)
    material = upload(client, headers, cid, pdf_with_math_cmap(), 'math.pdf').json()
    sources = [workspace_ai.source_view(page, material) for page in material['pages']]
    plain = ModelConfig(**CONFIG['model_config_override'])
    image_config = plain.model_copy(update={'use_page_images': True})
    rendered = []
    def render(raw, number):
        rendered.append(number)
        return b'\x89PNG\r\n\x1a\nimage-fixture'
    monkeypatch.setattr('backend.app.services.pdf_extraction.render_pdf_page', render)
    assert asyncio.run(workspace_ai.image_inputs(None, cid, sources, plain)) == {}
    assert rendered == []
    actual = asyncio.run(workspace_ai.image_inputs(payload['user']['id'], cid, sources * 2, image_config))
    assert len(actual['page_images']) == 1 and rendered == [1]
    assert actual['page_images'][0]['source_id'] == sources[0]['id']
    prefix, encoded = actual['page_images'][0]['data_url'].split(',', 1)
    assert prefix == 'data:image/png;base64'
    assert base64.b64decode(encoded) == b'\x89PNG\r\n\x1a\nimage-fixture'
    with pytest.raises(workspace_ai.ModelUnavailable, match='已登录'):
        asyncio.run(workspace_ai.image_inputs(None, cid, sources, image_config))
    other = isolated_workspace.authenticate(other_headers['Authorization'].removeprefix('Bearer '))
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as error:
        asyncio.run(workspace_ai.image_inputs(other['id'], cid, sources, image_config))
    assert error.value.status_code == 404 and rendered == [1]


@pytest.mark.parametrize('status', [200, 400])
def test_multimodal_protocol_tags_images_and_explains_unsupported_inputs(monkeypatch, status):
    original_client = httpx.AsyncClient
    received = []
    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'
    def respond(request):
        received.append(json.loads(request.content))
        if status == 400:
            return httpx.Response(400, json={'error': {'message': KEY}})
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(overview_output())}}]})
    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original_client(**kwargs, transport=httpx.MockTransport(respond)))
    image = dict(source_id='sample:p1', data_url='data:image/png;base64,iVBORw0KGgo=')
    async def run():
        return await workspace_ai.call_json('Teach', [dict(id='sample:p1', text='x')], GuideOverview,
            ModelConfig(**CONFIG['model_config_override']), page_images=[image])
    if status == 200:
        assert asyncio.run(run())['summary_zh']
    else:
        with pytest.raises(workspace_ai.ModelUnavailable, match='确认模型与接口支持图片输入') as error:
            asyncio.run(run())
        assert KEY not in str(error.value)
    content = received[0]['messages'][1]['content']
    assert [item['type'] for item in content] == ['text', 'text', 'image_url']
    assert json.loads(content[0]['text'])['image_source_ids'] == ['sample:p1']
    assert 'sample:p1' in content[1]['text'] and content[2]['image_url']['url'] == image['data_url']


@pytest.mark.parametrize('bad', ['bad_citation', 'omit_coverage'])
def test_guide_rejects_untraceable_or_omitted_source_pages(client, provider, bad):
    _, behavior = provider
    _, headers, _, material, root = setup_course(client, pages=2)
    behavior[bad] = True
    client.post(root + '/guide', headers=headers, json=CONFIG)
    data = client.get(root, headers=headers).json()
    assert data['guide']['status'] == 'failed'
    assert data['guide']['sections'] == []
    assert data['materials'][0]['pages'] == material['pages']


def test_new_material_marks_guide_stale_and_refreshes_coverage(client, provider):
    calls, _ = provider
    _, headers, cid, _, root = setup_course(client, pages=1)
    client.post(root + '/guide', headers=headers, json=CONFIG)
    new_material = upload(client, headers, cid, b'Additional concepts', 'new.txt').json()
    assert client.get(root, headers=headers).json()['guide']['stale'] is True
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['stale'] is False
    assert new_material['pages'][0]['id'] in {id for section in guide['sections'] for id in section['source_ids']}
    assert len(calls) == 6


def test_guide_needs_students_key_even_if_server_has_a_key_and_is_owner_scoped(client, monkeypatch):
    _, headers, _, _, root = setup_course(client)
    _, other = register(client, 'Other Student')
    monkeypatch.setattr(workspace_ai.settings, 'QWEN_API_KEY', 'server-key')
    assert client.post(root + '/guide', json=CONFIG).status_code == 401
    assert client.post(root + '/guide', headers=other, json=CONFIG).status_code == 404
    response = client.post(root + '/guide', headers=headers, json={})
    assert response.status_code == 422 and '自己的 API Key' in response.json()['detail']
    assert client.get(root, headers=headers).json()['guide'].get('status') is None


def test_empty_and_unreliable_pages_are_not_presented_as_learned_knowledge(client, provider, isolated_workspace):
    _, headers, cid, material, root = setup_course(client, pages=3)
    saved = isolated_workspace.materials(cid)[0]
    saved['pages'][0]['quality'] = {'unresolved_symbols': 1}
    saved['pages'][1]['text'] = '2'
    isolated_workspace.save_material(cid, saved)
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['usable_pages'] == 1 and len(guide['skipped_sources']) == 2
    assert guide['sections'][0]['source_ids'] == [material['pages'][2]['id']]
    saved['pages'][2]['text'] = '3'
    isolated_workspace.save_material(cid, saved)
    assert client.post(root + '/guide', headers=headers, json=CONFIG).status_code == 422


def test_long_pages_are_split_without_losing_characters():
    text = 'Long English content\n' * 1200
    course_data = dict(name='Test', goal='Understand')
    material = dict(filename='long.pdf', pages=[dict(id='p1', number=1, title='Long page', kind='page', text=text)])
    plan = workspace_guide.guide_plan(course_data, [material])
    chunks = [item for batch in plan['batches'] for item in batch]
    assert ''.join(item['text'] for item in chunks) == text
    assert all(sum(len(item['text']) for item in batch) <= 10000 for batch in plan['batches'])
    assert all(len(batch) <= 4 for batch in plan['batches'])
    assert {item['id'] for item in chunks} == {'p1'}


def test_claim_is_atomic_and_restart_can_resume_saved_checkpoints(client, isolated_workspace):
    payload, _, cid, _, _ = setup_course(client)
    plan = workspace_guide.guide_plan(isolated_workspace.course(payload['user']['id'], cid), isolated_workspace.materials(cid))
    config = ModelConfig(**CONFIG['model_config_override'])
    candidates = [workspace_guide.new_guide(plan, config) for _ in range(4)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda candidate: isolated_workspace.claim_guide(cid, candidate), candidates))
    assert sum(claimed for _, claimed in results) == 1
    assert len({guide['generation_id'] for guide, _ in results}) == 1
    current = isolated_workspace.guide(cid)
    current['sections'] = [{'id': 'checkpoint'}]
    current['completed_batches'] = 1
    current['pending_section'] = {'index': 1, 'section': section_output(plan['batches'][1])}
    assert isolated_workspace.save_guide(cid, current)
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.guide(cid)['status'] == 'interrupted'
    resumed, claimed = restarted.claim_guide(cid, workspace_guide.new_guide(plan, config))
    assert claimed and resumed['sections'] == [{'id': 'checkpoint'}]
    assert resumed['completed_batches'] == 1
    assert resumed['pending_section'] == current['pending_section']
    assert not restarted.save_guide(cid, current), 'obsolete tasks may not overwrite the resumed generation'


def test_model_connection_test_uses_backend_proxy_and_sanitizes_provider_error(client, provider):
    calls, behavior = provider
    _, headers = register(client)
    response = client.post('/api/workspace/model/test', headers=headers, json=CONFIG)
    assert response.status_code == 200 and response.json()['connected']
    assert calls[0]['payload']['max_tokens'] == 128
    behavior.update(fail_at=2, status=403, error_code='unsupported_country_region_territory')
    response = client.post('/api/workspace/model/test', headers=headers, json=CONFIG)
    assert response.status_code == 502 and '403' in response.json()['detail']
    assert '国家或地区不受' in response.json()['detail'] and 'llm.example' in response.json()['detail']
    assert KEY not in response.text


@pytest.mark.parametrize('url', ['http://localhost/v1', 'https://127.0.0.1/v1', 'https://user:secret@llm.example/v1',
                                      'https://llm.example/v1?api_key=secret', 'https://llm.example:invalid/v1', 'https://[broken/v1'])
def test_bad_model_endpoint_is_rejected_before_creating_guide(client, url):
    _, headers, _, _, root = setup_course(client, pages=1)
    config = copy.deepcopy(CONFIG)
    config['model_config_override']['api_url'] = url
    assert client.post(root + '/guide', headers=headers, json=config).status_code == 422
    assert client.get(root, headers=headers).json()['guide'].get('status') is None


def test_hierarchical_course_summary_covers_all_sections_and_caches_completed_merges(client, provider, isolated_workspace):
    calls, behavior = provider
    payload, _, cid, material, _ = setup_course(client, pages=1)
    course_data = isolated_workspace.course(payload['user']['id'], cid)
    plan = workspace_guide.guide_plan(course_data, isolated_workspace.materials(cid))
    candidate = workspace_guide.new_guide(plan, ModelConfig(**CONFIG['model_config_override']))
    candidate['completed_batches'] = candidate['total_batches']
    base = section_output(material['pages'])
    base['summary_zh'], base['summary_en'] = '概念' * 250, 'Content ' * 100
    base['points'][0]['title_zh'], base['points'][0]['title_en'] = '概念' * 75, 'Concept ' * 23
    base['points'] = [copy.deepcopy(base['points'][0]) for _ in range(10)]
    candidate['sections'] = [{**copy.deepcopy(base), 'id': f'section_{i}', 'source_ids': [material['pages'][0]['id']]} for i in range(35)]
    guide, _ = isolated_workspace.claim_guide(cid, candidate)
    behavior['fail_at'] = 2
    asyncio.run(workspace_guide.generate_guide(cid, course_data, plan, guide, ModelConfig(**CONFIG['model_config_override'])))
    partial = isolated_workspace.guide(cid)
    assert partial['status'] == 'partial' and len(partial['summary_cache']) == 1
    behavior['fail_at'] = None
    resumed, _ = isolated_workspace.claim_guide(cid, workspace_guide.new_guide(plan, ModelConfig(**CONFIG['model_config_override'])))
    asyncio.run(workspace_guide.generate_guide(cid, course_data, plan, resumed, ModelConfig(**CONFIG['model_config_override'])))
    assert isolated_workspace.guide(cid)['status'] == 'ready'
    merged_ids = {item['id'] for call in calls if call['data']['output_schema']['title'] == 'GuideDigest' for item in call['data']['sources']}
    assert merged_ids == {section['id'] for section in candidate['sections']}
    first_input = calls[0]['data']['sources']
    assert sum(call['data']['sources'] == first_input for call in calls) == 1
    assert calls[-1]['data']['output_schema']['title'] == 'GuideOverview'


@pytest.mark.parametrize('body,content_type,expected', [
    ({'error': {'code': 'unsupported_country_region_territory', 'message': KEY}}, 'application/json', '国家或地区不受'),
    ({'error': {'code': 'invalid_api_key', 'message': KEY}}, 'application/json', '密钥无效'),
    ({'error': {'code': 'model_not_found', 'message': KEY}}, 'application/json', '模型不存在'),
    ({'error': {'code': KEY, 'message': KEY}}, 'application/json', '服务拒绝访问'),
    ({'error': {'code': ['bad-shape'], 'message': KEY}}, 'application/json', '服务拒绝访问'),
    ([KEY], 'application/json', '服务拒绝访问'),
    ('<html>' + KEY + '</html>', 'text/html', '网页拦截'),
])
def test_provider_failure_explains_known_causes_without_reflecting_secrets(body, content_type, expected):
    response = httpx.Response(403, content=body if isinstance(body, str) else json.dumps(body),
                              headers={'content-type': content_type})
    message = workspace_ai.provider_failure(response, 'https://api.example/v1/chat/completions')
    assert 'api.example' in message and 'HTTP 403' in message and expected in message
    assert KEY not in message and '<html>' not in message
    assert '已完成内容已保留' in message


@pytest.mark.parametrize('url', ['https://quanzil.com/v1', 'https://quanzil.com/v1/',
                                  'https://quanzil.com/v1/chat/completions', 'https://quanzil.com/v1/chat/completions/'])
def test_public_endpoint_accepts_base_or_full_chat_path_without_duplicate_suffix(monkeypatch, url):
    import socket
    monkeypatch.setattr(workspace_ai.socket, 'getaddrinfo', lambda *a, **k: [
        (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('8.8.8.8', 443))])
    assert asyncio.run(workspace_ai.public_endpoint(url)) == 'https://quanzil.com/v1/chat/completions'


@pytest.mark.parametrize('response,expected', [
    (httpx.Response(200, text='<html>gateway</html>', headers={'content-type': 'text/html'}), '返回了网页'),
    (httpx.Response(200, text='not-json'), '响应不是 JSON'),
    (httpx.Response(200, json={'choices': []}), '未返回聊天内容'),
    (httpx.Response(200, json={'choices': [{'message': {'content': 'Hello, here is a normal chat reply.'}}]}), '模型已返回文本'),
    (httpx.Response(503, text='upstream error'), '上游模型暂时不可用'),
])
def test_model_failure_distinguishes_reachable_but_incompatible_or_unavailable_service(monkeypatch, response, expected):
    from backend.app.models.workspace import ConnectionCheck
    original_client = httpx.AsyncClient
    async def endpoint(url):
        return url + '/chat/completions'
    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original_client(
        **kwargs, transport=httpx.MockTransport(lambda request: response)))
    with pytest.raises(workspace_ai.ModelUnavailable) as error:
        asyncio.run(workspace_ai.call_json('Connection test', [], ConnectionCheck, ModelConfig(**CONFIG['model_config_override'])))
    assert expected in str(error.value) and KEY not in str(error.value)


def test_unverified_math_is_quarantined_without_discarding_text_or_citations():
    section = rich_section()
    original_points = copy.deepcopy(section['points'])
    sources = [dict(id='sample:p1', quality={'formula_layout': True})]
    workspace_guide.gate_uncertain_layout(section, sources, set())
    workspace_guide.validate_section(section, sources)
    assert section['points'] == original_points
    assert section['layout_review_source_ids'] == section['quarantined_source_ids'] == ['sample:p1']
    assert section['formulas'][0]['latex'] == '' and section['formulas'][0]['symbols'] == []
    assert section['formulas'][0]['evidence'] == 'needs_review'
    assert section['worked_examples'][0]['steps'] == []
    assert section['worked_examples'][0]['status'] == 'needs_review'
    assert '0.6826' not in str(section['worked_examples'])
    assert section['worked_examples'][0]['source_ids'] == ['sample:p1']
    assert '原页' in section['worked_examples'][0]['problem_zh']


def test_math_quarantine_preserves_image_supported_content_and_rejects_bad_citations():
    section = rich_section()
    original = copy.deepcopy(section)
    sources = [dict(id='sample:p1', quality={'formula_layout': True})]
    workspace_guide.gate_uncertain_layout(section, sources, {'sample:p1'})
    assert section['formulas'] == original['formulas']
    assert section['worked_examples'] == original['worked_examples']
    assert section['layout_review_source_ids'] == []
    section['formulas'][0]['source_ids'].append('invented-page')
    workspace_guide.gate_uncertain_layout(section, sources, set())
    with pytest.raises(workspace_ai.ModelUnavailable, match='无效引用'):
        workspace_guide.validate_section(section, sources)


def test_text_guide_finishes_with_honest_pending_math_review(client, provider, isolated_workspace):
    from tests.test_workspace import pdf_with_math_cmap
    _, behavior = provider
    _, headers = register(client)
    cid = course(client, headers)
    material = upload(client, headers, cid, pdf_with_math_cmap(embedded=True), 'math.pdf').json()
    source_id = material['pages'][0]['id']
    corrected = json.loads(json.dumps(rich_section()).replace('sample:p1', source_id))
    behavior['review'] = dict(review_output(), revised_section=corrected)
    root = f'/api/workspace/courses/{cid}'
    response = client.post(root + '/guide', headers=headers, json=CONFIG)
    assert response.status_code == 202, response.json()
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready'
    section = guide['sections'][0]
    assert source_id in section['layout_review_source_ids']
    assert section['worked_examples'][0]['steps'] == []
    checks = {item['aspect']: item['result'] for item in section['review']['checks']}
    assert checks['symbols'] == checks['solution_steps'] == 'needs_review'
    assert KEY not in json.dumps(isolated_workspace.guide(cid))


@pytest.mark.parametrize('transport_timeout', [False, True])
def test_model_deadline_cancels_slow_response_and_never_exposes_exception_text(monkeypatch, transport_timeout):
    original = httpx.AsyncClient
    finished = []
    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'
    async def respond(request):
        if transport_timeout:
            raise httpx.ReadTimeout(KEY, request=request)
        try:
            await asyncio.Event().wait()
        finally:
            finished.append(True)
    monkeypatch.setattr(workspace_ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(workspace_ai.httpx, 'AsyncClient', lambda **kwargs: original(**kwargs, transport=httpx.MockTransport(respond)))
    record = {}
    with pytest.raises(workspace_ai.ModelUnavailable, match='响应超时') as error:
        asyncio.run(workspace_ai.call_json('Summarize', [], GuideOverview,
            ModelConfig(**CONFIG['model_config_override']), timeout_seconds=0.02, telemetry=record))
    assert record['failure_kind'] == 'timeout'
    assert KEY not in str(error.value) + str(record)
    assert transport_timeout or finished == [True]


def test_direct_knowledge_sections_can_omit_extra_learning_activities():
    section = rich_section()
    section['learning_layers'] = []
    workspace_guide.validate_section(section, [dict(id='sample:p1')])


def test_structured_knowledge_blocks_keep_legacy_compatibility_and_validate_distinct_roles():
    section = rich_section()
    section['learning_layers'] = []
    point = section['points'][0]
    assert GuideSection.model_validate(section).points[0].reading_blocks == []
    point['reading_blocks'] = [dict(kind='definition', text_zh='标准差衡量分散程度。',
        text_en='Standard deviation measures spread.'),
        dict(kind='conditions', text_zh='标准差必须为正。', text_en='The standard deviation must be positive.')]
    parsed = GuideSection.model_validate(section).model_dump()
    workspace_guide.validate_section(parsed, [dict(id='sample:p1')])
    assert parsed['points'][0]['reading_blocks'][1]['kind'] == 'conditions'
    point['reading_blocks'].append(point['reading_blocks'][0])
    with pytest.raises(workspace_ai.ModelUnavailable, match='讲解层次重复'):
        workspace_guide.validate_section(section, [dict(id='sample:p1')])


def test_reading_block_contract_rejects_unknown_roles_and_empty_explanations():
    from pydantic import ValidationError
    section = rich_section()
    for block in [dict(kind='unsupported', text_zh='内容', text_en='Content'),
                  dict(kind='definition', text_zh='', text_en='Content')]:
        section['points'][0]['reading_blocks'] = [block]
        with pytest.raises(ValidationError):
            GuideSection.model_validate(section)


def test_teaching_formula_references_survive_schema_and_cannot_cross_point_sources():
    section = rich_section()
    point = section['points'][0]
    point['reading_blocks'] = [dict(kind='application', text_zh='将位置转换为标准差单位。',
        text_en='Express position in standard deviation units.', formula_indices=[0])]
    parsed = GuideSection.model_validate(section).model_dump()
    workspace_guide.validate_section(parsed, [dict(id='sample:p1')])
    assert parsed['points'][0]['reading_blocks'][0]['formula_indices'] == [0]
    for indices in [[99], [-1], [0, 0], ['0']]:
        point['reading_blocks'][0]['formula_indices'] = indices
        with pytest.raises(workspace_ai.ModelUnavailable, match='不存在或重复'):
            workspace_guide.validate_section(section, [dict(id='sample:p1')])
    point['reading_blocks'][0]['formula_indices'] = [0]
    section['formulas'][0]['source_ids'] = ['other:p1']
    section['coverage'].append(dict(source_id='other:p1', disposition='non_content', note_zh='标题', note_en='Title'))
    with pytest.raises(workspace_ai.ModelUnavailable, match='来源不一致'):
        workspace_guide.validate_section(section, [dict(id='sample:p1'), dict(id='other:p1')])


def test_uncertain_formula_stays_gated_when_a_teaching_paragraph_references_it():
    section = rich_section()
    section['points'][0]['reading_blocks'] = [dict(kind='definition', text_zh='依据原文定义。',
        text_en='Define it using the source.', formula_indices=[0])]
    sources = [dict(id='sample:p1', quality=dict(formula_layout=True))]
    workspace_guide.gate_uncertain_layout(section, sources, set())
    workspace_guide.validate_section(section, sources)
    assert section['formulas'][0]['latex'] == ''
    assert section['formulas'][0]['evidence'] == 'needs_review'
    assert section['points'][0]['reading_blocks'][0]['formula_indices'] == [0]
