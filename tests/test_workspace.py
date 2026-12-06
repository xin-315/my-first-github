"""Personal profiles, real file extraction, ownership and grounded learning flows."""

import asyncio
import io
import json
import zipfile
from xml.sax.saxutils import escape

import pytest
from fastapi import HTTPException

from backend.app.services import workspace_ai
from backend.app.services.material_parser import extract_material
from backend.app.services.workspace_store import WorkspaceStore


def register(client, name="Personal Henry", major="商业管理与信息系统"):
    response = client.post("/api/auth/register", json={
        "student_id": "", "name": name, "major": major, "password": "course-test-password"
    })
    assert response.status_code == 200, response.text
    payload = response.json()
    return payload, {"Authorization": "Bearer " + payload["session_token"]}


def course(client, headers, name="关系数据库"):
    response = client.post("/api/workspace/courses", headers=headers,
                           json={"name": name, "goal": "期末理解主键、外键与第三范式"})
    assert response.status_code == 201
    return response.json()["id"]


def upload(client, headers, course_id, raw=None, filename="数据库.txt"):
    if raw is None:
        raw = "主键与外键\n主键唯一标识一行。外键引用另一张表。\n例题 1\n学生表中哪个字段是主键？\n答案：student_id".encode()
    return client.post(f"/api/workspace/courses/{course_id}/materials", headers=headers,
                       params={"filename": filename}, content=raw)


def pptx(pages, order=None):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        order = order or list(range(1, len(pages) + 1))
        archive.writestr("ppt/presentation.xml", '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:sldIdLst>' + ''.join(f'<p:sldId id="{i + 255}" r:id="rId{i}"/>' for i in order) + '</p:sldIdLst></p:presentation>')
        archive.writestr("ppt/_rels/presentation.xml.rels", '<Relationships>' + ''.join(f'<Relationship Id="rId{i}" Target="slides/slide{i}.xml"/>' for i in range(1, len(pages) + 1)) + '</Relationships>')
        for index, text in enumerate(pages, 1):
            archive.writestr(f"ppt/slides/slide{index}.xml", '<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">' + ''.join(f'<a:p><a:r><a:t>{escape(line)}</a:t></a:r></a:p>' for line in text.splitlines()) + '</p:sld>')
    return output.getvalue()


def test_new_profile_is_blank_and_persistent(client, isolated_workspace):
    payload, headers = register(client)
    assert payload["user"]["is_demo"] is False
    assert payload["user"]["major"] == "商业管理与信息系统"
    assert payload["user"]["streak_days"] == 0
    assert client.get("/api/workspace", headers=headers).json()["courses"] == []
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.authenticate(payload["session_token"])["id"] == payload["user"]["id"]
    assert restarted.find_profile("personal henry") is not None


def test_profile_login_password_and_duplicate_name(client):
    payload, headers = register(client)
    duplicate = client.post("/api/auth/register", json={"student_id": "another", "name": "PERSONAL HENRY", "major": "CS"})
    assert duplicate.status_code == 409
    assert client.post("/api/auth/login", json={"student_id": "Personal Henry", "password": "wrong"}).status_code == 401
    response = client.post("/api/auth/login", json={"student_id": "Personal Henry", "password": "course-test-password"})
    assert response.json()["user"]["id"] == payload["user"]["id"]
    assert response.json()["session_token"] != payload["session_token"]


def test_only_wu_sample_remains_and_does_not_get_personal_storage(client):
    demos = client.get("/api/auth/demo-users").json()
    assert {item["id"] for item in demos["data"]} == {"50106070"}
    assert all(item["is_demo"] for item in demos["data"])
    for item in demos["data"]:
        payload = client.post("/api/auth/login", json={"student_id": item["id"]}).json()
        assert payload["user"]["is_demo"]
        assert client.get("/api/workspace", headers={"Authorization": "Bearer " + payload["session_token"]}).status_code == 401


@pytest.mark.parametrize("name", ["吴宇轩", "50106070"])
def test_cannot_register_reserved_demo_identity(client, name):
    assert client.post("/api/auth/register", json={"student_id": name, "name": name, "major": "CS"}).status_code == 409


def test_workspace_requires_valid_session(client):
    assert client.get("/api/workspace").status_code == 401
    assert client.get("/api/workspace", headers={"Authorization": "Bearer invalid"}).status_code == 401
    assert client.patch("/api/workspace/profile", json={"major": "CS"}).status_code == 401


def test_edit_major_persists_and_preserves_learning_data(client, isolated_workspace):
    payload, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id).json()
    root = f"/api/workspace/courses/{course_id}"
    client.post(root + "/practice", headers=headers, json={
        "exercise_id": material["exercises"][0]["id"], "answer": "student_id"
    })
    before = client.get(root, headers=headers).json()
    response = client.patch("/api/workspace/profile", headers=headers, json={"major": "  计算机科学 / Computer Science  "})
    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile == {**payload["user"], "major": "计算机科学 / Computer Science",
                       "role": "计算机科学 / Computer Science", "subject_label": "计算机科学 / Computer Science"}
    assert client.get(root, headers=headers).json() == before
    assert client.get("/api/workspace", headers=headers).json()["profile"] == profile
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.authenticate(payload["session_token"]) == profile
    logged_in = client.post("/api/auth/login", json={
        "student_id": payload["user"]["name"], "password": "course-test-password"
    })
    assert logged_in.json()["user"] == profile


@pytest.mark.parametrize("major", ["", "   ", "专" * 121, None, 123])
def test_edit_major_rejects_invalid_input(client, major):
    payload, headers = register(client)
    assert client.patch("/api/workspace/profile", headers=headers, json={"major": major}).status_code == 422
    assert client.get("/api/workspace", headers=headers).json()["profile"] == payload["user"]


def test_edit_major_is_scoped_to_session_owner(client):
    first, headers = register(client)
    second, second_headers = register(client, "Second Student", "数学")
    response = client.patch("/api/workspace/profile", headers=headers, json={
        "major": "专" * 120, "owner": second["user"]["id"], "id": second["user"]["id"],
        "name": "Other Name", "is_demo": True,
    })
    assert response.status_code == 200
    assert response.json()["profile"]["id"] == first["user"]["id"]
    assert response.json()["profile"]["name"] == first["user"]["name"]
    assert response.json()["profile"]["is_demo"] is False
    assert client.get("/api/workspace", headers=second_headers).json()["profile"] == second["user"]


def test_courses_materials_and_answers_are_isolated(client):
    _, first = register(client)
    _, second = register(client, "Another Student")
    first_course = course(client, first)
    material = upload(client, first, first_course).json()
    assert client.get("/api/workspace", headers=second).json()["courses"] == []
    root = f"/api/workspace/courses/{first_course}"
    assert client.get(root, headers=second).status_code == 404
    assert upload(client, second, first_course).status_code == 404
    assert client.post(f'{root}/materials/{material["id"]}/analyze', headers=second, json={}).status_code == 404
    assert client.post(root + "/ask", headers=second, json={"question": "主键是什么"}).status_code == 404
    assert client.post(root + "/practice", headers=second, json={"exercise_id": material["exercises"][0]["id"], "answer": "x"}).status_code == 404


def test_upload_extracts_source_exercise_without_sending_reference_in_catalogue(client):
    _, headers = register(client)
    course_id = course(client, headers)
    response = upload(client, headers, course_id)
    assert response.status_code == 201
    material = response.json()
    assert material["pages"][0]["number"] == 1
    assert material["pages"][0]["kind"] == "section"
    assert len(material["exercises"]) == 1
    assert "reference_answer" not in material["exercises"][0]
    assert material["exercises"][0]["has_reference_answer"]
    assert "student_id" not in material["exercises"][0]["prompt"]
    data = client.get(f"/api/workspace/courses/{course_id}", headers=headers).json()
    assert data["plan"][0]["source_id"] == material["pages"][0]["id"]
    assert data["attempts"] == []


def test_pptx_real_presentation_order_is_used():
    data = extract_material("lecture.pptx", pptx(["第一张\n核心概念", "第二张\n例题 1\n1+1=?\n答案：2"], [2, 1]), "mat")
    assert [page["title"] for page in data["pages"]] == ["第二张", "第一张"]
    assert data["pages"][0]["number"] == 1
    assert data["pages"][0]["kind"] == "slide"


def test_docx_text_sections_are_not_claimed_as_physical_pages():
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, "w") as archive:
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>测试学习笔记</w:t></w:r></w:p></w:body></w:document>')
    page = extract_material("notes.docx", raw.getvalue(), "mat")["pages"][0]
    assert page["text"] == "测试学习笔记"
    assert page["kind"] == "section"


@pytest.mark.parametrize("filename,raw,status", [
    ("old.ppt", b"data", 415), ("bad.pptx", b"not zip", 422),
    ("empty.txt", b"", 422), ("binary.txt", b"a\x00b", 422),
    ("script.html", b"<script>bad</script>", 415), ("huge.txt", b"x" * (12 * 1024 * 1024 + 1), 413),
])
def test_invalid_uploads_do_not_create_materials(client, filename, raw, status):
    _, headers = register(client)
    course_id = course(client, headers)
    assert upload(client, headers, course_id, raw, filename).status_code == status
    assert client.get(f"/api/workspace/courses/{course_id}", headers=headers).json()["materials"] == []


def test_image_only_pdf_is_rejected_with_actionable_message():
    from pypdf import PdfWriter
    raw = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(600, 800)
    writer.write(raw)
    with pytest.raises(HTTPException) as error:
        extract_material("scan.pdf", raw.getvalue(), "mat")
    assert error.value.status_code == 422
    assert "OCR" in error.value.detail


def test_pdf_text_preserves_physical_page_and_exercise():
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
    writer = PdfWriter()
    page = writer.add_blank_page(600, 800)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({
        NameObject("/F1"): writer._add_object(font)})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 30 750 Td (Primary key) Tj 0 -20 Td (Exercise 1) Tj 0 -20 Td (Identify the primary key.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    raw = io.BytesIO()
    writer.write(raw)
    result = extract_material("lecture.pdf", raw.getvalue(), "mat")
    assert result["pages"][0]["kind"] == "page"
    assert result["pages"][0]["number"] == 1
    assert "Identify the primary key." in result["pages"][0]["text"]


def pdf_with_math_cmap(embedded=False, ambiguous=False, cid_map=False):
    """Real PDF whose font map has both valid math and truncated UTF-16 entries."""
    from pypdf import PdfWriter
    from pypdf.generic import (
        ArrayObject, DecodedStreamObject, DictionaryObject, NameObject, NumberObject,
    )
    writer = PdfWriter()
    page = writer.add_blank_page(600, 800)
    cmap = DecodedStreamObject()
    cmap.set_data(b"""/CIDInit /ProcSet findresource begin 12 dict begin begincmap
/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def
/CMapName /MathTest def /CMapType 2 def
1 begincodespacerange <0000> <FFFF> endcodespacerange
5 beginbfchar
<0001> <D835DC65>
<0002> <D835>
<0003> <DC65>
<0004> <4E2D>
<0005> <006E>
endbfchar endcmap CMapName currentdict /CMap defineresource pop end end""")
    descendant = DictionaryObject({
        NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/CIDFontType2'),
        NameObject('/BaseFont'): NameObject('/MathTest'), NameObject('/DW'): NumberObject(600),
        NameObject('/CIDSystemInfo'): DictionaryObject({
            NameObject('/Registry'): NameObject('/Adobe'), NameObject('/Ordering'): NameObject('/Identity'),
            NameObject('/Supplement'): NumberObject(0),
        }),
    })
    if embedded:
        from fontTools.fontBuilder import FontBuilder
        from fontTools.pens.ttGlyphPen import TTGlyphPen
        from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
        glyphs = ['.notdef', 'x', 'mu', 'sigma.script', 'zh', 'n', 'sigma']
        font_builder = FontBuilder(1000, isTTF=True)
        font_builder.setupGlyphOrder(glyphs)
        charmap = {0x1D465: 'x', 0x1D707: 'mu', 0x1D70E: 'sigma', 0x4E2D: 'zh', 0x6E: 'n'}
        if ambiguous:
            charmap[0xE001] = 'mu'
        font_builder.setupCharacterMap(charmap)
        font_builder.setupGlyf({name: TTGlyphPen(None).glyph() for name in glyphs})
        font_builder.setupHorizontalMetrics({name: (600, 0) for name in glyphs})
        font_builder.setupHorizontalHeader(ascent=800, descent=-200)
        font_builder.setupNameTable({'familyName': 'Math Test', 'styleName': 'Regular', 'psName': 'MathTest'})
        font_builder.setupOS2()
        font_builder.setupPost()
        addOpenTypeFeaturesFromString(font_builder.font, 'feature ssty { sub sigma from [sigma.script]; } ssty;')
        font_bytes = io.BytesIO()
        font_builder.save(font_bytes)
        font_file = DecodedStreamObject()
        font_file.set_data(font_bytes.getvalue())
        descendant[NameObject('/FontDescriptor')] = DictionaryObject({
            NameObject('/Type'): NameObject('/FontDescriptor'), NameObject('/FontName'): NameObject('/MathTest'),
            NameObject('/FontFile2'): writer._add_object(font_file),
        })
        if cid_map:
            mapping = DecodedStreamObject()
            mapping.set_data(b''.join(gid.to_bytes(2, 'big') for gid in [0, 1, 3, 2, 4, 5, 6]))
            descendant[NameObject('/CIDToGIDMap')] = writer._add_object(mapping)
    font = DictionaryObject({
        NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type0'),
        NameObject('/BaseFont'): NameObject('/MathTest'), NameObject('/Encoding'): NameObject('/Identity-H'),
        NameObject('/DescendantFonts'): ArrayObject([writer._add_object(descendant)]),
        NameObject('/ToUnicode'): writer._add_object(cmap),
    })
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({
        NameObject('/F1'): writer._add_object(font),
    })})
    stream = DecodedStreamObject()
    stream.set_data(b'BT /F1 12 Tf 30 750 Td <00010002000400030005> Tj ET')
    page[NameObject('/Contents')] = writer._add_object(stream)
    raw = io.BytesIO()
    writer.write(raw)
    return raw.getvalue()


def test_pdf_math_font_encoding_can_upload_persist_and_be_read(client, isolated_workspace):
    payload, headers = register(client)
    course_id = course(client, headers, '概率论')
    response = upload(client, headers, course_id, pdf_with_math_cmap(), 'normal-distribution.pdf')
    assert response.status_code == 201, response.text
    material = response.json()
    text = material['pages'][0]['text']
    assert text == '𝑥�中�n'
    assert material['warnings']
    json.dumps(material, ensure_ascii=False).encode('utf-8')
    root = f'/api/workspace/courses/{course_id}'
    assert client.get(root, headers=headers).json()['materials'][0] == material
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.material(payload['user']['id'], course_id, material['id'])['pages'][0]['text'] == text


def test_pdf_split_surrogate_pair_keeps_the_original_math_symbol(monkeypatch):
    from pypdf._page import PageObject
    monkeypatch.setattr(PageObject, 'extract_text', lambda *a, **k: '例题 1\n变量 \ud835\udc65，均值 μ，概率 𝑃')
    material = extract_material('math.pdf', pdf_with_math_cmap(), 'math')
    assert material['pages'][0]['text'] == '例题 1\n变量 𝑥，均值 μ，概率 𝑃'
    assert material['warnings'] == []
    json.dumps(material, ensure_ascii=False).encode('utf-8')


@pytest.mark.parametrize('cid_map,expected', [
    (False, '𝑥𝜇中𝜎n'), (True, '𝑥𝜎中𝜇n'),
])
def test_pdf_uses_embedded_cmap_and_script_alternates_to_restore_symbols(cid_map, expected):
    material = extract_material('math.pdf', pdf_with_math_cmap(embedded=True, cid_map=cid_map), 'math')
    assert material['pages'][0]['text'] == expected
    assert material['quality']['recovered_symbols'] == 2
    assert material['quality']['unresolved_symbols'] == 0
    assert material['quality']['ocr_used'] is False
    assert material['warnings'] == []


def test_pdf_ambiguous_embedded_glyph_is_not_guessed():
    material = extract_material('math.pdf', pdf_with_math_cmap(embedded=True, ambiguous=True), 'math')
    assert material['pages'][0]['text'] == '𝑥�中𝜎n'
    assert material['quality']['unresolved_symbols'] == 1
    assert material['quality']['review_pages'] == [1]
    assert material['warnings']


def test_pdf_original_preview_requires_owner_and_preserves_original_bytes(client, isolated_workspace):
    payload, headers = register(client)
    _, other = register(client, 'Second Student')
    course_id = course(client, headers)
    raw = pdf_with_math_cmap()
    material = upload(client, headers, course_id, raw, 'math.pdf').json()
    path = f'/api/workspace/courses/{course_id}/materials/{material["id"]}/pages'
    assert client.get(path + '/1/preview').status_code == 401
    assert client.get(path + '/1/preview', headers=other).status_code == 404
    assert client.get(path + '/0/preview', headers=headers).status_code == 404
    assert client.get(path + '/2/preview', headers=headers).status_code == 404
    response = client.get(path + '/1/preview', headers=headers)
    assert response.status_code == 200
    assert response.headers['content-type'] == 'image/png'
    assert response.content.startswith(b'\x89PNG')
    assert response.headers['cache-control'] == 'private, no-store'
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.material_source(payload['user']['id'], course_id, material['id']) == raw


def test_slide_brief_sends_one_page_and_reuses_saved_result(client, monkeypatch):
    from backend.app.routers import workspace as routes

    _, headers = register(client)
    _, visitor = register(client, "Another student")
    cid = course(client, headers)
    material = upload(client, headers, cid, pptx(["Overview", "Decision making", "Other slide"]), "lecture.pptx").json()
    path = f"/api/workspace/courses/{cid}/materials/{material['id']}/pages/2/brief"
    calls = []

    async def fake(task, sources, schema, config, **options):
        calls.append(sources)
        assert len(sources) == 1 and sources[0]["number"] == 2
        assert sources[0]["text"] == "Decision making"
        assert options["page_images"] is None
        return schema.model_validate({"summary": "本页介绍决策。", "understanding": "从要解决的问题出发。"}).model_dump()

    monkeypatch.setattr(routes, "call_json", fake)
    config = {"model_config_override": {"api_key": "test-key", "model": "test-model"}}
    assert client.post(path, headers=visitor, json=config).status_code == 404
    assert client.post(path, headers=headers, json={}).status_code == 422
    result = client.post(path, headers=headers, json=config)
    assert result.status_code == 200
    assert client.post(path, headers=headers, json={}).json() == result.json()
    assert len(calls) == 1
    saved = client.get(f"/api/workspace/courses/{cid}", headers=headers).json()["materials"][0]["slide_briefs"]
    assert saved == {"2": {"zh": result.json()}}


def test_unresolved_pdf_pages_are_excluded_from_ai_and_exercises(client, monkeypatch):
    from backend.app.services.material_parser import extract_exercises
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id, pdf_with_math_cmap(), 'math.pdf').json()
    assert workspace_ai.retrieve([material], 'n') == []
    assert extract_exercises([dict(id='page', text='例题 1\n求 � 的值', quality={'unresolved_symbols': 1})]) == []
    async def do_not_call(*args, **kwargs):
        pytest.fail('AI must not receive unresolved pages')
    monkeypatch.setattr(workspace_ai, 'call_json', do_not_call)
    root = f'/api/workspace/courses/{course_id}'
    client.post(root + f'/materials/{material["id"]}/analyze', headers=headers, json={})
    result = client.get(root, headers=headers).json()['materials'][0]
    assert result['status'] == 'needs_review'
    assert result['lessons'] == []


def test_no_model_does_not_fake_bilingual_lessons(client):
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id).json()
    root = f'/api/workspace/courses/{course_id}'
    assert client.post(f'{root}/materials/{material["id"]}/analyze', headers=headers, json={}).status_code == 202
    result = client.get(root, headers=headers).json()["materials"][0]
    assert result["status"] == "needs_model"
    assert result["lessons"] == []
    assert result["pages"]


def generated_lesson(page):
    return dict(source_id=page["id"], title_zh="课件中的主键", title_en="Primary key in the source",
                explanation_zh="主键唯一标识记录。", explanation_en="A primary key uniquely identifies a row.",
                study_goal_zh="识别课件中的主键。", study_goal_en="Identify the primary key in the source.",
                study_tasks_zh=["用本页学生表说明主键的作用。"], key_terms=["主键 / Primary key"])


def test_page_notes_publish_fast_pages_while_a_slow_page_is_running(client, monkeypatch):
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id, pptx([f"数据库 {n}\n主键唯一标识记录。" for n in range(4)]), "lecture.pptx").json()
    calls = []
    active = peak = 0
    fourth_finished = None

    async def fake(task, sources, schema, config=None, **kwargs):
        nonlocal active, peak, fourth_finished
        assert len(sources) == 1
        page = sources[0]
        number = page["number"]
        calls.append(number)
        active += 1
        peak = max(peak, active)
        try:
            if number == 1:
                fourth_finished = asyncio.Event()
                await asyncio.wait_for(fourth_finished.wait(), timeout=2)
                saved = workspace_ai.workspace_store.materials(course_id)[0]
                assert saved["status"] == "analyzing"
                assert saved["analyzed_pages"] == 3
            else:
                await asyncio.sleep(0)
            if number == 4:
                fourth_finished.set()
            return {"lessons": [generated_lesson(page)]}
        finally:
            active -= 1
    monkeypatch.setattr(workspace_ai, "call_json", fake)
    monkeypatch.setattr(workspace_ai.settings, "QWEN_API_KEY", "test-key")
    root = f'/api/workspace/courses/{course_id}'
    client.post(f'{root}/materials/{material["id"]}/analyze', headers=headers, json={})
    data = client.get(root, headers=headers).json()
    assert calls == [1, 2, 3, 4]
    assert peak == 3
    assert data["materials"][0]["status"] == "ready"
    assert data["materials"][0]["analyzed_pages"] == 4
    assert {item["source_id"] for item in data["materials"][0]["lessons"]} == {page["id"] for page in material["pages"]}
    assert all(step["ai_ready"] and step["tasks"] for step in data["plan"])


def test_page_notes_resume_saved_results_and_isolate_timeouts(client, monkeypatch):
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id, pptx([f"数据库 {n}" for n in range(7)]), "lecture.pptx").json()
    root = f"/api/workspace/courses/{course_id}"
    analyze = f"{root}/materials/{material['id']}/analyze"
    calls = []
    run = 1

    async def fake(task, sources, schema, config=None, **kwargs):
        assert len(sources) == 1
        page = sources[0]
        calls.append(page["number"])
        await asyncio.sleep(0)
        if run == 1 and page["number"] == 5:
            raise workspace_ai.ModelTimeout("模型响应超时。")
        return {"lessons": [generated_lesson(page)]}

    monkeypatch.setattr(workspace_ai, "call_json", fake)
    monkeypatch.setattr(workspace_ai.settings, "QWEN_API_KEY", "test-key")
    assert client.post(analyze, headers=headers, json={}).status_code == 202
    partial = client.get(root, headers=headers).json()["materials"][0]
    assert partial["status"] == "partial"
    assert partial["analyzed_pages"] == 6
    assert partial["analysis_remaining_pages"] == 1
    assert "只处理剩余 1 页" in partial["analysis_note"]
    assert calls == list(range(1, 8))
    run = 2
    calls.clear()
    assert client.post(analyze, headers=headers, json={}).status_code == 202
    ready = client.get(root, headers=headers).json()["materials"][0]
    assert calls == [5]
    assert ready["status"] == "ready"
    assert ready["analysis_remaining_pages"] == 0
    assert [lesson["source_id"] for lesson in ready["lessons"]] == [page["id"] for page in material["pages"]]
    assert [lesson for i, lesson in enumerate(ready["lessons"], 1) if i != 5] == partial["lessons"]


def test_invalid_ai_citations_are_withheld(client, monkeypatch):
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id).json()
    async def fake(*args, **kwargs):
        return {"lessons": [generated_lesson({"id": "invented-source"})]}
    monkeypatch.setattr(workspace_ai, "call_json", fake)
    monkeypatch.setattr(workspace_ai.settings, "QWEN_API_KEY", "test-key")
    root = f'/api/workspace/courses/{course_id}'
    client.post(f'{root}/materials/{material["id"]}/analyze', headers=headers, json={})
    result = client.get(root, headers=headers).json()["materials"][0]
    assert result["status"] == "needs_model"
    assert result["lessons"] == []
    assert "引用" in result["analysis_note"]


def test_source_retrieval_and_practice_persist_without_model(client, isolated_workspace):
    _, headers = register(client)
    course_id = course(client, headers)
    other_course = course(client, headers, "市场营销")
    material = upload(client, headers, course_id).json()
    root = f"/api/workspace/courses/{course_id}"
    answer = client.post(root + "/ask", headers=headers, json={"question": "主键与外键"}).json()
    assert answer["mode"] == "source_only"
    assert answer["sources"][0]["id"] == material["pages"][0]["id"]
    assert client.post(f"/api/workspace/courses/{other_course}/ask", headers=headers, json={"question": "主键与外键"}).json()["mode"] == "no_evidence"
    response = client.post(root + "/practice", headers=headers, json={"exercise_id": material["exercises"][0]["id"], "answer": "student_id"})
    assert response.json()["verdict"] == "correct"
    assert response.json()["reference_answer"] == "student_id"
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.attempts(course_id)[0]["answer"] == "student_id"
    assert restarted.attempts(other_course) == []
    restored = client.get(root, headers=headers).json()
    assert restored["attempts"][0]["reference_answer"] == "student_id"
    assert "reference_answer" not in restored["materials"][0]["exercises"][0]


@pytest.mark.parametrize("native_envelope", [False, True])
def test_model_http_envelopes_are_validated(monkeypatch, native_envelope):
    import asyncio
    import httpx
    from backend.app.models.workspace import TutorAnswer
    original_client = httpx.AsyncClient
    answer = dict(answer_zh="主键唯一标识记录。", answer_en="A primary key identifies a row.", source_ids=["mat:p1"])
    captured = []
    def respond(request):
        captured.append(json.loads(request.content))
        choice = [{"message": {"content": "```json\n" + json.dumps(answer) + "\n```"}}]
        return httpx.Response(200, json={"output": {"choices": choice}} if native_envelope else {"choices": choice})
    monkeypatch.setattr(workspace_ai.httpx, "AsyncClient", lambda **kwargs: original_client(
        **kwargs, transport=httpx.MockTransport(respond)))
    monkeypatch.setattr(workspace_ai.settings, "QWEN_API_KEY", "test-key")
    monkeypatch.setattr(workspace_ai.settings, "DASHSCOPE_URL", "https://model.example/generation" if native_envelope else "https://model.example/v1/chat/completions")
    result = asyncio.run(workspace_ai.call_json("Explain primary key", [{"id": "mat:p1", "text": "Primary key"}], TutorAnswer))
    assert result == answer
    assert ("input" in captured[0]) == native_envelope


def test_no_reference_solution_does_not_invent_grade(client):
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id, "Exercise 1\nExplain referential integrity.".encode()).json()
    response = client.post(f"/api/workspace/courses/{course_id}/practice", headers=headers,
                           json={"exercise_id": material["exercises"][0]["id"], "answer": "my reasoning"}).json()
    assert response["verdict"] == "insufficient_evidence"
    assert "未自动判分" in response["feedback_zh"]


def test_analysis_claim_deduplicates_and_restart_exposes_interruption(client, isolated_workspace):
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id).json()
    assert isolated_workspace.claim_analysis(material["id"])
    assert not isolated_workspace.claim_analysis(material["id"])
    restarted = WorkspaceStore(isolated_workspace.path)
    assert restarted.materials(course_id)[0]["status"] == "interrupted"


@pytest.mark.parametrize("url", ["http://localhost/v1", "https://127.0.0.1/v1", "https://user:pass@example.com/v1"])
def test_model_override_rejects_private_or_credential_urls(client, url):
    _, headers = register(client)
    course_id = course(client, headers)
    material = upload(client, headers, course_id).json()
    root = f'/api/workspace/courses/{course_id}'
    config = {"model_config_override": {"api_key": "secret-test-key", "api_url": url, "model": "test"}}
    client.post(f'{root}/materials/{material["id"]}/analyze', headers=headers, json=config)
    data = client.get(root, headers=headers).json()
    assert data["materials"][0]["status"] == "needs_model"
    assert "secret-test-key" not in json.dumps(data)


@pytest.mark.parametrize('query', ['x', 'Ｘ', '𝑋', 'σ', '𝜎'])
def test_math_retrieval_normalizes_query_without_rewriting_evidence(query):
    material = dict(filename='math.pdf', pages=[
        dict(id='formula', number=3, title='Normal distribution', text='𝑋 has deviation 𝜎'),
        dict(id='other', number=4, title='Other topic', text='Unrelated material'),
        dict(id='unresolved', number=5, title='X σ', text='X σ �', quality={'unresolved_symbols': 1})])
    results = workspace_ai.retrieve([material], query)
    assert [item['id'] for item in results] == ['formula']
    assert results[0]['text'] == '𝑋 has deviation 𝜎'


def test_english_question_fillers_do_not_create_unrelated_evidence():
    material = dict(filename='math.pdf', pages=[dict(id='page', number=1, title='Introduction',
        text='This is the normal distribution and the variance is one.')])
    assert workspace_ai.retrieve([material], 'Please explain the thermodynamics') == []


def test_deleting_material_cleans_sources_attempts_and_derived_guide_only(client, isolated_workspace):
    payload, headers = register(client)
    cid = course(client, headers)
    removed = upload(client, headers, cid, pdf_with_math_cmap(), 'math.pdf').json()
    kept = upload(client, headers, cid).json()
    other_cid = course(client, headers, '另一门课')
    other = upload(client, headers, other_cid).json()
    for material, course_id in [(removed, cid), (kept, cid), (other, other_cid)]:
        if not material['exercises']:
            material['exercises'] = [dict(id=material['id'] + ':exercise', source_id=material['pages'][0]['id'], reference_answer='1', prompt='1=?')]
            isolated_workspace.save_material(course_id, material)
        isolated_workspace.save_attempt(course_id, dict(exercise_id=material['exercises'][0]['id'], source_id=material['pages'][0]['id'], answer='1'))
    root = f'/api/workspace/courses/{cid}'
    old_guide = {'generation_id': 'old-guide', 'status': 'failed', 'sections': [{'derived': 'removed source'}]}
    isolated_workspace.claim_guide(cid, old_guide)
    response = client.delete(root + '/materials/' + removed['id'], headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert [item['id'] for item in data['materials']] == [kept['id']]
    assert [item['exercise_id'] for item in data['attempts']] == [kept['exercises'][0]['id']]
    assert 'status' not in data['guide']
    assert isolated_workspace.guide(cid) is None
    assert not isolated_workspace.save_guide(cid, old_guide)
    with isolated_workspace.connect() as db:
        assert db.execute('SELECT 1 FROM material_files WHERE material_id=?', (removed['id'],)).fetchone() is None
    assert client.get(root + '/materials/' + removed['id'] + '/pages/1/preview', headers=headers).status_code == 404
    assert client.delete(root + '/materials/' + removed['id'], headers=headers).status_code == 404
    assert isolated_workspace.material(payload['user']['id'], other_cid, other['id'])
    with pytest.raises(HTTPException) as error:
        isolated_workspace.save_attempt(cid, dict(exercise_id=removed['exercises'][0]['id'], source_id=removed['pages'][0]['id'], answer='late'))
    assert error.value.status_code == 409
    data = client.delete(root + '/materials', headers=headers).json()
    assert data['materials'] == data['attempts'] == data['plan'] == []
    assert data['course']['name'] == '关系数据库'
    assert client.delete(root + '/materials', headers=headers).status_code == 200
    assert client.get('/api/workspace', headers=headers).json()['courses'][0]['material_count'] == 0


def test_material_deletion_requires_ownership_and_stays_within_course(client):
    _, first = register(client)
    _, second = register(client, 'Other deleter')
    cid = course(client, first)
    other_cid = course(client, first, 'Other course')
    material = upload(client, first, cid).json()
    root = f'/api/workspace/courses/{cid}/materials'
    for path in [root, root + '/' + material['id']]:
        assert client.delete(path).status_code == 401
        assert client.delete(path, headers=second).status_code == 404
    assert client.delete(f'/api/workspace/courses/{other_cid}/materials/{material["id"]}', headers=first).status_code == 404
    assert len(client.get(f'/api/workspace/courses/{cid}', headers=first).json()['materials']) == 1


def test_sample_uses_the_designated_public_profile_and_respects_unpublishing(client, isolated_workspace, monkeypatch):
    payload, owner = register(client, "Sample material owner")
    _, visitor = register(client, "Sample visitor")
    monkeypatch.setenv("SMARTSTUDY_SAMPLE_PROFILE_ID", payload["user"]["id"])
    cid = course(client, owner)
    other_cid = course(client, visitor)
    worksheet = upload(client, owner, cid).json()
    isolated_workspace.save_attempt(cid, {"exercise_id": worksheet["exercises"][0]["id"], "answer": "private"})
    root = "/api/workspace/public/profiles/sample-study-materials"
    assert client.get(root).status_code == 404

    client.patch("/api/workspace/sharing", headers=owner, json={"is_public": True})
    assert [record["id"] for record in client.get(root).json()["courses"]] == [cid]
    detail = client.get(f"{root}/courses/{cid}").json()
    assert detail["materials"] and detail["attempts"] == []
    assert client.get(f"{root}/courses/{other_cid}").status_code == 404

    client.patch("/api/workspace/sharing", headers=owner, json={"is_public": False})
    assert client.get(f"{root}/courses/{cid}").status_code == 404


def test_delete_course_removes_its_records_and_public_view(client, isolated_workspace):
    from backend.app.services.workspace_guide import guide_plan

    payload, owner = register(client)
    _, visitor = register(client, "Course visitor")
    cid = course(client, owner)
    other_cid = course(client, owner, "Course to keep")
    pdf = upload(client, owner, cid, pdf_with_math_cmap(), "math.pdf").json()
    worksheet = upload(client, owner, cid).json()
    kept = upload(client, owner, other_cid).json()
    isolated_workspace.save_attempt(cid, dict(exercise_id=worksheet["exercises"][0]["id"], answer="student_id"))
    plan = guide_plan(isolated_workspace.course(payload["user"]["id"], cid), isolated_workspace.materials(cid))
    guide = dict(generation_id="old-guide", status="failed", fingerprint=plan["fingerprint"])
    isolated_workspace.claim_guide(cid, guide)
    public_profile = client.patch("/api/workspace/sharing", headers=owner, json={"is_public": True}).json()["profile"]
    public_root = f'/api/workspace/public/profiles/{public_profile["public_id"]}'
    private_course = f"/api/workspace/courses/{cid}"
    public_course = f"{public_root}/courses/{cid}"

    assert client.get(public_course).status_code == 200
    assert client.delete(private_course).status_code == 401
    assert client.delete(private_course, headers=visitor).status_code == 404
    assert client.delete(public_course, headers=visitor).status_code == 405

    assert client.delete(private_course, headers=owner).json() == {"deleted": True}
    assert client.get(private_course, headers=owner).status_code == 404
    assert client.delete(private_course, headers=owner).status_code == 404
    assert client.get(public_course).status_code == 404
    assert [item["id"] for item in client.get(public_root).json()["courses"]] == [other_cid]
    assert [item["id"] for item in client.get("/api/workspace", headers=owner).json()["courses"]] == [other_cid]
    assert isolated_workspace.material(payload["user"]["id"], other_cid, kept["id"])
    assert isolated_workspace.materials(cid) == isolated_workspace.attempts(cid) == []
    assert isolated_workspace.guide(cid) is None
    with isolated_workspace.connect() as db:
        assert db.execute("SELECT 1 FROM material_files WHERE material_id=?", (pdf["id"],)).fetchone() is None
    for write in (lambda: isolated_workspace.save_material(cid, worksheet), lambda: isolated_workspace.claim_guide(cid, guide)):
        with pytest.raises(HTTPException) as error:
            write()
        assert error.value.status_code == 404


@pytest.mark.parametrize('running', ['analysis', 'guide', 'parsing'])
def test_active_model_jobs_block_deletion_without_partial_changes(client, isolated_workspace, running):
    payload, headers = register(client)
    cid = course(client, headers)
    material = (upload(client, headers, cid, pdf_with_math_cmap(), "math.pdf")
                if running == "parsing" else upload(client, headers, cid)).json()
    if running == 'analysis':
        isolated_workspace.claim_analysis(material['id'])
    elif running == 'guide':
        isolated_workspace.claim_guide(cid, dict(generation_id='running', status='generating'))
    else:
        isolated_workspace.claim_understanding(payload["user"]["id"], cid, material["id"])
    root = f'/api/workspace/courses/{cid}'
    if running != 'parsing':
        assert client.delete(root + '/materials/' + material['id'], headers=headers).status_code == 409
        assert client.delete(root + '/materials', headers=headers).status_code == 409
    assert client.delete(root, headers=headers).status_code == 409
    assert isolated_workspace.materials(cid)[0]['id'] == material['id']


def test_guide_cannot_start_from_a_snapshot_taken_before_deletion(client, isolated_workspace):
    from backend.app.models.workspace import ModelConfig
    from backend.app.services.workspace_guide import guide_plan, new_guide
    payload, headers = register(client)
    cid = course(client, headers)
    material = upload(client, headers, cid).json()
    plan = guide_plan(isolated_workspace.course(payload['user']['id'], cid), isolated_workspace.materials(cid))
    candidate = new_guide(plan, ModelConfig())
    client.delete(f'/api/workspace/courses/{cid}/materials/{material["id"]}', headers=headers)
    with pytest.raises(HTTPException) as error:
        isolated_workspace.claim_guide(cid, candidate)
    assert error.value.status_code == 409 and isolated_workspace.guide(cid) is None
