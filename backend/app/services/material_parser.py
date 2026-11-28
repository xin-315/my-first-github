"""Text and source artwork extraction with stable references; no invented OCR transcript."""

import io
import posixpath
import re
import zipfile
from pathlib import PurePath
from xml.etree import ElementTree as ET

from fastapi import HTTPException
from backend.app.services.pdf_extraction import PDF_EXTRACTION_VERSION, extract_pdf

MAX_UPLOAD = 12 * 1024 * 1024
MAX_TEXT = 180000
MAX_PAGES = 150
NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def office_zip(raw: bytes) -> zipfile.ZipFile:
    archive = zipfile.ZipFile(io.BytesIO(raw))
    entries = archive.infolist()
    if len(entries) > 3000 or sum(item.file_size for item in entries) > 60 * 1024 * 1024:
        archive.close()
        raise HTTPException(413, "文档解压后过大，请按章节拆分后上传。")
    return archive


def pptx_text(raw: bytes) -> list[str]:
    with office_zip(raw) as archive:
        rels = ET.fromstring(archive.read("ppt/_rels/presentation.xml.rels"))
        targets = {node.attrib["Id"]: node.attrib["Target"] for node in rels
                   if node.attrib.get("TargetMode") != "External"}
        presentation = ET.fromstring(archive.read("ppt/presentation.xml"))
        pages = []
        for slide in presentation.findall("p:sldIdLst/p:sldId", NS):
            target = targets.get(slide.attrib.get(f'{{{NS["r"]}}}id'))
            if not target:
                continue
            name = target.lstrip("/") if target.startswith("/") else posixpath.normpath("ppt/" + target)
            root = ET.fromstring(archive.read(name))
            paragraphs = ["".join(node.text or "" for node in p.findall(".//a:t", NS)).strip()
                          for p in root.findall(".//a:p", NS)]
            pages.append("\n".join(line for line in paragraphs if line))
            if len(pages) > MAX_PAGES:
                raise HTTPException(413, "课件超过 150 页，请按章节拆分上传。")
        return pages


def docx_text(raw: bytes) -> list[str]:
    with office_zip(raw) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        paragraphs = ["".join(n.text or "" for n in p.findall(".//w:t", NS))
                      for p in root.findall(".//w:p", NS)]
    # DOCX has no stable physical page numbers; references explicitly use section numbers.
    chunks, current = [], ""
    for paragraph in paragraphs:
        if current and len(current) + len(paragraph) > 4000:
            chunks.append(current.strip())
            current = ""
        current += paragraph + "\n"
    if current.strip():
        chunks.append(current.strip())
    return chunks


def normalize_extracted_unicode(text: str) -> tuple[str, bool]:
    """Join UTF-16 pairs and mark truncated font mappings without guessing symbols."""
    if not re.search(r"[\ud800-\udfff]", text):
        return text, False
    encoded = text.encode("utf-16-le", errors="surrogatepass")
    try:
        return encoded.decode("utf-16-le"), False
    except UnicodeDecodeError:
        return encoded.decode("utf-16-le", errors="replace"), True


def extract_material(filename: str, raw: bytes, material_id: str) -> dict:
    extension = PurePath(filename).suffix.lower()
    if extension not in {".pptx", ".pdf", ".docx", ".txt", ".md"}:
        raise HTTPException(415, "支持 PPTX、PDF、DOCX、TXT 和 Markdown。旧版 .ppt 请先另存为 .pptx。")
    if not raw:
        raise HTTPException(422, "文件是空的，请重新选择。")
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(413, "单个文件最大 12 MB，请压缩或按章节拆分。")
    page_kind = "slide" if extension == ".pptx" else "page" if extension == ".pdf" else "section"
    quality = []
    try:
        if extension == ".pptx":
            texts = pptx_text(raw)
        elif extension == ".docx":
            texts = docx_text(raw)
        elif extension == ".pdf":
            texts, quality = extract_pdf(raw, MAX_PAGES)
        else:
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("gb18030")
            if "\x00" in text:
                raise ValueError("binary text")
            texts = [text[i:i + 4000] for i in range(0, len(text), 4000)]
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(422, "无法解析这个文件，请确认格式正确、文件未损坏。") from error
    # Normalize font-map surrogates before SQLite, JSON responses or model requests.
    normalized = [normalize_extracted_unicode(text) for text in texts]
    texts = [text for text, _ in normalized]
    warnings = []
    for text, item in zip(texts, quality):
        # Valid split surrogate pairs are losslessly joined during normalization.
        item["unresolved_symbols"] = text.count("\ufffd")
    if any(repaired for _, repaired in normalized):
        warnings.append("部分符号仍无法可靠识别，已用 � 标记；相关页暂不用于 AI 解读和例题提取，请核对原页或上传更清晰的文字版。")
    if len(texts) > MAX_PAGES or sum(map(len, texts)) > MAX_TEXT:
        raise HTTPException(413, "资料文字过多，请按章节拆分后上传。")
    if any(len(text) > 18000 for text in texts):
        raise HTTPException(413, "单页文字过多，请把这一页拆分为多个页面或文字段落后上传。")
    pages = []
    for index, text in enumerate(texts, 1):
        if not text.strip():
            continue
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if page_kind == "page" and len(lines) > 1 and lines[0] == str(index):
            lines = lines[1:]
        page = dict(id=f"{material_id}:p{index}", number=index, kind=page_kind,
                    title=lines[0][:120], text=text.strip())
        if quality:
            page["quality"] = quality[index - 1]
        pages.append(page)
    if len(pages) < len(texts):
        warnings.append("部分页没有可读取的文字，图片、图表和公式图片尚未进行 OCR。")
    result = dict(pages=pages, page_count=len(texts), readable_pages=len(pages), warnings=warnings)
    if quality:
        result.update(extraction_version=PDF_EXTRACTION_VERSION, quality=dict(
            recovered_symbols=sum(item["recovered_symbols"] for item in quality),
            unresolved_symbols=sum(item["unresolved_symbols"] for item in quality),
            review_pages=[page["number"] for page in pages if page["quality"]["unresolved_symbols"]],
            method="embedded_font_recovery" if any(item["recovered_symbols"] for item in quality) else "text_layer",
            ocr_used=False,
        ))
    from backend.app.services.material_visuals import attach_figures
    result['_material_id'] = material_id
    attach_figures(result, filename, raw)
    result.pop('_material_id', None)
    if not result['pages']:
        raise HTTPException(422, "没有提取到文字或可读取原图。请先 OCR，或另附文字版资料。")
    if any(page.get('quality', {}).get('visual_only') for page in result['pages']):
        warnings.append('图片页已保留原图，尚无 OCR 文字；开启原页辅助识别并使用支持图片的模型后，可解读图中知识。')
    return result


EXERCISE_START = re.compile(
    r"^\s*(?:(?:例题|例\s*\d|练习|习题|思考题|问题\s*\d|随堂测试)|"
    r"(?:(?:worked\s+)?example|exercise|practice|problem|question|quiz)\b)", re.I)
ANSWER_START = re.compile(r"^\s*(?:参考答案|答案|解答|解[:：]|answer\b|solution\b)\s*[:：]?\s*", re.I)


def extract_exercises(pages: list[dict]) -> list[dict]:
    """Conservatively retain explicit source-labelled exercises, never generate new ones."""
    exercises = []
    for page in pages:
        if page.get("quality", {}).get("unresolved_symbols", 0) and not page.get('blocks'):
            continue
        text = page['text']
        if page.get('blocks'):
            text = '\n'.join(f"\\[{block['text']}\\]" if block['kind'] == 'formula' else block['text']
                             for block in page['blocks'] if not block.get('needs_review') and not block.get('inline')
                             and block['kind'] not in {'picture', 'page_header', 'page_footer'})
        active, answer, in_answer = [], [], False

        def flush():
            if active:
                exercises.append(dict(id=f'{page["id"]}:q{len(exercises) + 1}', source_id=page["id"],
                                      title=active[0][:140], prompt="\n".join(active),
                                      reference_answer="\n".join(answer).strip(), extraction="source_label"))

        for line in text.splitlines():
            if EXERCISE_START.match(line):
                flush()
                active, answer, in_answer = [line.strip()], [], False
            elif active and ANSWER_START.match(line):
                in_answer = True
                answer.append(ANSWER_START.sub("", line).strip())
            elif active:
                (answer if in_answer else active).append(line.strip())
        flush()
    return exercises
