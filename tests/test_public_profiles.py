"""Publication is opt-in, revocable and read-only at the API boundary."""
import json
import pytest
from backend.app.services.workspace_store import WorkspaceStore
from tests.test_workspace import register, course, upload, pdf_with_math_cmap


def publish(client, headers, enabled=True):
    response = client.patch('/api/workspace/sharing', headers=headers, json={'is_public': enabled})
    assert response.status_code == 200, response.text
    return response.json()['profile']


def test_publication_is_opt_in_and_persists_without_sharing_login_identity(client, isolated_workspace):
    payload, headers = register(client)
    cid = course(client, headers)
    upload(client, headers, cid)
    assert payload['user']['is_public'] is False
    assert client.get('/api/workspace/public/profiles').json() == {'profiles': []}
    assert client.get('/api/workspace/public/profiles/' + payload['user']['id']).status_code == 404
    profile = publish(client, headers)
    public_id = profile['public_id']
    assert public_id.startswith('share_') and public_id != profile['id']
    directory = client.get('/api/workspace/public/profiles').json()['profiles']
    assert directory == [{key: profile[key] for key in ('public_id', 'name', 'major', 'major_en', 'major_zh', 'avatar')}]
    data = client.get('/api/workspace/public/profiles/' + public_id).json()
    assert data['read_only'] is True and data['courses'][0]['id'] == cid
    assert 'attempt_count' not in data['courses'][0]
    assert 'id' not in data['profile'] and 'password' not in data['profile']
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.authenticate(payload['session_token'])['is_public'] is True
    assert restarted.public_profiles() == directory


def test_public_content_excludes_submissions_and_reads_do_not_change_records(client, isolated_workspace):
    _, headers = register(client)
    cid = course(client, headers)
    material = upload(client, headers, cid).json()
    private_root = f'/api/workspace/courses/{cid}'
    result = client.post(private_root + '/practice', headers=headers,
                         json={'exercise_id': material['exercises'][0]['id'], 'answer': 'PRIVATE SUBMISSION'})
    assert result.status_code == 200
    public_id = publish(client, headers)['public_id']
    before = client.get(private_root, headers=headers).json()
    root = f'/api/workspace/public/profiles/{public_id}'
    for _ in range(2):
        data = client.get(root + f'/courses/{cid}').json()
        assert data['attempts'] == [] and data['read_only'] is True
        assert data['materials'][0]['pages'][0]['text'] == material['pages'][0]['text']
        assert data['practice_exercises']
        assert 'PRIVATE SUBMISSION' not in json.dumps(data)
    assert client.get(private_root, headers=headers).json() == before


def test_outline_is_saved_per_material_and_published_without_private_progress(client, isolated_workspace, monkeypatch):
    from backend.app.routers import workspace as routes
    from tests.test_workspace import pptx

    owner, headers = register(client)
    _, visitor = register(client, "Outline Visitor")
    cid = course(client, headers)
    root = f"/api/workspace/courses/{cid}"

    def unexpected_parser(*args, **kwargs):
        pytest.fail("Fast upload must not query the structured parser")

    monkeypatch.setattr(routes, "parser_status", unexpected_parser)
    upload_path = root + "/materials?filename=Lecture.pptx&quick=true"
    response = client.post(upload_path, headers=headers, content=pptx(["Opening", "Decision making"]))
    assert response.status_code == 201, response.text
    material = response.json()
    assert "understanding" not in material
    assert [page["number"] for page in material["pages"]] == [1, 2]
    outline = f"{root}/materials/{material['id']}/outline"
    other = upload(client, headers, cid).json()
    assert client.post(outline, headers=headers, json={"title": "Empty topic", "content": "   "}).status_code == 422
    assert client.post(outline, headers=headers, json={
        "title": "Wrong page", "content": "Topic content", "source_id": other["pages"][0]["id"],
    }).status_code == 422
    assert client.post(outline, headers=visitor, json={"title": "Foreign topic", "content": "Topic content"}).status_code == 404
    response = client.post(outline, headers=headers, json={
        "title": "  信息系统如何改善决策  ", "content": "实时数据帮助管理者减少猜测。",
    })
    assert response.status_code == 201
    point = response.json()
    assert point["mastered"] is False and point["source_id"] is None
    endpoint = outline + "/" + point["id"]
    updates = {"source_id": material["pages"][1]["id"], "mastered": True}
    assert client.patch(endpoint, headers=visitor, json=updates).status_code == 404
    expected = {**point, **updates, "title": "信息系统如何改善决策"}
    assert client.patch(endpoint, headers=headers, json=updates).json() == expected
    child = client.post(outline, headers=headers, json={
        "title": "实时仪表板", "parent_id": point["id"], "content": "及时显示客户投诉和线路中断。",
    }).json()
    assert child["parent_id"] == point["id"]
    assert client.patch(endpoint, headers=headers, json={"parent_id": child["id"]}).status_code == 422
    assert client.patch(endpoint, headers=headers, json={"parent_id": "missing"}).status_code == 422

    repository = WorkspaceStore(isolated_workspace.path)
    assert repository.material(owner["user"]["id"], cid, material["id"])["outline_points"] == [expected, child]
    data = client.get(root, headers=headers).json()
    assert next(item for item in data["materials"] if item["id"] == material["id"])["outline_points"] == [expected, child]
    public_id = publish(client, headers)["public_id"]
    public_root = f"/api/workspace/public/profiles/{public_id}/courses/{cid}"
    public_material = next(item for item in client.get(public_root).json()["materials"] if item["id"] == material["id"])
    assert public_material["outline_points"] == [
        {key: item[key] for key in ("id", "title", "source_id", "parent_id", "content")} for item in (expected, child)
    ]
    assert client.patch(endpoint.replace(root, public_root), json={"mastered": False}).status_code in {404, 405}


def test_academic_translations_persist_and_keep_existing_course_content(client, isolated_workspace):
    from backend.app.services.workspace_guide import guide_plan

    payload, owner = register(client, major="Information Management and Information Systems")
    _, visitor = register(client, "Course Visitor")
    cid = course(client, owner, name="Probability Theory")
    upload(client, owner, cid)
    materials = isolated_workspace.materials(cid)
    original = isolated_workspace.course(payload["user"]["id"], cid)
    fingerprint = guide_plan(original, materials)["fingerprint"]
    root = f"/api/workspace/courses/{cid}"
    public_id = publish(client, owner)["public_id"]
    public_root = f"/api/workspace/public/profiles/{public_id}"
    edit = {"name_en": "  Introduction to Probability  "}

    assert client.patch(root + "/english-name", headers=visitor, json=edit).status_code == 404
    assert client.patch(public_root + f"/courses/{cid}/english-name", json=edit).status_code in {404, 405}
    changed = client.patch(root + "/english-name", headers=owner, json=edit)
    assert changed.status_code == 200
    assert changed.json() == {**original, "name_en": "Introduction to Probability"}

    edit = {"name_zh": "  概率论导论  "}
    assert client.patch(root + "/names", headers=visitor, json=edit).status_code == 404
    assert client.patch(public_root + f"/courses/{cid}/names", json=edit).status_code in {404, 405}
    translated = client.patch(root + "/names", headers=owner, json=edit)
    assert translated.status_code == 200
    assert translated.json() == {**changed.json(), "name_zh": "概率论导论"}
    assert guide_plan(translated.json(), materials)["fingerprint"] == fingerprint
    assert client.get(public_root + f"/courses/{cid}").json()["course"] == translated.json()

    edited = client.patch("/api/workspace/profile", headers=owner, json={
        "major": "Information Management and Information Systems",
        "major_en": "Information Systems Management",
        "major_zh": "信息系统管理",
    })
    assert edited.status_code == 200
    assert client.get(public_root).json()["profile"]["major_en"] == "Information Systems Management"
    assert client.get(public_root).json()["profile"]["major_zh"] == "信息系统管理"
    login = client.post("/api/auth/login", json={
        "student_id": payload["user"]["name"], "password": "course-test-password",
    })
    assert login.json()["user"]["major_en"] == "Information Systems Management"
    assert login.json()["user"]["major_zh"] == "信息系统管理"


def test_non_owner_cannot_change_published_records_even_using_private_routes(client):
    _, owner = register(client)
    _, visitor = register(client, 'Public Visitor')
    cid = course(client, owner)
    material = upload(client, owner, cid).json()
    public_id = publish(client, owner)['public_id']
    own_root = f'/api/workspace/courses/{cid}'
    public_root = f'/api/workspace/public/profiles/{public_id}/courses/{cid}'
    before = client.get(own_root, headers=owner).json()
    operations = [('', 'PATCH', {}), ('/guide', 'POST', {}), ('/materials', 'DELETE', None),
                  (f'/materials/{material["id"]}', 'DELETE', None),
                  (f'/materials/{material["id"]}/analyze', 'POST', {}),
                  (f'/materials/{material["id"]}/understand', 'POST', {}),
                  ('/ask', 'POST', {'question': 'Explain'}),
                  ('/practice', 'POST', {'exercise_id': material['exercises'][0]['id'], 'answer': 'modified'})]
    for suffix, method, body in operations:
        assert client.request(method, public_root + suffix, json=body).status_code in {404, 405}
        assert client.request(method, own_root + suffix, headers=visitor, json=body).status_code in {404, 405}
    assert client.post(own_root + '/materials', params={'filename':'injected.txt'}, headers=visitor, content=b'Attempted change').status_code == 404
    assert client.post(public_root + '/materials', params={'filename':'injected.txt'}, content=b'Attempted change').status_code == 405
    assert client.get(own_root, headers=owner).json() == before
    assert client.patch('/api/workspace/sharing', json={'is_public': False}).status_code == 401
    publish(client, visitor, False)
    assert client.get(f'/api/workspace/public/profiles/{public_id}').status_code == 200


def test_revocation_removes_directory_entry_and_invalidates_content_and_previews(client):
    _, owner = register(client)
    cid = course(client, owner)
    material = upload(client, owner, cid, pdf_with_math_cmap(), 'math.pdf').json()
    public_id = publish(client, owner)['public_id']
    root = f'/api/workspace/public/profiles/{public_id}'
    detail = root + f'/courses/{cid}'
    preview = detail + f'/materials/{material["id"]}/pages/1/preview'
    response = client.get(preview)
    assert response.status_code == 200 and response.headers['content-type'] == 'image/png'
    assert 'no-store' in response.headers['cache-control']
    publish(client, owner, False)
    assert client.get('/api/workspace/public/profiles').json()['profiles'] == []
    for path in [root, detail, preview, detail + f'/materials/{material["id"]}/figures/any',
                 detail + f'/materials/{material["id"]}/blocks/any/preview']:
        assert client.get(path).status_code == 404
    assert client.get(f'/api/workspace/courses/{cid}', headers=owner).status_code == 200


def test_public_ids_cannot_cross_into_another_persons_private_course(client):
    _, first = register(client)
    _, second = register(client, 'Private Classmate')
    cid = course(client, second)
    material = upload(client, second, cid).json()
    public_id = publish(client, first)['public_id']
    root = f'/api/workspace/public/profiles/{public_id}/courses/{cid}'
    assert client.get(root).status_code == 404
    assert client.get(root + f'/materials/{material["id"]}/pages/1/preview').status_code == 404
    assert client.get(root + f'/materials/{material["id"]}/figures/any').status_code == 404


@pytest.mark.parametrize('value', ['true', 1, None, {}, []])
def test_publication_requires_explicit_boolean(client, value):
    _, headers = register(client)
    assert client.patch('/api/workspace/sharing', headers=headers, json={'is_public': value}).status_code == 422
    assert client.get('/api/workspace/public/profiles').json()['profiles'] == []


def test_legacy_profiles_remain_private_and_can_opt_in(client, isolated_workspace):
    payload, headers = register(client)
    with isolated_workspace.connect() as db:
        profile = json.loads(db.execute('SELECT profile FROM profiles WHERE id=?', (payload['user']['id'],)).fetchone()[0])
        profile.pop('is_public'); profile.pop('public_id')
        db.execute('UPDATE profiles SET profile=? WHERE id=?', (json.dumps(profile), payload['user']['id']))
    assert client.get('/api/workspace/public/profiles').json()['profiles'] == []
    assert publish(client, headers)['is_public'] is True


def test_removed_demo_can_register_as_an_authenticated_private_profile(client):
    response = client.post('/api/auth/register', json={'student_id':'50106065', 'name':'江昊', 'major':'CS', 'password':'real-password'})
    assert response.status_code == 200
    assert response.json()['user']['is_demo'] is False
    assert response.json()['user']['is_public'] is False
    assert client.post('/api/auth/login', json={'student_id':'50106065'}).status_code == 401
    assert client.post('/api/auth/login', json={'student_id':'50106065', 'password':'real-password'}).status_code == 200


def test_public_guide_keeps_learning_content_but_excludes_generation_internals(client, isolated_workspace):
    from tests.test_workspace_guide import rich_section, overview_output
    from backend.app.services.workspace_guide import guide_plan
    payload, headers = register(client)
    cid = course(client, headers)
    material = upload(client, headers, cid).json()
    original = rich_section()
    section = json.loads(json.dumps(original).replace('sample:p1', material['pages'][0]['id']))
    section.update(id='section_1', source_ids=[material['pages'][0]['id']])
    plan = guide_plan(isolated_workspace.course(payload['user']['id'], cid), isolated_workspace.materials(cid))
    guide = dict(status='ready', fingerprint=plan['fingerprint'], sections=[section], overview=overview_output(),
                 model_signature='private-provider-signature', request_metrics=[{'private_metadata':'not-public'}])
    with isolated_workspace.connect() as db:
        db.execute('INSERT INTO course_guides VALUES (?, ?)', (cid, json.dumps(guide)))
    public_id = publish(client, headers)['public_id']
    data = client.get(f'/api/workspace/public/profiles/{public_id}/courses/{cid}').json()
    assert data['guide']['sections'][0]['points'] == section['points']
    assert data['guide']['overview'] == overview_output()
    assert 'private-provider-signature' not in json.dumps(data)
    assert 'private_metadata' not in json.dumps(data)
