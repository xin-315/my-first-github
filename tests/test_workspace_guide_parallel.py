"""Bounded scheduling, early previews and migration without repeat model spending."""

import asyncio
import copy
from collections import Counter

import pytest

from backend.app.models.workspace import GuideOverview, GuideReview, GuideSection, ModelConfig
from backend.app.services import workspace_ai as ai, workspace_guide as guides
from tests.test_workspace_guide import CONFIG, KEY, overview_output, review_output, section_output, setup_course


@pytest.fixture(autouse=True)
def isolate_existing_scheduler(monkeypatch):
    """Exercise scheduling after planning; full planning is tested separately."""
    async def already_planned(*args, **kwargs):
        return
    monkeypatch.setattr(guides, 'prepare_curriculum', already_planned)


def prepare(client, repository, pages=12):
    payload, _, cid, material, _ = setup_course(client, pages=pages)
    course = repository.course(payload['user']['id'], cid)
    plan = guides.guide_plan(course, repository.materials(cid))
    config = ModelConfig(**CONFIG['model_config_override'])
    guide, _ = repository.claim_guide(cid, guides.new_guide(plan, config))
    return cid, course, plan, guide, config, material


def test_short_pages_need_half_as_many_calls_without_losing_content():
    pages = [dict(id=f'p{i}', number=i, title=f'Topic {i}', text=f'Concept {i}: original source text', kind='page') for i in range(44)]
    materials = [dict(id='pdf', filename='notes.pdf', pages=pages)]
    plan = guides.guide_plan(dict(name='Probability', goal='Understand'), materials)
    assert len(plan['batches']) == 11
    assert len(plan['batches']) * 2 + 1 == 23
    assert [source['text'] for batch in plan['batches'] for source in batch] == [page['text'] for page in pages]
    assert all(len(batch) <= 4 and sum(len(source['text']) for source in batch) <= 10000 for batch in plan['batches'])


@pytest.mark.parametrize('pending', [False, True])
def test_legacy_paid_sections_and_draft_keep_their_exact_batch_on_upgrade(pending):
    course = dict(name='Probability', goal='Understand')
    materials = [dict(id='pdf', filename='notes.pdf', pages=[dict(id=f'p{i}', number=i, title='Topic', text='Original concept', kind='page') for i in range(44)])]
    plan = guides.guide_plan(course, materials)
    legacy_batches = guides.pack_sources([source for batch in plan['batches'] for source in batch], limit=2)
    old = guides.new_guide(plan, ModelConfig())
    old.pop('batch_layout')
    old.update(pipeline_version=2, completed_batches=1, total_batches=22,
               sections=[dict(section_output(legacy_batches[0]), id='section_1')])
    if pending:
        old['pending_section'] = dict(index=1, section=section_output(legacy_batches[1]))
    upgraded = guides.guide_plan(course, materials, old)
    assert upgraded['fingerprint'] == old['fingerprint']
    assert len(upgraded['batches']) == 12
    assert upgraded['batches'][0] == legacy_batches[0]
    if pending:
        assert upgraded['batches'][1] == legacy_batches[1]
    flattened = [source for batch in upgraded['batches'] for source in batch]
    assert [source['id'] for source in flattened] == [page['id'] for page in materials[0]['pages']]
    # Once saved, batch boundaries are stable on every subsequent resume.
    candidate = guides.new_guide(upgraded, ModelConfig())
    assert guides.guide_plan(course, materials, candidate)['batches'] == upgraded['batches']


def test_out_of_order_completion_shows_validated_draft_and_never_exceeds_two_calls(client, isolated_workspace, monkeypatch):
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 2)
    cid, course, plan, guide, config, material = prepare(client, isolated_workspace)
    active = peak = 0

    async def scenario():
        release_first, second_finished = asyncio.Event(), asyncio.Event()

        async def model(task, sources, schema, config, **kwargs):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                assert kwargs.get('timeout_seconds') == 150 or schema is GuideOverview
                if schema is GuideSection:
                    await asyncio.sleep(0)
                    return section_output(sources)
                if schema is GuideReview:
                    if sources[0]['number'] == 1:
                        await release_first.wait()
                    elif sources[0]['number'] == 5:
                        second_finished.set()
                    return review_output()
                return overview_output()
            finally:
                active -= 1

        monkeypatch.setattr(ai, 'call_json', model)
        running = asyncio.create_task(guides.generate_guide(cid, course, plan, guide, config))
        try:
            await asyncio.wait_for(second_finished.wait(), 2)
            snapshot = isolated_workspace.guide(cid)
            assert 1 in snapshot['completed_batch_indexes'] and 0 not in snapshot['completed_batch_indexes']
            assert snapshot['completed_batches'] >= 1
            public = guides.public_guide(snapshot, plan)
            assert 'pending_sections' not in public and 'batch_layout' not in public
            draft = next(section for section in public['draft_sections'] if section['id'] == 'section_1')
            assert draft['review_pending'] and draft['learning_layers']
            assert len(draft['source_ids']) == 4
            assert KEY not in str(public)
        finally:
            release_first.set()
            await asyncio.wait_for(running, 2)

    asyncio.run(scenario())
    result = isolated_workspace.guide(cid)
    assert result['status'] == 'ready' and result['completed_batches'] == 3
    assert result['processed_pages'] == 12 and result['pending_sections'] == {}
    assert result['active_batches'] == []
    assert [section['id'] for section in result['sections']] == ['section_1', 'section_2', 'section_3']
    assert {id for section in result['sections'] for id in section['source_ids']} == {page['id'] for page in material['pages']}
    assert peak == 2 and active == 0


def test_rate_limit_stops_dispatch_keeps_other_result_and_resumes_only_missing_work(client, isolated_workspace, monkeypatch):
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 2)
    cid, course, plan, guide, config, _ = prepare(client, isolated_workspace)
    calls, behavior = [], {'fail': True}

    async def model(task, sources, schema, config, **kwargs):
        number = sources[0].get('number') if sources else None
        calls.append((schema.__name__, number))
        await asyncio.sleep(0)
        if schema is GuideSection:
            return section_output(sources)
        if schema is GuideReview:
            if number == 1 and behavior['fail']:
                raise ai.ModelUnavailable('模型限流 HTTP 429，请稍后继续。')
            return review_output()
        return overview_output()

    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    paused = isolated_workspace.guide(cid)
    assert paused['status'] == 'partial' and paused['completed_batch_indexes'] == [1]
    assert '0' in paused['pending_sections']
    assert not any(number == 9 for _, number in calls), 'do not dispatch a third batch after a rate limit'
    behavior['fail'] = False
    resumed_plan = guides.guide_plan(course, isolated_workspace.materials(cid), paused)
    resumed, claimed = isolated_workspace.claim_guide(cid, guides.new_guide(resumed_plan, config))
    assert claimed and resumed['completed_batch_indexes'] == [1]
    asyncio.run(guides.generate_guide(cid, course, resumed_plan, resumed, config))
    result = isolated_workspace.guide(cid)
    assert result['status'] == 'ready' and result['completed_batches'] == 3
    counts = Counter(calls)
    assert counts[('GuideSection', 1)] == counts[('GuideSection', 5)] == 1
    assert counts[('GuideReview', 1)] == 2 and counts[('GuideReview', 5)] == 1
    assert KEY not in str(result)


def test_replaced_task_stops_before_spending_any_requests(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _ = prepare(client, isolated_workspace)
    async def unexpected(*args, **kwargs):
        raise AssertionError('obsolete task must not call model')
    monkeypatch.setattr(ai, 'call_json', unexpected)
    with isolated_workspace.connect() as db:
        db.execute('DELETE FROM course_guides WHERE course_id=?', (cid,))
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    assert isolated_workspace.guide(cid) is None


def test_adaptive_parallelism_warms_up_then_reaches_four_and_records_actual_calls(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _ = prepare(client, isolated_workspace, pages=24)
    active = peak = 0

    async def scenario():
        initial_two, release_initial, final_four = asyncio.Event(), asyncio.Event(), asyncio.Event()

        async def model(task, sources, schema, config, **kwargs):
            nonlocal active, peak
            active += 1
            peak = max(peak, active)
            try:
                if schema is GuideSection:
                    if sources[0]['number'] < 9:
                        if active == 2:
                            initial_two.set()
                        await release_initial.wait()
                    else:
                        if active == 4:
                            final_four.set()
                        await final_four.wait()
                    return section_output(sources)
                if schema is GuideReview:
                    return review_output()
                return overview_output()
            finally:
                active -= 1

        monkeypatch.setattr(ai, 'call_json', model)
        running = asyncio.create_task(guides.generate_guide(cid, course, plan, guide, config))
        try:
            await asyncio.wait_for(initial_two.wait(), 2)
            assert peak == 2
            release_initial.set()
            await asyncio.wait_for(final_four.wait(), 2)
            await asyncio.wait_for(running, 2)
        finally:
            release_initial.set()
            final_four.set()
            if not running.done():
                await asyncio.wait_for(running, 2)

    asyncio.run(scenario())
    result = isolated_workspace.guide(cid)
    assert result['status'] == 'ready' and peak == 4 and active == 0
    assert result['performance']['peak_concurrency'] == 4
    assert result['performance']['measured_requests'] == 13
    assert result['performance']['successful_requests'] == 13
    assert result['performance']['first_draft_seconds'] is not None
    assert result['performance']['first_review_seconds'] is not None
    assert len([item for item in result['request_metrics'] if item['phase'] == 'summarizing']) == 1
    assert KEY not in str(result['performance']) + str(result['request_metrics'])


def test_performance_uses_measured_durations_including_failed_calls():
    result = guides.guide_performance(dict(request_metrics=[
        dict(duration_seconds=30, success=True), dict(duration_seconds=10, success=False),
        dict(duration_seconds=40, success=True)], peak_concurrency=2, first_draft_seconds=30), 50)
    assert result['serial_equivalent_seconds'] == 80
    assert result['elapsed_seconds'] == 50 and result['overlap_factor'] == 1.6
    assert result['measured_requests'] == 3 and result['successful_requests'] == 2
    assert result['first_draft_seconds'] == 30 and result['first_review_seconds'] is None


def test_validated_drafts_expand_capacity_while_initial_reviews_are_blocked(client, isolated_workspace, monkeypatch):
    cid, course, plan, guide, config, _ = prepare(client, isolated_workspace, pages=16)
    reviews_finished = 0

    async def scenario():
        all_drafts, release_reviews = asyncio.Event(), asyncio.Event()
        drafts = set()

        async def model(task, sources, schema, config, **kwargs):
            nonlocal reviews_finished
            if schema is GuideSection:
                drafts.add(sources[0]['number'])
                if len(drafts) == 4:
                    all_drafts.set()
                return section_output(sources)
            if schema is GuideReview:
                await release_reviews.wait()
                reviews_finished += 1
                return review_output()
            return overview_output()

        monkeypatch.setattr(ai, 'call_json', model)
        running = asyncio.create_task(guides.generate_guide(cid, course, plan, guide, config))
        try:
            await asyncio.wait_for(all_drafts.wait(), 2)
            assert reviews_finished == 0
            snapshot = isolated_workspace.guide(cid)
            assert len(snapshot['pending_sections']) == 4
            assert snapshot['completed_batches'] == 0
            assert snapshot['peak_concurrency'] == 4
        finally:
            release_reviews.set()
            await asyncio.wait_for(running, 2)

    asyncio.run(scenario())
    assert isolated_workspace.guide(cid)['status'] == 'ready'


def test_resume_reviews_paid_drafts_before_starting_new_sections(client, isolated_workspace, monkeypatch):
    monkeypatch.setattr(guides, 'GUIDE_CONCURRENCY', 1)
    cid, course, plan, guide, config, _ = prepare(client, isolated_workspace, pages=12)
    guide['pending_sections']['2'] = section_output(plan['batches'][2])
    guide['request_metrics'] = []
    calls = []

    async def model(task, sources, schema, config, **kwargs):
        number = sources[0].get('number') if sources else None
        calls.append((schema.__name__, number))
        if schema is GuideSection:
            return section_output(sources)
        if schema is GuideReview:
            return review_output()
        return overview_output()

    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    assert calls[0] == ('GuideReview', 9)
    assert ('GuideSection', 9) not in calls
    saved = isolated_workspace.guide(cid)
    assert saved['status'] == 'ready' and saved['completed_batches'] == 3
    assert [s['id'] for s in saved['sections']] == ['section_1', 'section_2', 'section_3']


def test_performance_counts_compatibility_requests_instead_of_hiding_retries():
    result = guides.guide_performance(dict(request_metrics=[
        dict(duration_seconds=30, success=True, provider_attempts=2),
        dict(duration_seconds=10, success=False, provider_attempts=1)]), 40)
    assert result['measured_requests'] == 3 and result['successful_requests'] == 1
    assert result['serial_equivalent_seconds'] == 40


@pytest.mark.parametrize('bad_reference', [False, True])
def test_short_citations_and_local_review_restore_owned_evidence_before_publication(client, isolated_workspace, monkeypatch, bad_reference):
    cid, course, plan, guide, config, _ = prepare(client, isolated_workspace, pages=1)
    source = plan['batches'][0][0]
    source['blocks'] = [dict(id=source['id'] + ':b1', kind='text', text=source['text'])]
    calls = []

    async def images(*args):
        return dict(page_images=[dict(source_id=source['id'], data_url='data:image/png;base64,AA==')])

    async def model(task, sources, schema, config, **kwargs):
        if schema is GuideOverview:
            return overview_output()
        calls.append(schema.__name__)
        assert sources[0]['id'] == 's1' and sources[0]['blocks'][0]['id'] == 'b1'
        assert kwargs['page_images'][0]['source_id'] == 's1'
        section = section_output(sources)
        section['points'][0]['source_block_ids'] = ['b1']
        if schema is GuideSection:
            return section
        assert '"source_ids":["s1"]' in task and '"source_block_ids":["b1"]' in task
        assert source['id'] not in task
        point = copy.deepcopy(section['points'][0])
        point['explanation_zh'] = '复核后的定义。'
        if bad_reference:
            point['source_block_ids'] = ['b99']
        return dict(review_output(), point_revisions=[dict(index=0, point=point)])

    monkeypatch.setattr(ai, 'image_inputs', images)
    monkeypatch.setattr(ai, 'call_json', model)
    asyncio.run(guides.generate_guide(cid, course, plan, guide, config))
    saved = isolated_workspace.guide(cid)
    assert calls == ['GuideSection', 'GuideReview']
    if bad_reference:
        assert saved['status'] == 'failed' and not saved['sections']
        assert saved['pending_sections']['0']['points'][0]['source_block_ids'] == [source['blocks'][0]['id']]
    else:
        assert saved['status'] == 'ready'
        section = saved['sections'][0]
        assert section['points'][0]['source_ids'] == [source['id']]
        assert section['points'][0]['source_block_ids'] == [source['blocks'][0]['id']]
        assert section['visual_source_ids'] == [source['id']]
        assert section['coverage'][0]['source_id'] == source['id']
