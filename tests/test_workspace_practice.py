"""Practice migration preserves original questions and isolates model answers."""
import copy

from backend.app.services.workspace_practice import practice_catalog, public_practice
from tests.test_workspace_guide import rich_section, setup_course


def catalogue_fixture():
    material = dict(id='m', filename='notes.txt', pages=[dict(id='sample:p1', text='Example: Calculate the probability.', quality={})],
                    exercises=[dict(id='original:q1', source_id='sample:p1', prompt='Example: Calculate the probability.',
                                    extraction='source_label', reference_answer='source answer')])
    guide = dict(sections=[rich_section()], pending_sections={})
    return material, guide


def test_catalogue_merges_same_page_explanations_without_changing_question_or_reference():
    material, guide = catalogue_fixture()
    guide['sections'][0]['worked_examples'] *= 2
    original = copy.deepcopy(material)
    items = practice_catalog([material], guide)
    assert len(items) == 1 and items[0]['id'] == 'original:q1'
    assert items[0]['reference_answer'] == 'source answer'
    assert len(items[0]['guide_examples']) == 1
    assert material == original
    public = public_practice(items)[0]
    assert 'reference_answer' not in public and public['has_reference_answer']


def test_guide_only_questions_use_stable_ids_and_keep_ai_answers_out_of_grading_references():
    material, guide = catalogue_fixture()
    material['exercises'] = []
    item = practice_catalog([material], guide)[0]
    assert item['id'].startswith('guide_q_') and item['reference_answer'] == ''
    guide['sections'][0]['worked_examples'][0]['answer_zh'] = 'A revised AI answer'
    assert practice_catalog([material], guide)[0]['id'] == item['id']
    guide['sections'][0]['worked_examples'][0]['status'] = 'needs_review'
    pending = practice_catalog([material], guide)[0]
    assert pending['needs_review'] and pending['prompt'] == material['pages'][0]['text']
    assert pending['prompt_en'] == ''


def test_catalogue_never_uses_foreign_sources_or_unreviewed_drafts():
    material, guide = catalogue_fixture()
    material['exercises'] = []
    guide['pending_sections'] = {'0': copy.deepcopy(guide['sections'][0])}
    guide['sections'][0]['worked_examples'][0]['source_ids'].append('foreign:p1')
    assert practice_catalog([material], guide) == []
    guide['sections'] = []
    assert practice_catalog([material], guide) == []


def test_guide_only_practice_persists_and_cannot_be_submitted_by_other_student(client, isolated_workspace, monkeypatch):
    from tests.test_workspace import register
    from backend.app.routers import workspace
    _, headers, cid, material, root = setup_course(client, pages=1)
    page_id = material['pages'][0]['id']
    section = rich_section()
    section['worked_examples'][0]['source_ids'] = [page_id]
    section['worked_examples'][0]['status'] = 'needs_review'
    guide, _ = isolated_workspace.claim_guide(cid, dict(generation_id='test-practice-guide', status='ready', sections=[section],
        fingerprint='fixture', completed_batches=1, total_batches=1))
    detail = client.get(root, headers=headers).json()
    question = detail['practice_exercises'][0]
    assert question['needs_review'] and len(detail['practice_exercises']) == 1
    calls = []
    async def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError('Pending layouts must never be graded by a model')
    monkeypatch.setattr(workspace, 'call_json', forbidden)
    answer = client.post(root + '/practice', headers=headers, json=dict(exercise_id=question['id'], answer='My proof'))
    assert answer.status_code == 200
    assert answer.json()['verdict'] == 'insufficient_evidence'
    assert answer.json()['reference_answer'] == '' and not calls
    assert client.get(root, headers=headers).json()['attempts'][0]['answer'] == 'My proof'
    _, other_headers = register(client, 'Another Student')
    assert client.post(root + '/practice', headers=other_headers, json=dict(exercise_id=question['id'], answer='x')).status_code == 404
    assert client.get('/api/workspace', headers=headers).json()['courses'][0]['exercise_count'] == 1
    # Removing the guide question rejects stale submissions.
    isolated_workspace.save_guide(cid, dict(guide, sections=[]))
    assert client.post(root + '/practice', headers=headers, json=dict(exercise_id=question['id'], answer='late')).status_code == 404
