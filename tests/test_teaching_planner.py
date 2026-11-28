"""Real provider-envelope tests for curriculum -> remapped sources -> teaching cards.

All model traffic is a local MockTransport; no paid request or real key is used.
"""

import asyncio
import copy
import json

import httpx
import pytest

from backend.app.models.workspace import ModelConfig
from backend.app.services import teaching_planner as teaching, workspace_ai as ai, workspace_guide as guides
from tests.test_workspace import course, pptx, register, upload
from tests.test_workspace_guide import CONFIG, KEY, overview_output, review_output, section_output


def module(id, indices, prerequisites=None):
    return dict(id=id, title_zh='正态分布' + id, title_en='Normal distribution ' + id,
                objective_zh='理解参数如何决定分布形状。', objective_en='Understand how parameters determine the shape.',
                bridge_zh='由分布定义过渡到参数与概率。', bridge_en='Connect the definition to parameters and probability.',
                concepts=[dict(title_zh='分布参数', title_en='Distribution parameters')],
                source_indexes=indices, prerequisites=prerequisites or [])


def outline(value):
    return dict(value, type='slide', title=value['title_zh'], description=value['objective_zh'],
                keyPoints=[c['title_zh'] for c in value['concepts']])


@pytest.fixture
def curriculum_provider(monkeypatch):
    calls, behavior = [], {'fail_review': False, 'omit_fragment': False}
    original_client = httpx.AsyncClient

    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'

    def respond(request):
        data = json.loads(json.loads(request.content)['messages'][-1]['content'])
        schema = data['output_schema']['title']
        calls.append(dict(schema=schema, data=data))
        if schema == 'OpenMAICCurriculum':
            indices = [source['fragment_index'] for source in data['sources']]
            groups = [indices[::3], indices[1::3], indices[2::3]]
            result = dict(outlines=[outline(module(f'm{i}', group, [f'm{i - 1}'] if i else []))
                                   for i, group in enumerate(groups) if group])
            if behavior['omit_fragment']:
                result['outlines'][-1]['source_indexes'].pop()
        elif schema == 'GuideSection':
            assert 'CURRICULUM_CONTEXT' in data['task']
            assert 'Teach only the complete source fragments' in data['task']
            result = section_output(data['sources'])
        elif schema == 'GuideReview':
            assert 'CURRICULUM_CONTEXT' in data['task']
            if behavior['fail_review'] and data['sources'][0]['number'] == 2:
                return httpx.Response(429, json={'error': {'message': KEY}})
            result = review_output()
        else:
            assert schema == 'GuideOverview'
            result = overview_output()
        return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(result)}}]})

    monkeypatch.setattr(ai, 'public_endpoint', endpoint)
    monkeypatch.setattr(ai.httpx, 'AsyncClient', lambda **kw: original_client(**kw, transport=httpx.MockTransport(respond)))
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 1)
    return calls, behavior


def uploaded_course(client):
    _, headers = register(client)
    cid = course(client, headers)
    pages = ['Density definition', 'Standardization definition', 'Probability area',
             'Density parameters', 'Standardization conditions', 'Probability intervals']
    material = upload(client, headers, cid, pptx(pages), 'normal.pptx').json()
    return headers, cid, material, f'/api/workspace/courses/{cid}'


def test_real_envelope_plans_reorders_and_persists_all_sources(client, isolated_workspace, curriculum_provider):
    calls, _ = curriculum_provider
    headers, cid, material, root = uploaded_course(client)
    assert client.post(root + '/guide', headers=headers, json=CONFIG).status_code == 202
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready'
    assert [c['schema'] for c in calls] == ['OpenMAICCurriculum', 'GuideSection', 'GuideReview',
                                           'GuideSection', 'GuideReview', 'GuideSection', 'GuideReview', 'GuideOverview']
    assert len(guide['curriculum']['modules']) == 3
    assert guide['teaching_engine']['name'] == '@openmaic/generation'
    assert 'UPSTREAM TEACHING SYSTEM' in calls[0]['data']['task']
    assert 'Clear Purpose' in calls[0]['data']['task']
    expected = [[0, 3], [1, 4], [2, 5]]
    assert [m['source_indexes'] for m in guide['curriculum']['modules']] == expected
    assert [s['source_ids'] for s in guide['sections']] == [[material['pages'][i]['id'] for i in group] for group in expected]
    assert [s['module_id'] for s in guide['sections']] == [m['id'] for m in guide['curriculum']['modules']]
    assert guide['processed_pages'] == guide['total_pages'] == 6
    assert guide['performance']['measured_requests'] == 8  # planning included
    assert 'curriculum_cache' not in guide and KEY not in json.dumps(guide)
    saved = isolated_workspace.guide(cid)
    assert KEY not in json.dumps(saved)
    owner = isolated_workspace.authenticate(headers['Authorization'].removeprefix('Bearer '))
    rebuilt = guides.guide_plan(isolated_workspace.course(owner['id'], cid), isolated_workspace.materials(cid), saved)
    assert guides.batch_layout(rebuilt['batches']) == saved['batch_layout']
    client.post(root + '/guide', headers=headers, json=CONFIG)
    assert len(calls) == 8


def test_resume_keeps_paid_plan_and_draft_after_remapping(client, isolated_workspace, curriculum_provider):
    calls, behavior = curriculum_provider
    headers, cid, material, root = uploaded_course(client)
    behavior['fail_review'] = True
    client.post(root + '/guide', headers=headers, json=CONFIG)
    partial = isolated_workspace.guide(cid)
    assert partial['status'] == 'partial' and partial['completed_batches'] == 1
    assert partial['curriculum'] and '1' in partial['pending_sections']
    public = client.get(root, headers=headers).json()['guide']
    assert public['draft_sections'][0]['module_id'] == public['curriculum']['modules'][1]['id']
    behavior['fail_review'] = False
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready' and guide['processed_pages'] == 6
    assert sum(c['schema'] == 'OpenMAICCurriculum' for c in calls) == 1
    assert sum(c['schema'] == 'GuideSection' for c in calls) == 3
    assert sum(c['schema'] == 'GuideReview' for c in calls) == 4
    assert {id for s in guide['sections'] for id in s['source_ids']} == {p['id'] for p in material['pages']}


def test_bad_plan_stops_before_explanation_and_can_retry(client, isolated_workspace, curriculum_provider):
    calls, behavior = curriculum_provider
    headers, cid, _, root = uploaded_course(client)
    behavior['omit_fragment'] = True
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = isolated_workspace.guide(cid)
    assert guide['status'] == 'failed' and not guide['sections']
    assert [c['schema'] for c in calls] == ['OpenMAICCurriculum']
    assert '遗漏' in guide['message'] and not guide.get('curriculum')
    behavior['omit_fragment'] = False
    client.post(root + '/guide', headers=headers, json=CONFIG)
    assert isolated_workspace.guide(cid)['status'] == 'ready'


def test_appended_upload_extends_curriculum_and_preserves_paid_draft_and_old_module_ids(client, isolated_workspace, curriculum_provider):
    calls, behavior = curriculum_provider
    headers, cid, first_material, root = uploaded_course(client)
    behavior['fail_review'] = True
    client.post(root + '/guide', headers=headers, json=CONFIG)
    previous = isolated_workspace.guide(cid)
    old_modules = copy.deepcopy(previous['curriculum']['modules'])
    old_draft = copy.deepcopy(previous['pending_sections']['1'])
    second = upload(client, headers, cid, pptx(['New business concept A', 'New business concept B']), 'lecture-02.pptx').json()
    owner = isolated_workspace.authenticate(headers['Authorization'].removeprefix('Bearer '))
    source_course = isolated_workspace.course(owner['id'], cid)
    plan = guides.guide_plan(source_course, isolated_workspace.materials(cid), previous)
    candidate = guides.new_guide(plan, ModelConfig(**CONFIG['model_config_override']), previous)
    assert candidate['curriculum']['modules'] == old_modules
    assert candidate['pending_sections']['1'] == old_draft
    assert candidate['completed_batch_indexes'] == [0]
    behavior['fail_review'] = False
    client.post(root + '/guide', headers=headers, json=CONFIG)
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'ready' and saved['processed_pages'] == 8
    assert saved['curriculum']['modules'][:len(old_modules)] == old_modules
    assert len(saved['curriculum']['modules']) > len(old_modules)
    assert len(saved['batch_modules']) == saved['total_batches']
    assert len(saved['batch_modules']) == len(saved['sections'])
    assert all(section['module_id'] in {m['id'] for m in saved['curriculum']['modules']} for section in saved['sections'])
    new_plan_calls = [call for call in calls if call['schema'] == 'OpenMAICCurriculum']
    assert len(new_plan_calls) == 2
    assert {source['source_id'] for source in new_plan_calls[1]['data']['sources']} == {p['id'] for p in second['pages']}
    assert sum(call['schema'] == 'GuideSection' and first_material['pages'][1]['id'] in {p['id'] for p in call['data']['sources']} for call in calls) == 1
    assert all(p['state'] == 'ready' for p in client.get(root, headers=headers).json()['guide']['module_progress'])


def test_module_progress_distinguishes_completed_non_content_drafts_failures_and_pause():
    guide = dict(status='partial', completed_batch_indexes=[0, 1], pending_sections={'2': {}},
                 batch_errors={'3': {'message': 'Schema error'}}, active_batches=[],
                 curriculum=dict(modules=[dict(id=f'm{i}', batch_indexes=[i]) for i in range(5)]),
                 sections=[dict(module_id='m0', points=[{}], coverage=[dict(disposition='knowledge')]),
                           dict(module_id='m1', points=[], coverage=[dict(disposition='non_content')])])
    progress = guides.module_progress(guide)
    assert [p['state'] for p in progress] == ['ready', 'non_content', 'draft', 'failed', 'paused']
    guide.update(status='generating', active_batches=[dict(index=4, phase='reviewing')])
    assert [p['state'] for p in guides.module_progress(guide)][3:] == ['reviewing', 'pending']


@pytest.mark.parametrize('change', ['missing', 'foreign', 'duplicate', 'repeated_id', 'cycle', 'forward', 'boolean'])
def test_rejects_incomplete_or_unsafe_curriculum(change):
    value = dict(modules=[module('a', [0, 1]), module('b', [2], ['a'])])
    if change == 'missing':
        value['modules'][0]['source_indexes'].pop()
    elif change == 'foreign':
        value['modules'][1]['source_indexes'] = [99]
    elif change == 'duplicate':
        value['modules'][1]['source_indexes'].append(1)
    elif change == 'repeated_id':
        value['modules'][1]['id'] = 'a'
    elif change == 'cycle':
        value['modules'][0]['prerequisites'] = ['a']
    elif change == 'forward':
        value['modules'][0]['prerequisites'] = ['b']
    else:
        value['modules'][0]['source_indexes'] = [False, 1]
    with pytest.raises(ai.ModelUnavailable):
        teaching.validate_curriculum(value, {0, 1, 2})


def test_inventory_labels_partial_excerpt_and_preserves_every_identity():
    fragments = [dict(id=f'p{i}', segment=1, text='SOURCE ' * 200, blocks=[]) for i in range(55)]
    fragments[0].update(heading='Standardization', blocks=[dict(kind='section_header', text='Probability area')])
    original = copy.deepcopy(fragments)
    entries = teaching.inventory(fragments)
    assert len(entries) == 55 and all(e['excerpt_is_partial'] for e in entries)
    assert all(len(e['excerpt']) == 600 for e in entries)
    assert entries[0]['title'] == 'Standardization' and entries[0]['headings'] == ['Probability area']
    assert fragments == original


def test_incremental_upload_reuses_curriculum_order_but_changed_ocr_is_never_reused():
    course_data = dict(name='Probability', goal='Understand')
    first = dict(id='first', filename='first.pdf', pages=[dict(id=f'p{i}', number=i,
                 title=f'Topic {i}', text=f'Concept {i}', kind='page') for i in range(6)])
    plan = guides.guide_plan(course_data, [first])
    curriculum = dict(modules=[module('a', [0, 3]), module('b', [1, 4]), module('c', [2, 5])])
    _, batches, assignments = teaching.apply_curriculum(curriculum, plan['fragments'], guides.pack_sources)
    plan['batches'] = batches
    config = ModelConfig(**CONFIG['model_config_override'])
    previous = guides.new_guide(plan, config)
    previous.update(status='ready', completed_batches=3, sections=[dict(section_output(sources),
        id=f'section_{i + 1}', batch_index=i, module_id=assignments[i]) for i, sources in enumerate(batches)])
    second = dict(id='second', filename='next.pdf', pages=[dict(id='next:p1', number=1,
                  title='New topic', text='New concept', kind='page')])
    appended = guides.guide_plan(course_data, [first, second], previous)
    candidate = guides.new_guide(appended, config, previous)
    assert candidate['reused_batches'] == 3
    assert candidate['sections'] == previous['sections']
    assert appended['batches'][-1][0]['id'] == 'next:p1'
    changed = copy.deepcopy(first)
    changed['pages'][0]['text'] = 'Corrected transcription changes this material version'
    corrected = guides.guide_plan(course_data, [changed, second], previous)
    candidate = guides.new_guide(corrected, config, previous)
    assert candidate['reused_batches'] == 0 and not candidate['sections']
    assert candidate['curriculum_version'] == 1


def test_window_checkpoints_resume_only_failed_window(client, isolated_workspace, monkeypatch):
    headers, cid, _, _ = uploaded_course(client)
    owner = isolated_workspace.authenticate(headers['Authorization'].removeprefix('Bearer '))
    course_data = isolated_workspace.course(owner['id'], cid)
    plan = guides.guide_plan(course_data, isolated_workspace.materials(cid))
    config = ModelConfig(**CONFIG['model_config_override'])
    guide, _ = isolated_workspace.claim_guide(cid, guides.new_guide(plan, config))
    monkeypatch.setattr(teaching, 'WINDOW_SIZE', 3)
    calls, fail = [], [True]

    async def model(task, sources, schema, config, **kwargs):
        indices = [s['fragment_index'] for s in sources]
        calls.append(indices)
        if indices[0] == 3 and fail[0]:
            raise ai.ModelUnavailable('模型限流，请继续生成。')
        return dict(outlines=[outline(module('same_local_id', indices))])

    monkeypatch.setattr(ai, 'call_json', model)
    with pytest.raises(ai.ModelUnavailable):
        asyncio.run(guides.prepare_curriculum(cid, course_data, plan, guide, config))
    assert not guide.get('curriculum') and len(guide['curriculum_cache']) == 1
    fail[0] = False
    asyncio.run(guides.prepare_curriculum(cid, course_data, plan, guide, config))
    assert sorted(calls) == [[0, 1, 2], [3, 4, 5], [3, 4, 5]]
    assert len({m['id'] for m in guide['curriculum']['modules']}) == 2
    assert len(plan['batches']) == 2


@pytest.mark.parametrize('fail_first', [False, True])
def test_planning_windows_overlap_but_merge_in_source_order_and_keep_paid_cache(client, isolated_workspace, monkeypatch, fail_first):
    headers, cid, _, _ = uploaded_course(client)
    owner = isolated_workspace.authenticate(headers['Authorization'].removeprefix('Bearer '))
    course_data = isolated_workspace.course(owner['id'], cid)
    plan = guides.guide_plan(course_data, isolated_workspace.materials(cid))
    config = ModelConfig(**CONFIG['model_config_override'])
    guide, _ = isolated_workspace.claim_guide(cid, guides.new_guide(plan, config))
    monkeypatch.setattr(teaching, 'WINDOW_SIZE', 2)
    calls, contexts = [], {}
    active = peak = 0

    async def scenario():
        first_started, second_started, third_started = asyncio.Event(), asyncio.Event(), asyncio.Event()
        release_first, release_second = asyncio.Event(), asyncio.Event()

        async def planner(course, sources, config, earlier, **kwargs):
            nonlocal active, peak
            indices = [s['fragment_index'] for s in sources]
            start = indices[0]
            calls.append(start)
            contexts[start] = earlier
            active += 1
            peak = max(peak, active)
            try:
                if start == 0:
                    first_started.set()
                    await release_first.wait()
                    if fail_first:
                        raise ai.ModelUnavailable('HTTP 429，请稍后继续。')
                elif start == 2:
                    second_started.set()
                    await release_second.wait()
                else:
                    third_started.set()
                return dict(modules=[module('local', indices)])
            finally:
                active -= 1

        monkeypatch.setattr(teaching, 'plan', planner)
        running = asyncio.create_task(guides.prepare_curriculum(cid, course_data, plan, guide, config))
        try:
            await asyncio.wait_for(first_started.wait(), 2)
            await asyncio.wait_for(second_started.wait(), 2)
            assert peak == 2 and not guide.get('curriculum')
            if fail_first:
                release_first.set()
                # Wait until the failure has been collected before the second
                # paid window completes; no third request should be dispatched.
                for _ in range(5):
                    await asyncio.sleep(0)
                release_second.set()
                with pytest.raises(ai.ModelUnavailable, match='429'):
                    await asyncio.wait_for(running, 2)
                assert calls == [0, 2] and len(guide['curriculum_cache']) == 1
                assert not guide.get('curriculum')
            else:
                release_second.set()
                await asyncio.wait_for(third_started.wait(), 2)
                assert not guide.get('curriculum')
                release_first.set()
                await asyncio.wait_for(running, 2)
        finally:
            release_first.set()
            release_second.set()
            if not running.done():
                await asyncio.gather(running, return_exceptions=True)

    asyncio.run(scenario())
    assert peak == 2 and active == 0
    if fail_first:
        async def retry(course, sources, config, earlier, **kwargs):
            indices = [s['fragment_index'] for s in sources]
            calls.append(indices[0])
            return dict(modules=[module('local', indices)])
        monkeypatch.setattr(teaching, 'plan', retry)
        asyncio.run(guides.prepare_curriculum(cid, course_data, plan, guide, config))
        assert calls.count(2) == 1  # The successful in-flight window was not regenerated.
    assert [m['id'] for m in guide['curriculum']['modules']] == ['window_1_local', 'window_2_local', 'window_3_local']
    assert [m['source_indexes'] for m in guide['curriculum']['modules']] == [[0, 1], [2, 3], [4, 5]]
    assert contexts[2] and all(item.get('navigation_only') for item in contexts[2])
    assert len([r for r in guide['request_metrics'] if r['success']]) == 3


def test_superseded_plan_spends_no_model_requests(client, isolated_workspace, monkeypatch):
    headers, cid, _, _ = uploaded_course(client)
    owner = isolated_workspace.authenticate(headers['Authorization'].removeprefix('Bearer '))
    course_data = isolated_workspace.course(owner['id'], cid)
    plan = guides.guide_plan(course_data, isolated_workspace.materials(cid))
    config = ModelConfig(**CONFIG['model_config_override'])
    guide, _ = isolated_workspace.claim_guide(cid, guides.new_guide(plan, config))
    with isolated_workspace.connect() as db:
        db.execute('DELETE FROM course_guides WHERE course_id=?', (cid,))

    async def unexpected(*args, **kwargs):
        raise AssertionError('deleted course must not call model')
    monkeypatch.setattr(ai, 'call_json', unexpected)
    asyncio.run(guides.generate_guide(cid, course_data, plan, guide, config))
    assert isolated_workspace.guide(cid) is None
