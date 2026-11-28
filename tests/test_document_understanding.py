"""Document boundaries, job ownership, failures and formula evidence, without paid APIs."""

import copy

import pytest
from fastapi import HTTPException

from backend.app.services import document_understanding as documents, workspace_guide
from backend.app.services.workspace_store import WorkspaceStore
from tests.test_workspace import register, course, upload, pptx
from tests.test_workspace_guide import rich_section


def fixture_material():
    return dict(id='material_a', filename='normal.pdf', page_count=1,
        pages=[dict(id='material_a:p1', number=1, kind='page', text='Normal distribution', title='Normal',
                    quality=dict(formula_layout=True), figures=[])])


def fixture_result():
    return dict(version='test', pages=[dict(number=1, blocks=[
        dict(kind='section_header', text='Standardization', box=[.1, .1, .8, .2]),
        dict(kind='text', text='Subtract the mean and divide by the standard deviation.'),
        dict(kind='formula', text=r'z=\frac{x-\mu}{\sigma}', box=[.2, .3, .7, .5]),
        dict(kind='picture', text='', box=[.1, .6, .9, .9])])])


def test_structured_formula_and_picture_preserve_origin_without_claiming_verified():
    pages = documents.normalize_blocks(fixture_result(), fixture_material())
    assert len(pages[0]['blocks']) == 4
    assert pages[0]['blocks'][2]['text'] == r'z=\frac{x-\mu}{\sigma}'
    assert pages[0]['blocks'][2]['evidence'] == 'parser_transcription'
    assert pages[0]['quality']['formula_layout']
    assert pages[0]['figures'][0]['source_block_id'] == pages[0]['blocks'][3]['id']
    assert pages[0]['figures'][0]['interpretation'] == 'unverified'


@pytest.mark.parametrize('mutation', ['page', 'duplicate', 'nan', 'reversed', 'empty', 'long'])
def test_invalid_parser_result_cannot_replace_material(mutation):
    result = fixture_result()
    if mutation == 'page': result['pages'][0]['number'] = 2
    if mutation == 'duplicate': result['pages'] *= 2
    if mutation == 'nan': result['pages'][0]['blocks'][0]['box'][0] = float('nan')
    if mutation == 'reversed': result['pages'][0]['blocks'][0]['box'] = [.8, .1, .2, .3]
    if mutation == 'empty': result['pages'][0]['blocks'] = []
    if mutation == 'long': result['pages'][0]['blocks'][0]['text'] = 'x' * 18001
    with pytest.raises(documents.DocumentParseError):
        documents.normalize_blocks(result, fixture_material())


def test_missing_page_does_not_count_as_success():
    material = fixture_material()
    material['page_count'] = 2
    material['pages'].append(dict(number=2, text='Conditions', id='material_a:p2'))
    with pytest.raises(documents.DocumentParseError, match='遗漏'):
        documents.normalize_blocks(fixture_result(), material)


def test_semantic_chunks_keep_entire_formula_and_all_clean_content():
    source = documents.normalize_blocks(fixture_result(), fixture_material())[0]
    fragments = documents.semantic_fragments(source, limit=60)
    ids = [b['id'] for fragment in fragments for b in fragment['blocks']]
    assert ids == [b['id'] for b in source['blocks'] if b['kind'] != 'picture']
    assert any(r'z=\frac{x-\mu}{\sigma}' in f['text'] for f in fragments)


def test_exact_formula_transcription_can_be_displayed_without_marking_entire_page_verified():
    source = documents.normalize_blocks(fixture_result(), fixture_material())[0]
    section = rich_section()
    source['id'] = 'sample:p1'
    section['points'][0]['source_block_ids'] = [source['blocks'][0]['id']]
    section['formulas'][0]['latex'] = source['blocks'][2]['text']
    workspace_guide.gate_uncertain_layout(section, [source], set())
    assert section['formulas'][0]['evidence'] == 'structured'
    assert section['formulas'][0]['source_block_ids'] == [source['blocks'][2]['id']]
    assert section['worked_examples'][0]['status'] == 'needs_review'
    workspace_guide.validate_section(section, [source], set())
    section['formulas'][0]['latex'] = r'z=\frac{x-\mu}{\sigma^2}'
    workspace_guide.gate_uncertain_layout(section, [source], set())
    assert section['formulas'][0]['evidence'] == 'needs_review'
    assert section['formulas'][0]['latex'] == ''


def test_worker_has_no_provider_or_database_credentials(monkeypatch):
    monkeypatch.setenv('QWEN_API_KEY', 'secret-provider')
    monkeypatch.setenv('SMARTSTUDY_DB_PATH', '/private/student.sqlite3')
    env = documents.worker_environment()
    assert 'QWEN_API_KEY' not in env and 'SMARTSTUDY_DB_PATH' not in env
    assert env['HF_HUB_OFFLINE'] == '1'


def create_stored_material(client, repository, monkeypatch):
    from backend.app.routers import workspace
    monkeypatch.setattr(workspace, 'parser_status', lambda: dict(available=False, message='尚未安装'))
    profile, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id, pptx(['Normal distribution\nA symmetric curve.']), 'normal.pptx').json()
    return profile['user']['id'], headers, course_id, material


def test_background_parse_commit_is_scoped_idempotent_and_preserves_paid_content(client, isolated_workspace, monkeypatch):
    owner, headers, course_id, material = create_stored_material(client, isolated_workspace, monkeypatch)
    before = copy.deepcopy(material['pages'])
    state, claimed = isolated_workspace.claim_understanding(owner, course_id, material['id'])
    assert claimed
    assert not isolated_workspace.claim_understanding(owner, course_id, material['id'])[1]
    assert not isolated_workspace.update_understanding('other', course_id, material['id'], state['job_id'], dict(status='ready'))
    assert not isolated_workspace.update_understanding(owner, course_id, material['id'], 'wrong-job', dict(status='ready'))
    root = f'/api/workspace/courses/{course_id}'
    assert client.get(root, headers=headers).status_code == 200
    assert client.post(root + '/guide', headers=headers, json={}).status_code == 409
    with pytest.raises(HTTPException): isolated_workspace.claim_analysis(material['id'])
    monkeypatch.setattr(documents, 'run_parser', lambda *_: fixture_result())
    documents.parse_material(isolated_workspace, owner, course_id, material['id'], state['job_id'])
    saved = isolated_workspace.material(owner, course_id, material['id'])
    assert saved['understanding']['status'] == 'ready'
    assert saved['pages'][0]['blocks'][2]['text'] == fixture_result()['pages'][0]['blocks'][2]['text']
    assert saved['pages'] != before
    assert not isolated_workspace.update_understanding(owner, course_id, material['id'], state['job_id'], dict(status='failed'))


def test_parser_failure_keeps_original_pages_and_restart_allows_retry(client, isolated_workspace, monkeypatch):
    owner, headers, course_id, material = create_stored_material(client, isolated_workspace, monkeypatch)
    state, _ = isolated_workspace.claim_understanding(owner, course_id, material['id'])
    def fail(*_): raise documents.DocumentParseError('识别失败，请重试。')
    monkeypatch.setattr(documents, 'run_parser', fail)
    documents.parse_material(isolated_workspace, owner, course_id, material['id'], state['job_id'])
    saved = isolated_workspace.material(owner, course_id, material['id'])
    assert saved['pages'] == material['pages']
    assert saved['understanding']['status'] == 'failed'
    state, claimed = isolated_workspace.claim_understanding(owner, course_id, material['id'])
    assert claimed
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.material(owner, course_id, material['id'])['understanding']['status'] == 'failed'


def test_http_parse_endpoint_uses_owned_material_and_local_worker(client, isolated_workspace, monkeypatch):
    from backend.app.routers import workspace
    owner, headers, course_id, material = create_stored_material(client, isolated_workspace, monkeypatch)
    root = f'/api/workspace/courses/{course_id}/materials/{material["id"]}/understand'
    assert client.post(root, headers=headers, json={}).status_code == 503
    monkeypatch.setattr(workspace, 'parser_status', lambda: dict(available=True))
    monkeypatch.setattr(documents, 'run_parser', lambda *_: fixture_result())
    assert client.post(root, headers=headers, json={}).status_code == 202
    assert isolated_workspace.material(owner, course_id, material['id'])['understanding']['status'] == 'ready'
    _, other_headers = register(client, 'Other Student', 'Mathematics')
    assert client.post(root, headers=other_headers, json={}).status_code == 404


def test_deleted_material_is_not_resurrected_by_late_parse(client, isolated_workspace, monkeypatch):
    owner, headers, course_id, material = create_stored_material(client, isolated_workspace, monkeypatch)
    state, _ = isolated_workspace.claim_understanding(owner, course_id, material['id'])
    isolated_workspace.delete_materials(owner, course_id, material['id'])
    assert not isolated_workspace.update_understanding(owner, course_id, material['id'], state['job_id'], dict(status='ready'))


def test_block_retrieval_includes_formula_conditions_and_skips_only_damaged_blocks():
    from backend.app.services.workspace_ai import retrieve
    material = fixture_material()
    material['pages'] = documents.normalize_blocks(fixture_result(), material)
    material['pages'][0]['blocks'].append(dict(id='bad', kind='text', text='corrupt �', needs_review=True))
    material['pages'][0]['quality']['unresolved_symbols'] = 1
    sources = retrieve([material], 'standardization mean')
    assert len(sources) == 1
    assert sources[0]['id'] == 'material_a:p1'
    assert sources[0]['retrieval']['method'] == 'bm25'
    assert 'Subtract the mean' in sources[0]['text']
    assert r'\frac' in sources[0]['text']
    assert 'corrupt' not in sources[0]['text']
    assert retrieve([material], 'notpresentanywhere') == []


def test_content_block_references_cannot_cross_source_pages():
    from backend.app.services.workspace_ai import ModelUnavailable
    source = documents.normalize_blocks(fixture_result(), fixture_material())[0]
    source['id'] = 'sample:p1'
    section = rich_section()
    section['points'][0]['source_block_ids'] = ['foreign:p1:b1']
    with pytest.raises(ModelUnavailable, match='内容块'):
        workspace_guide.validate_section(section, [source], {'sample:p1'})


def test_readable_source_exercise_allows_solution_but_unseen_diagram_does_not():
    source = documents.normalize_blocks(fixture_result(), fixture_material())[0]
    source['id'] = 'sample:p1'
    source['blocks'][0]['text'] = 'Example 1: Find the standardized value.'
    example = dict(source_ids=[source['id']], source_block_ids=[source['blocks'][0]['id'], source['blocks'][2]['id']],
                   problem_zh='求标准化值。', problem_en='Find the standardized value.')
    assert documents.grounded_example(example, [source], set())
    example['problem_zh'] = '求图中阴影部分的概率。'
    assert not documents.grounded_example(example, [source], set())
    assert documents.grounded_example(example, [source], {source['id']})
    example['problem_zh'] = '求概率。'
    source['blocks'][0]['text'] = 'Example 1: Find the shaded area in the diagram.'
    assert not documents.grounded_example(example, [source], set())
    source['blocks'][2]['needs_review'] = True
    assert not documents.grounded_example(example, [source], {source['id']})
    source['blocks'][0]['text'] = 'Example'
    example['source_block_ids'] = [source['blocks'][0]['id']]
    assert not documents.grounded_example(example, [source], set())


def test_guide_cannot_start_with_text_from_before_a_completed_reparse(client, isolated_workspace, monkeypatch):
    from backend.app.models.workspace import ModelConfig
    owner, headers, course_id, material = create_stored_material(client, isolated_workspace, monkeypatch)
    course_data = isolated_workspace.course(owner, course_id)
    plan = workspace_guide.guide_plan(course_data, isolated_workspace.materials(course_id))
    candidate = workspace_guide.new_guide(plan, ModelConfig())
    state, _ = isolated_workspace.claim_understanding(owner, course_id, material['id'])
    monkeypatch.setattr(documents, 'run_parser', lambda *_: fixture_result())
    documents.parse_material(isolated_workspace, owner, course_id, material['id'], state['job_id'])
    with pytest.raises(HTTPException, match='已更新'):
        isolated_workspace.claim_guide(course_id, candidate)
    fresh = workspace_guide.guide_plan(course_data, isolated_workspace.materials(course_id))
    assert isolated_workspace.claim_guide(course_id, workspace_guide.new_guide(fresh, ModelConfig()))[1]
