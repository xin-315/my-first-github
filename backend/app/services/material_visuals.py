"""Locally locate source artwork; extracted crops are candidates, not claimed OCR results."""

from __future__ import annotations

import io
import math
import posixpath
from xml.etree import ElementTree as ET

from fastapi import HTTPException

from backend.app.services.material_parser import NS, office_zip
from backend.app.services.pdf_extraction import PDFIUM_LOCK, render_pdf_page

VISUAL_EXTRACTION_VERSION = 1


def pdf_figures(raw: bytes) -> dict[int, list[dict]]:
    import pypdfium2 as pdfium
    import pypdfium2.raw as pdfium_c

    output = {}
    with PDFIUM_LOCK:
        document = pdfium.PdfDocument(raw)
        try:
            for index in range(len(document)):
                page = document[index]
                try:
                    width, height = page.get_size()
                    boxes = []
                    # Form-internal coordinates need matrix composition. Use only top-level
                    # page bounds; rotated or complex artwork is retained as a full-page crop.
                    for object_index, obj in enumerate(page.get_objects(filter=[pdfium_c.FPDF_PAGEOBJ_IMAGE, pdfium_c.FPDF_PAGEOBJ_PATH, pdfium_c.FPDF_PAGEOBJ_FORM], max_depth=1)):
                        if object_index >= 600:
                            break
                        l, b, r, t = obj.get_bounds()
                        if not all(math.isfinite(v) for v in (l, b, r, t)):
                            continue
                        box = [max(0, l / width), max(0, (height - t) / height), min(1, r / width), min(1, (height - b) / height)]
                        w, h = box[2] - box[0], box[3] - box[1]
                        if w < 0 or h < 0 or (w > .94 and h > .94 and obj.type == pdfium_c.FPDF_PAGEOBJ_PATH):
                            continue  # page backgrounds / invalid bounds
                        boxes.append(box)
                    if not boxes:
                        continue
                    if page.get_rotation():
                        groups = [[0, 0, 1, 1]]
                    else:
                        groups = []
                        for box in boxes:
                            # Merge connected vector strokes so axes and curves remain together.
                            merged = box
                            changed = True
                            while changed:
                                changed = False
                                for other in groups[:]:
                                    if merged[0] <= other[2] + .025 and other[0] <= merged[2] + .025 and merged[1] <= other[3] + .025 and other[1] <= merged[3] + .025:
                                        merged = [min(merged[0], other[0]), min(merged[1], other[1]), max(merged[2], other[2]), max(merged[3], other[3])]
                                        groups.remove(other)
                                        changed = True
                            groups.append(merged)
                        groups = [box for box in groups if (box[2] - box[0]) * (box[3] - box[1]) >= .015 and box[2] - box[0] >= .10 and box[3] - box[1] >= .08]
                    groups.sort(key=lambda box: (box[2] - box[0]) * (box[3] - box[1]), reverse=True)
                    if groups:
                        output[index + 1] = [dict(id=f"p{index + 1}_figure{n}", kind="pdf_crop", box=[round(max(0, box[0] - .04), 5), round(max(0, box[1] - .04), 5), round(min(1, box[2] + .04), 5), round(min(1, box[3] + .04), 5)], interpretation="unverified") for n, box in enumerate(groups[:4], 1)]
                finally:
                    page.close()
        finally:
            document.close()
    return output


def pptx_figures(raw: bytes) -> dict[int, list[dict]]:
    output = {}
    with office_zip(raw) as archive:
        targets = {node.attrib["Id"]: node.attrib["Target"] for node in ET.fromstring(archive.read("ppt/_rels/presentation.xml.rels")) if node.attrib.get("TargetMode") != "External"}
        presentation = ET.fromstring(archive.read("ppt/presentation.xml"))
        for number, slide in enumerate(presentation.findall("p:sldIdLst/p:sldId", NS), 1):
            target = targets.get(slide.attrib.get(f'{{{NS["r"]}}}id'))
            if not target:
                continue
            name = target.lstrip("/") if target.startswith("/") else posixpath.normpath("ppt/" + target)
            relname = posixpath.dirname(name) + "/_rels/" + posixpath.basename(name) + ".rels"
            if relname not in archive.namelist():
                continue
            rels = {node.attrib["Id"]: node.attrib["Target"] for node in ET.fromstring(archive.read(relname)) if node.attrib.get("TargetMode") != "External"}
            figures = []
            for picture in ET.fromstring(archive.read(name)).findall(".//p:pic", NS):
                blip = picture.find(".//a:blip", NS)
                target = rels.get(blip.attrib.get(f'{{{NS["r"]}}}embed')) if blip is not None else None
                if not target:
                    continue
                media = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.dirname(name) + "/" + target)
                if not media.startswith("ppt/media/") or media not in archive.namelist() or not media.lower().endswith((".png", ".jpg", ".jpeg")):
                    continue
                # Screen out tiny logos and never expose an archive path to the browser/model.
                try:
                    from PIL import Image
                    with Image.open(io.BytesIO(archive.read(media))) as image:
                        if image.width < 100 or image.height < 60 or image.width * image.height > 16000000:
                            continue
                except Exception:
                    continue
                figures.append(dict(id=f"p{number}_figure{len(figures) + 1}", kind="pptx_image", member=media, interpretation="unverified"))
                if len(figures) == 4:
                    break
            if figures:
                output[number] = figures
    return output


def attach_figures(extracted: dict, filename: str, raw: bytes) -> dict:
    try:
        figures = pdf_figures(raw) if filename.lower().endswith(".pdf") else pptx_figures(raw) if filename.lower().endswith(".pptx") else {}
        extracted["visual_extraction_status"] = "complete"
    except Exception:
        figures = {}
        extracted["visual_extraction_status"] = "partial"
        extracted["warnings"].append("原图候选提取未完成，文字仍可学习；请对照原文件检查图形。")
    for page in extracted["pages"]:
        page["figures"] = figures.get(page["number"], [])
    # Keep artwork-only pages addressable without fabricating an OCR transcript.
    existing = {page['number'] for page in extracted['pages']}
    for number, items in figures.items():
        if number not in existing:
            extracted['pages'].append(dict(id=f"{extracted['_material_id']}:p{number}", number=number,
                kind='page' if filename.lower().endswith('.pdf') else 'slide', title=f'原图页 {number}',
                text='', figures=items, quality=dict(visual_only=True)))
    extracted['pages'].sort(key=lambda page: page['number'])
    extracted.update(visual_extraction_version=VISUAL_EXTRACTION_VERSION, figure_count=sum(len(items) for items in figures.values()))
    return extracted


def render_source_figure(raw: bytes, page_number: int, figure: dict) -> bytes:
    from PIL import Image

    if figure["kind"] == "pdf_crop":
        with Image.open(io.BytesIO(render_pdf_page(raw, page_number))) as image:
            l, t, r, b = figure["box"]
            image = image.crop((int(l * image.width), int(t * image.height), math.ceil(r * image.width), math.ceil(b * image.height)))
            output = io.BytesIO()
            image.save(output, format="PNG")
            return output.getvalue()
    if figure["kind"] == "pptx_image":
        with office_zip(raw) as archive:
            with Image.open(io.BytesIO(archive.read(figure["member"]))) as image:
                if image.width * image.height > 16000000:
                    raise HTTPException(413, "原图像素过大。")
                image.thumbnail((1800, 1800))
                output = io.BytesIO()
                rgba = image.convert("RGBA")
                canvas = Image.new("RGB", rgba.size, "white")
                canvas.paste(rgba, mask=rgba.getchannel("A"))
                canvas.save(output, format="PNG")
                return output.getvalue()
    raise HTTPException(404, "没有这张原图。")
