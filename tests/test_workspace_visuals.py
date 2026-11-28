"""Source artwork extraction, owner-scoped delivery and grounded declarative notes."""
import asyncio
import copy
import io
import zipfile

import pytest
from PIL import Image
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject

from backend.app.models.workspace import KnowledgeDiagram, ModelConfig
from backend.app.services import workspace_ai, workspace_guide
from backend.app.services.material_parser import extract_material
from backend.app.services.material_visuals import pdf_figures, render_source_figure
from backend.app.services.workspace_visuals import gate_diagrams, validate_diagrams
from tests.test_workspace import register, course, upload, pptx
from tests.test_workspace_guide import CONFIG, provider, section_output


def diagram(kind='flow', **kwargs):
    value = dict(kind=kind, title_zh='知识关系', title_en='Knowledge relationships',
        reading_zh='从输入沿箭头读到输出。', reading_en='Follow the arrows from input to output.',
        takeaway_zh='输入经过处理得到输出。', takeaway_en='Processing transforms input into output.',
        evidence='illustration', source_ids=['m:p1'],
        nodes=[dict(id='a', label_zh='输入', label_en='Input'), dict(id='b', label_zh='输出', label_en='Output')],
        edges=[dict(from_id='a', to_id='b')])
    value.update(kwargs)
    return KnowledgeDiagram(**value).model_dump()


def source(**kwargs):
    value = dict(id='m:p1', material_id='m', filename='source.pdf', number=1, title='Process',
                 text='Input goes to output. x: 1, 2; y: 10, 20.', quality={})
    value.update(kwargs)
    return value


def vector_pdf():
    writer = PdfWriter()
    page = writer.add_blank_page(600, 500)
    content = DecodedStreamObject()
    content.set_data(b'0 0 1 RG 2 w 100 100 m 500 100 l S 100 100 m 100 400 l S 100 110 m 200 150 300 450 500 300 c S')
    page[NameObject('/Contents')] = writer._add_object(content)
    output = io.BytesIO(); writer.write(output)
    return output.getvalue()


def scanned_pdf():
    writer = PdfWriter(); page = writer.add_blank_page(300, 200)
    picture = DecodedStreamObject()
    picture.set_data(Image.new('RGB', (300, 200), '#aaccee').tobytes())
    picture.update({NameObject('/Type'): NameObject('/XObject'), NameObject('/Subtype'): NameObject('/Image'),
        NameObject('/Width'): NumberObject(300), NameObject('/Height'): NumberObject(200),
        NameObject('/ColorSpace'): NameObject('/DeviceRGB'), NameObject('/BitsPerComponent'): NumberObject(8)})
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/XObject'): DictionaryObject({NameObject('/Im0'): writer._add_object(picture)})})
    content = DecodedStreamObject(); content.set_data(b'q 300 0 0 200 0 0 cm /Im0 Do Q')
    page[NameObject('/Contents')] = writer._add_object(content)
    output = io.BytesIO(); writer.write(output); return output.getvalue()


def image_pptx():
    base = pptx(['', 'The process converts input to output.'], order=[2, 1])
    image = io.BytesIO(); Image.new('RGB', (400, 200), '#2244aa').save(image, format='PNG')
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(base)) as original, zipfile.ZipFile(output, 'w') as archive:
        for name in original.namelist():
            value = original.read(name)
            if name.endswith('slide1.xml'):
                value = value.replace(b'</p:sld>', b'<p:pic xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:blipFill><a:blip r:embed="image1"/></p:blipFill></p:pic></p:sld>')
            archive.writestr(name, value)
        archive.writestr('ppt/slides/_rels/slide1.xml.rels', '<Relationships><Relationship Id="image1" Target="../media/chart.png"/></Relationships>')
        archive.writestr('ppt/media/chart.png', image.getvalue())
    return output.getvalue()


@pytest.mark.parametrize('make', [vector_pdf, scanned_pdf])
def test_pdf_artwork_retains_vector_curves_and_full_page_scans(make):
    raw = make(); figures = pdf_figures(raw)
    assert figures[1] and len(figures[1]) <= 4
    png = render_source_figure(raw, 1, figures[1][0])
    with Image.open(io.BytesIO(png)) as image:
        assert image.format == 'PNG' and min(image.size) > 100
    parsed = extract_material('artwork.pdf', raw, 'm')
    assert parsed['pages'][0]['quality']['visual_only'] is True
    assert parsed['pages'][0]['text'] == '' and parsed['readable_pages'] == 0


def test_pptx_uses_presentation_order_and_preserves_image_only_slide():
    raw = image_pptx(); parsed = extract_material('slides.pptx', raw, 'm')
    assert [p['number'] for p in parsed['pages']] == [1, 2]
    assert parsed['pages'][1]['quality']['visual_only']
    figure = parsed['pages'][1]['figures'][0]
    assert figure['id'] == 'p2_figure1'
    with Image.open(io.BytesIO(render_source_figure(raw, 2, figure))) as image:
        assert image.size == (400, 200)
    assert parsed['figure_count'] == 1


def test_source_figure_api_is_owner_scoped_and_hides_zip_members(client):
    _, headers = register(client); cid = course(client, headers)
    added = upload(client, headers, cid, image_pptx(), 'slides.pptx')
    assert added.status_code == 201
    material = added.json(); figure = material['pages'][1]['figures'][0]
    assert 'member' not in figure
    root = f'/api/workspace/courses/{cid}/materials/{material["id"]}/figures/'
    response = client.get(root + figure['id'], headers=headers)
    assert response.status_code == 200 and response.headers['content-type'] == 'image/png'
    assert response.headers['cache-control'] == 'private, no-store'
    assert client.get(root + 'unknown', headers=headers).status_code == 404
    _, other = register(client, 'Other visual student')
    assert client.get(root + figure['id'], headers=other).status_code == 404
    assert client.get(root + figure['id']).status_code == 401
    client.delete(f'/api/workspace/courses/{cid}/materials/{material["id"]}', headers=headers)
    assert client.get(root + figure['id'], headers=headers).status_code == 404


def test_source_picture_requires_the_actual_pptx_picture_not_another_on_same_slide():
    sources = [source(filename='slides.pptx', figures=[dict(id='p1_figure1'), dict(id='p1_figure2')])]
    section = section_output(sources)
    section['points'][0]['diagrams'] = [diagram('source_figure', evidence='source_image', figure_id='p1_figure2')]
    gate_diagrams(section, sources, {'m:p1', 'm:p1#p1_figure1'})
    visual = section['points'][0]['diagrams'][0]
    assert visual['evidence'] == 'needs_review' and '尚未核实' in visual['reading_zh']
    section['points'][0]['diagrams'] = [diagram('source_figure', evidence='source_image', figure_id='p1_figure2')]
    gate_diagrams(section, sources, {'m:p1', 'm:p1#p1_figure2'})
    assert section['points'][0]['diagrams'][0]['evidence'] == 'source_image'


@pytest.mark.parametrize('kind', ['bar', 'line', 'scatter'])
def test_chart_data_must_match_literal_source_numbers(kind):
    sources = [source()]; section = section_output(sources)
    good = diagram(kind, evidence='source_text', data=[dict(x=1, y=10, label_zh='甲', label_en='A'), dict(x=2, y=20, label_zh='乙', label_en='B')])
    section['points'][0]['diagrams'] = [copy.deepcopy(good)]
    gate_diagrams(section, sources, set())
    assert section['points'][0]['diagrams'][0]['evidence'] == 'source_text'
    good['data'][1]['y'] = 999
    section['points'][0]['diagrams'] = [good]; gate_diagrams(section, sources, set())
    assert section['points'][0]['diagrams'][0]['evidence'] == 'needs_review'
    assert section['points'][0]['diagrams'][0]['data'] == []


def test_invalid_relationships_and_citations_do_not_render_as_verified():
    sources = [source()]; section = section_output(sources)
    section['points'][0]['diagrams'] = [diagram(edges=[dict(from_id='a', to_id='missing')])]
    gate_diagrams(section, sources, set())
    assert section['points'][0]['diagrams'][0]['nodes'] == []
    section['points'][0]['diagrams'] = [diagram(source_ids=['other:p1'])]
    with pytest.raises(workspace_ai.ModelUnavailable, match='无效'):
        validate_diagrams(section, sources, set())


def test_image_only_sources_cannot_invent_knowledge_when_image_input_is_off():
    sources = [source(text='', quality={'visual_only': True}, figures=[dict(id='p1_figure1')])]
    section = section_output(sources)
    section['points'][0]['diagrams'] = [diagram()]
    workspace_guide.gate_uncertain_layout(section, sources, set())
    assert section['coverage'][0]['disposition'] == 'needs_review'
    assert section['points'][0]['title_zh'] == '图片页内容待识别'
    assert all(d['kind'] == 'source_figure' for d in section['points'][0]['diagrams'])
    workspace_guide.validate_section(section, sources)


def test_upload_during_running_guide_is_rejected_atomically(client, isolated_workspace):
    _, headers = register(client); cid = course(client, headers)
    upload(client, headers, cid)
    materials = isolated_workspace.materials(cid)
    plan = workspace_guide.guide_plan(isolated_workspace.course(isolated_workspace.authenticate(headers['Authorization'][7:])['id'], cid), materials)
    isolated_workspace.claim_guide(cid, workspace_guide.new_guide(plan, ModelConfig(**CONFIG['model_config_override'])))
    assert upload(client, headers, cid, b'Next source').status_code == 409
    assert len(isolated_workspace.materials(cid)) == 1


def test_new_upload_reuses_completed_batches_and_restart_remains_explicit(client, provider):
    calls, _ = provider
    _, headers = register(client); cid = course(client, headers)
    root = f'/api/workspace/courses/{cid}'
    first = upload(client, headers, cid, b'Input goes through processing into output.').json()
    assert client.post(root + '/guide', headers=headers, json=CONFIG).status_code == 202
    before = len(calls)
    upload(client, headers, cid, b'Second material explains a new concept.', 'second.txt')
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready' and guide['reused_batches'] == 1
    assert len(calls) - before == 3  # only new source read + review, then new overview
    assert guide['sections'][0]['source_ids'] == [first['pages'][0]['id']]
    before = len(calls)
    client.post(root + '/guide', headers=headers, json={**CONFIG, 'restart': True})
    assert len(calls) - before == 5


def test_model_diagrams_pass_through_read_review_and_course_delivery(client, provider, monkeypatch):
    import tests.test_workspace_guide as fixtures
    original = fixtures.section_output
    def with_diagrams(sources):
        section = original(sources)
        section['points'][0]['diagrams'] = [diagram(source_ids=[sources[0]['id']])]
        return section
    monkeypatch.setattr(fixtures, 'section_output', with_diagrams)
    _, headers = register(client); cid = course(client, headers)
    upload(client, headers, cid, b'Input goes through processing to become output.')
    root = f'/api/workspace/courses/{cid}'
    client.post(root + '/guide', headers=headers, json=CONFIG)
    guide = client.get(root, headers=headers).json()['guide']
    assert guide['status'] == 'ready' and guide['sections'][0]['visual_schema_version'] == 1
    assert guide['sections'][0]['points'][0]['diagrams'][0]['kind'] == 'flow'
    assert guide['sections'][0]['points'][0]['diagrams'][0]['evidence'] == 'illustration'


def test_pptx_image_input_is_opt_in_and_exposes_no_archive_path(client, isolated_workspace):
    _, headers = register(client); cid = course(client, headers)
    material = upload(client, headers, cid, image_pptx(), 'slides.pptx').json()
    saved = isolated_workspace.materials(cid)[0]
    sources = [workspace_ai.source_view(page, saved) for page in saved['pages']]
    owner = isolated_workspace.authenticate(headers['Authorization'][7:])['id']
    config = ModelConfig(**CONFIG['model_config_override'])
    assert asyncio.run(workspace_ai.image_inputs(owner, cid, sources, config)) == {}
    config.use_page_images = True
    result = asyncio.run(workspace_ai.image_inputs(owner, cid, sources, config))
    assert len(result['page_images']) == 1
    assert result['page_images'][0]['figure_id'] == 'p2_figure1'
    assert result['page_images'][0]['data_url'].startswith('data:image/png;base64,')
    assert 'member' not in str(sources) and 'ppt/media/' not in str(sources)


@pytest.mark.parametrize('text,values', [('第1周10份，第2周20份，第3周15份。', [(1,10),(2,20),(3,15)]), ('x=1,2; values=1,000 and -0.5', [(1,1000),(2,-.5)]), ('x=1 and 2; y=.5 and .25', [(1,.5),(2,.25)])])
def test_numeric_evidence_handles_chinese_labels_lists_thousands_and_decimals(text,values):
    sources=[source(text=text)]; section=section_output(sources)
    section['points'][0]['diagrams']=[diagram('line',evidence='source_text',data=[dict(x=x,y=y,label_zh='值',label_en='Value') for x,y in values])]
    gate_diagrams(section,sources,set())
    assert section['points'][0]['diagrams'][0]['evidence']=='source_text'


def test_explicit_regeneration_locally_upgrades_legacy_source_artwork(client, provider, isolated_workspace):
    _, headers=register(client); cid=course(client,headers)
    added=upload(client,headers,cid,vector_pdf(),'legacy.pdf').json()
    material=isolated_workspace.materials(cid)[0]
    material.pop('visual_extraction_version'); material.pop('figure_count')
    for page in material['pages']: page.pop('figures')
    isolated_workspace.save_material(cid,material)
    root=f'/api/workspace/courses/{cid}'
    response=client.post(root+'/guide',headers=headers,json={**CONFIG,'restart':True})
    assert response.status_code==202
    detail=client.get(root,headers=headers).json()
    assert detail['materials'][0]['figure_count']>0
    assert detail['materials'][0]['pages'][0]['id']==added['pages'][0]['id']
    assert detail['guide']['sections'][0]['points'][0]['diagrams'][0]['kind']=='source_figure'


def test_manual_page_analysis_also_withholds_image_only_knowledge_when_vision_is_off(client):
    _,headers=register(client);cid=course(client,headers)
    material=upload(client,headers,cid,vector_pdf(),'image-only.pdf').json()
    root=f'/api/workspace/courses/{cid}'
    response=client.post(root+f'/materials/{material["id"]}/analyze',headers=headers,json=CONFIG)
    assert response.status_code==202
    saved=client.get(root,headers=headers).json()['materials'][0]
    assert saved['status']=='needs_review' and saved['lessons']==[]
    assert '图片' in saved['analysis_note']
