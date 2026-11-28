import pytest

from backend.app.services import study_outline


def test_study_tree_rejects_invalid_sources_and_incomplete_points():
    source = {"title": "信息系统", "translated_title": "Information Systems", "themes": [
        {"title": "系统基础", "translated_title": "System Basics", "subtopics": [], "points": [
            {"title": "反馈", "translated_title": "Feedback", "pages": [31], "idea": "将输出反馈给输入环节。",
             "translated_idea": "Feed the output back to the input."},
        ]},
    ]}
    draft = study_outline.Draft.model_validate(source)
    assert study_outline.validate_tree(draft, {30, 31})[0]["pages"] == [31]
    assert study_outline.validate_tree(draft, {31})[1]["content_en"] == "Feed the output back to the input."
    with pytest.raises(ValueError, match="source page"):
        study_outline.validate_tree(draft, {30})
    with pytest.raises(ValueError, match="actual points"):
        study_outline.validate_tree(draft.model_copy(update={
            "themes": [draft.themes[0].model_copy(update={"points": []})],
        }), {31})


def test_retry_uses_the_completed_sections_for_the_same_material_version(isolated_workspace):
    repo = isolated_workspace
    owner = repo.register("resume-student", "Resume Student", "MIS", "local-password")["id"]
    course = repo.create_course(owner, {"name": "MIS", "goal": "", "color": "blue"})["id"]
    material = "feedback"
    repo.save_material(course, {"id": material, "pages": []})
    state, claimed = repo.claim_study_outline(owner, course, material, "key")
    assert claimed
    progress = {"done": 1, "total": 2, "nodes": [{"id": "1:1"}], "title": "MIS"}
    repo.update_study_outline(owner, course, material, state["job_id"], {**progress, "status": "failed"})
    resumed, claimed = repo.claim_study_outline(owner, course, material, "key")
    assert claimed and resumed["job_id"] != state["job_id"]
    assert {key: resumed[key] for key in progress} == progress
    repo.update_study_outline(owner, course, material, state["job_id"], {"status": "ready"})
    assert repo.material(owner, course, material)["study_outline"]["status"] == "generating"


def test_generation_persists_once_for_matching_source(client, isolated_workspace, monkeypatch):
    from backend.app.routers import workspace

    owner = isolated_workspace.register("outline-student", "Outline Student", "MIS", "local-password")
    course = isolated_workspace.create_course(owner["id"], {"name": "MIS", "goal": "", "color": "blue"})
    auth = {"Authorization": "Bearer " + isolated_workspace.issue_session(owner["id"])}
    course_url = f"/api/workspace/courses/{course['id']}"
    upload = client.post(course_url + "/materials?filename=feedback.txt", headers=auth,
                         content="Feedback\nThe output is returned to correct the input.")
    assert upload.status_code == 201, upload.text
    path = course_url + f"/materials/{upload.json()['id']}/study-outline"
    runs = []

    async def generate(pages, model, language, on_progress, checkpoint):
        runs.append(pages)
        on_progress({"done": 1, "total": 1})
        return {"title": "Information systems", "nodes": [{
            "id": "1", "parent_id": None, "title": "System basics", "pages": [1], "content": "",
        }, {
            "id": "2", "parent_id": "1", "title": "Feedback", "pages": [1], "content": "Output helps correct input.",
        }]}

    monkeypatch.setattr(workspace.study_outline, "generate", generate)
    first = client.post(path, headers=auth)
    assert first.status_code == 202, first.text
    assert first.json()["status"] == "generating"
    second = client.post(path + "?language=en", headers=auth)
    assert second.json()["status"] == "ready"
    material = client.get(course_url, headers=auth).json()["materials"][0]
    assert material["study_outline"]["nodes"][1]["content"] == "Output helps correct input."
    assert len(runs) == 1
    assert client.post(path).status_code == 401

    point_path = path.removesuffix("/study-outline") + "/outline"
    saved = client.post(point_path, headers=auth, json={
        "title": "Feedback", "content": "Output helps correct input.",
        "title_zh": "反馈", "content_zh": "输出用于修正输入。",
    }).json()
    assert saved["title_zh"] == "反馈" and saved["content_zh"] == "输出用于修正输入。"

    async def translate(state, model, target, update):
        assert target == "en"
        return {"title_en": "Information systems", "nodes": [
            {**node, "title_en": node["title"], "content_en": node["content"]} for node in state["nodes"]
        ]}

    monkeypatch.setattr(workspace.study_outline, "translate_saved", translate)
    assert client.post(path + "/translate", headers=auth).json()["status"] == "generating"
    translated = client.get(course_url, headers=auth).json()["materials"][0]["study_outline"]
    assert [node["id"] for node in translated["nodes"]] == [node["id"] for node in material["study_outline"]["nodes"]]
    assert translated["nodes"][1]["pages"] == [1]
    assert translated["nodes"][1]["title_en"] == "Feedback"
    assert client.post(path + "/translate", headers=auth).json()["status"] == "ready"


def test_candidate_translation_reuses_only_matching_source_and_target(client, isolated_workspace, monkeypatch):
    repo = isolated_workspace
    owner = repo.register("candidate-student", "Candidate Student", "Computing", "local-password")["id"]
    course = repo.create_course(owner, {"name": "Computing", "goal": "", "color": "blue"})["id"]
    auth = {"Authorization": "Bearer " + repo.issue_session(owner)}
    course_url = f"/api/workspace/courses/{course}"
    material = client.post(course_url + "/materials?filename=queue.txt", headers=auth,
                           content="Priority Queue\nRemove the element with the highest priority.").json()
    path = course_url + f"/materials/{material['id']}/outline-candidates/translate"
    calls = []

    async def translate(_client, source, _model, language, *, preserve_math):
        assert preserve_math
        calls.append((source, language))
        return {item["id"]: study_outline.Translation(id=item["id"], title="优先队列",
                                                      content="取出优先级最高的元素。") for item in source}

    monkeypatch.setattr(study_outline, "translate_entries", translate)
    entry = {"title": "Priority Queue", "content": "Remove the highest priority element."}
    request = {"language": "zh", "entries": [entry]}
    assert client.post(path, json=request).status_code == 401
    response = client.post(path, headers=auth, json=request)
    assert response.status_code == 200, response.text
    assert response.json()["entries"][0]["title"] == "优先队列"
    assert client.post(path, headers=auth, json=request).json() == response.json()
    assert len(calls) == 1
    request["entries"].append({**entry, "content": "Inspect the highest priority element."})
    assert client.post(path, headers=auth, json=request).status_code == 200
    assert len(calls) == 2
    assert len(calls[-1][0]) == 1

    point_path = path.removesuffix("/outline-candidates/translate") + "/outline"
    assert client.post(point_path, headers=auth, json=entry).status_code == 201
    public_id = repo.set_sharing(owner, True)["public_id"]
    public_path = f"/api/workspace/public/profiles/{public_id}/courses/{course}"
    public_translation = public_path + f"/materials/{material['id']}/outline-candidates/translate"
    assert client.post(public_translation, json={"language": "zh", "entries": [entry]}).status_code == 200
    assert client.post(public_translation, json=request).status_code == 404
    cached = client.get(public_path).json()["materials"][0]["outline_candidate_translations"]
    assert len(cached["zh"]) == 1
    assert len(calls) == 2
    repo.set_sharing(owner, False)
    assert client.post(public_translation, json={"language": "zh", "entries": [entry]}).status_code == 404
