"""Progressive teaching preserves evidence, paid checkpoints and bounded queues."""
import asyncio
import copy
import json

import pytest
from pydantic import ValidationError

from backend.app.models.workspace import GuideCore, GuideOverview, GuideReview, GuideSection, ModelConfig
from backend.app.services import workspace_ai as ai, workspace_guide as guides
from tests.test_workspace import register
from tests.test_workspace_guide import CONFIG, KEY, overview_output, review_output, section_output, setup_course


def core_output(sources):
    return GuideCore.model_validate(section_output(sources)).model_dump()


def prepare(client, repository, pages=12, *, core_preview='all'):
    payload, headers, cid, material, root = setup_course(client, pages=pages)
    course = repository.course(payload['user']['id'], cid)
    plan = guides.guide_plan(course, repository.materials(cid))
    config = ModelConfig(**CONFIG['model_config_override'])
    guide = guides.new_guide(plan, config, progressive=True, core_preview=core_preview)
    guide['batch_modules'] = [f'm{i}' for i in range(len(plan['batches']))]
    guide['curriculum'] = {'modules': [dict(id=f'm{i}', batch_indexes=[i], title_zh='概念', title_en='Concept', objective_zh='理解', objective_en='Understand', bridge_zh='', bridge_en='', concepts=[], prerequisites=[]) for i in range(len(plan['batches']))]}
    guide, _ = repository.claim_guide(cid, guide)
    return cid, course, plan, guide, config, headers, root


@pytest.fixture(autouse=True)
def skip_planning(monkeypatch):
    async def planned(*args, **kwargs):
        pass
    monkeypatch.setattr(guides, 'prepare_curriculum', planned)
    async def endpoint(url):
        return 'https://llm.example/v1/chat/completions'
    monkeypatch.setattr(ai, 'public_endpoint', endpoint)


def test_core_contract_has_no_english_visuals_or_examples_and_keeps_constraints():
    schema = json.dumps(GuideCore.model_json_schema())
    assert '_en"' not in schema and 'worked_examples' not in schema and 'diagrams' not in schema
    assert len(schema) < len(json.dumps(GuideSection.model_json_schema()))
    core = core_output([dict(id='p')])
    core['points'][0]['title_zh'] = ''
    with pytest.raises(ValidationError):
        GuideCore.model_validate(core)
    core = core_output([dict(id='p')])
    core['coverage'] *= 5
    with pytest.raises(ValidationError):
        GuideCore.model_validate(core)


def test_core_is_readable_before_enrichment_and_review_and_shared_cap_holds(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _, _ = prepare(client, isolated_workspace)
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 2)
    active = peak = 0

    async def scenario():
        release, started = asyncio.Event(), asyncio.Event()
        async def model(task, sources, schema, config, **kwargs):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                if schema is GuideCore:
                    assert kwargs['max_tokens'] < 8000 and 'ALL substantive concepts' in task
                    return core_output(sources)
                if schema is GuideSection:
                    started.set()
                    await release.wait()
                    assert 'COMPLETE bilingual section' in task
                    return section_output(sources)
                if schema is GuideReview:
                    return review_output()
                return overview_output()
            finally:
                active -= 1
        monkeypatch.setattr(ai, 'call_json', model)
        run = asyncio.create_task(guides.generate_guide(cid, course, plan, guide, config))
        try:
            await asyncio.wait_for(started.wait(), 2)
            snapshot = isolated_workspace.guide(cid)
            public = guides.public_guide(snapshot, plan)
            assert snapshot['completed_batches'] == 0 and not snapshot['sections']
            assert public['core_previews'] and not public['draft_sections']
            assert 'core_sections' not in public and KEY not in str(public)
            assert public['core_previews'][0]['content_stage'] == 'core'
            assert 'title_en' not in public['core_previews'][0]
            assert snapshot['first_core_seconds'] >= 0
            assert not snapshot.get('overview')
        finally:
            release.set()
            await asyncio.wait_for(run, 2)
    asyncio.run(scenario())
    result = isolated_workspace.guide(cid)
    assert result['status'] == 'ready' and result['completed_batches'] == 3
    assert result['core_sections'] == result['pending_sections'] == {}
    assert len(result['sections']) == 3 and peak <= 2 and active == 0
    assert result['performance']['first_core_seconds'] is not None


def test_chapter_change_reorders_next_stage_and_checkpoint_cannot_overwrite_it(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, headers, root = prepare(client, isolated_workspace)
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 1)
    calls = []
    async def model(task, sources, schema, config, **kwargs):
        calls.append((schema.__name__, sources[0].get('number')))
        if len(calls) == 1:
            response = client.post(root + '/guide/priority', headers=headers,
                                   json={'generation_id': guide['generation_id'], 'module_id': 'm2'})
            assert response.status_code == 200
        return (core_output(sources) if schema is GuideCore else section_output(sources) if schema is GuideSection
                else review_output() if schema is GuideReview else overview_output())
    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    assert calls[:2] == [('GuideCore', 1), ('GuideCore', 9)]
    assert isolated_workspace.guide(cid)['priority_module_id'] == 'm2'
    assert isolated_workspace.guide(cid)['status'] == 'ready'


def test_priority_requires_owner_current_generation_and_known_chapter(client, isolated_workspace):
    cid, _, _, guide, _, headers, root = prepare(client, isolated_workspace)
    _, other = register(client, 'Other chapter reader')
    data = {'generation_id': guide['generation_id'], 'module_id': 'm0'}
    assert client.post(root + '/guide/priority', json=data).status_code == 401
    assert client.post(root + '/guide/priority', headers=other, json=data).status_code == 404
    assert client.post(root + '/guide/priority', headers=headers, json={**data, 'generation_id': 'old'}).status_code == 409
    assert client.post(root + '/guide/priority', headers=headers, json={**data, 'module_id': 'unknown'}).status_code == 422
    assert isolated_workspace.guide(cid).get('priority_module_id') is None


@pytest.mark.parametrize('stage', ['core', 'draft'])
def test_resume_keeps_paid_core_or_draft_and_only_runs_missing_stages(client, isolated_workspace, monkeypatch, stage):
    cid, course, plan, guide, config, _, _ = prepare(client, isolated_workspace, pages=4)
    guide['core_sections']['0'] = core_output(plan['batches'][0])
    if stage == 'draft':
        guide['pending_sections']['0'] = section_output(plan['batches'][0])
    guide['status'] = 'partial'
    isolated_workspace.save_guide(cid, guide)
    resumed, claimed = isolated_workspace.claim_guide(cid, guides.new_guide(plan, config, guide, progressive=True))
    assert claimed and resumed['core_sections'] == guide['core_sections']
    calls = []
    async def model(task, sources, schema, config, **kwargs):
        calls.append(schema)
        return section_output(sources) if schema is GuideSection else review_output() if schema is GuideReview else overview_output()
    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, resumed, config))
    assert GuideCore not in calls
    assert (GuideSection in calls) == (stage == 'core')
    assert calls.count(GuideReview) == 1
    assert isolated_workspace.guide(cid)['status'] == 'ready'


def test_bad_core_citations_isolate_batch_without_publishing_or_summarizing(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _, _ = prepare(client, isolated_workspace, pages=8)
    async def model(task, sources, schema, config, **kwargs):
        if schema is GuideCore:
            core = core_output(sources)
            if sources[0]['number'] == 1:
                core['points'][0]['source_ids'] = ['invented-page']
            return core
        if schema is GuideSection:
            return section_output(sources)
        if schema is GuideReview:
            return review_output()
        pytest.fail('Incomplete source coverage must not reach the overview')
    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    saved = isolated_workspace.guide(cid)
    assert saved['completed_batch_indexes'] == [1]
    assert '0' in saved['batch_errors'] and '0' not in saved['core_sections']
    assert not saved['overview'] and saved['status'] != 'ready'


def test_provider_failure_preserves_core_for_retry_without_new_calls(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _, _ = prepare(client, isolated_workspace, pages=4)
    calls = []
    async def model(task, sources, schema, config, **kwargs):
        calls.append(schema)
        if schema is GuideCore:
            return core_output(sources)
        raise ai.ModelUnavailable('接口限流，请稍后继续。')
    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    saved = isolated_workspace.guide(cid)
    assert calls == [GuideCore, GuideSection]
    assert saved['core_sections']['0'] and not saved['sections'] and saved['completed_batches'] == 0
    assert saved['status'] != 'ready' and not saved['active_batches']


def test_router_defaults_to_one_chinese_preview_without_model_switch(client, isolated_workspace, monkeypatch):
    _, headers, cid, _, root = setup_course(client, pages=12)
    calls = []
    async def model(task, sources, schema, config, **kwargs):
        calls.append(schema)
        assert config.model == CONFIG['model_config_override']['model']
        return (core_output(sources) if schema is GuideCore else section_output(sources) if schema is GuideSection
                else review_output() if schema is GuideReview else overview_output())
    monkeypatch.setattr(ai, 'call_json', model)
    request = {'model_config_override': CONFIG['model_config_override']}
    assert client.post(root + '/guide', headers=headers, json=request).status_code == 202
    assert calls.count(GuideCore) == 1
    assert calls.count(GuideSection) == calls.count(GuideReview) == 3
    assert calls[-1] is GuideOverview
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'ready' and saved['completed_batch_indexes'] == [0, 1, 2]


def test_fast_generation_resumes_drafts_and_keeps_chapter_priority(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _, _ = prepare(client, isolated_workspace, pages=12)
    guide['pending_sections']['0'] = section_output(plan['batches'][0])
    guide['core_sections']['1'] = core_output(plan['batches'][1])
    guide['status'] = 'partial'
    isolated_workspace.save_guide(cid, guide)
    resumed, claimed = isolated_workspace.claim_guide(cid, guides.new_guide(plan, config, guide, progressive=True))
    assert claimed
    resumed['priority_module_id'] = 'm2'
    isolated_workspace.prioritize_guide(cid, resumed['generation_id'], 'm2')
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 1)
    calls = []

    async def model(task, sources, schema, config, **kwargs):
        calls.append((schema, sources[0].get('number')))
        if schema is GuideSection:
            assert ('COMPLETE bilingual section' in task) == (sources[0]['number'] == 5)
            return section_output(sources)
        if schema is GuideReview:
            return review_output()
        assert schema is GuideOverview
        return overview_output()

    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, resumed, config))
    assert calls[0] == (GuideSection, 9)
    assert [page for schema, page in calls if schema is GuideSection] == [9, 5]
    assert sorted(page for schema, page in calls if schema is GuideReview) == [1, 5, 9]
    assert isolated_workspace.guide(cid)['status'] == 'ready'


def test_invalid_optional_preview_does_not_leave_a_gap_in_the_complete_guide(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _, _ = prepare(client, isolated_workspace, pages=8, core_preview='first')

    async def model(task, sources, schema, config, **kwargs):
        if schema is GuideCore:
            core = core_output(sources)
            core['points'][0]['source_ids'] = ['invented-page']
            return core
        return (section_output(sources) if schema is GuideSection else
                review_output() if schema is GuideReview else overview_output())

    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'ready' and saved['completed_batch_indexes'] == [0, 1]
    assert saved['first_draft_seconds'] is not None
    assert saved.get('first_core_seconds') is None
    assert not saved['batch_errors']


def test_review_queue_gets_service_before_all_core_requests_finish(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _, _ = prepare(client, isolated_workspace, pages=24)
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 1)
    calls = []
    async def model(task, sources, schema, config, **kwargs):
        calls.append(schema)
        return (core_output(sources) if schema is GuideCore else section_output(sources) if schema is GuideSection
                else review_output() if schema is GuideReview else overview_output())
    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    assert GuideReview in calls[:calls.index(GuideCore, 1) + 1]
    assert calls.count(GuideCore) == calls.count(GuideSection) == calls.count(GuideReview) == 6
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'ready' and saved['first_module_seconds'] >= saved['first_review_seconds']
    assert saved['first_completed_module_id'] == 'm0'


def test_append_preserves_unfinished_core_and_saved_full_draft(client, isolated_workspace):
    from tests.test_workspace import upload, pptx
    cid, course, plan, guide, config, headers, root = prepare(client, isolated_workspace, pages=8)
    guide['core_sections']['0'] = core_output(plan['batches'][0])
    guide['pending_sections']['1'] = section_output(plan['batches'][1])
    guide['status'] = 'partial'
    isolated_workspace.save_guide(cid, guide)
    assert upload(client, headers, cid, pptx(['New concept and definition']), 'added.pptx').status_code == 201
    expanded = guides.guide_plan(course, isolated_workspace.materials(cid), guide)
    updated = guides.new_guide(expanded, config, guide, progressive=True)
    assert len(expanded['batches']) == 3
    assert updated['core_sections'] == guide['core_sections']
    assert updated['pending_sections'] == guide['pending_sections']
    assert updated['batch_layout'][:2] == guide['batch_layout']


def test_core_uses_same_structured_reference_and_formula_layout_gates():
    source = dict(id='p', text='Definition. Flattened formula.', quality={'formula_layout': True},
                  blocks=[dict(id='p:b', text='Definition.', kind='text')])
    core = core_output([source])
    with pytest.raises(ai.ModelOutputError, match='原文块引用'):
        guides.validate_section(core, [source])
    core['points'][0]['source_block_ids'] = ['p:b']
    core['formulas'] = [dict(name_zh='原式', latex='x^2', meaning_zh='关系', conditions_zh='条件',
                              symbols=[], evidence='text', source_ids=['p'], source_block_ids=[])]
    guides.gate_uncertain_layout(core, [source], set())
    guides.validate_section(core, [source])
    assert core['formulas'][0]['latex'] == ''
    assert core['formulas'][0]['evidence'] == 'needs_review'
    core['points'][0]['source_block_ids'] = ['other:b']
    with pytest.raises(ai.ModelOutputError, match='内容块'):
        guides.validate_section(core, [source])
