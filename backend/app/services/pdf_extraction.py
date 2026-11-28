"""Recover broken PDF Unicode maps from embedded font evidence, without OCR."""

import io
import re
import struct
import threading
from collections import defaultdict

from fastapi import HTTPException

PDF_EXTRACTION_VERSION = 2
SURROGATES = re.compile(r"[\ud800-\udfff]")
MATH_SYMBOLS = re.compile(r"[\U0001d400-\U0001d7ff∫∑√]")
PDFIUM_LOCK = threading.Lock()


def _glyph_characters(raw: bytes, base_name: str) -> dict:
    from fontTools.ttLib import TTFont

    count = struct.unpack(">I", raw[8:12])[0] if raw[:4] == b"ttcf" else 1
    if not 1 <= count <= 16 or len(raw) > 32 * 1024 * 1024:
        return {}
    for index in range(count):
        font = TTFont(io.BytesIO(raw), fontNumber=index, lazy=True)
        try:
            names = {record.toUnicode() for record in font["name"].names if record.nameID == 6} if "name" in font else set()
            if count > 1 and base_name not in names:
                continue
            if "cmap" not in font:
                continue
            candidates = defaultdict(set)
            for codepoint, glyph in (font.getBestCmap() or {}).items():
                if 0 < codepoint <= 0x10FFFF and not 0xD800 <= codepoint <= 0xDFFF:
                    candidates[glyph].add(chr(codepoint))
            # OpenType ssty alternates are the same character drawn for scripts.
            # Use only this explicit relation, never outline guesses or glyph-ID offsets.
            if "GSUB" in font:
                gsub = font["GSUB"].table
                indices = {index for record in gsub.FeatureList.FeatureRecord if record.FeatureTag == "ssty"
                           for index in record.Feature.LookupListIndex} if gsub.FeatureList else set()
                for lookup_index in indices:
                    for subtable in gsub.LookupList.Lookup[lookup_index].SubTable:
                        table = getattr(subtable, "ExtSubTable", subtable)
                        for source, alternates in getattr(table, "alternates", {}).items():
                            for alternate in alternates:
                                candidates[alternate].update(candidates[source])
                        for source, target in getattr(table, "mapping", {}).items():
                            if isinstance(target, str):
                                candidates[target].update(candidates[source])
            return {font.getGlyphID(glyph): next(iter(chars)) for glyph, chars in candidates.items() if len(chars) == 1}
        finally:
            font.close()
    return {}


def _resource_fonts(resources, seen):
    if not resources:
        return
    resources = resources.get_object()
    if id(resources) in seen:
        return
    seen.add(id(resources))
    if "/Font" in resources:
        for font in resources["/Font"].values():
            yield font.get_object()
    if "/XObject" in resources:
        for xobject in resources["/XObject"].values():
            yield from _resource_fonts(xobject.get_object().get("/Resources"), seen)


def repair_font_maps(reader) -> int:
    from pypdf.generic import DecodedStreamObject, NameObject
    from fontTools.ttLib import TTLibError

    fonts, resources, cache = set(), set(), {}
    repaired = 0
    for page in reader.pages:
        for font in _resource_fonts(page.get("/Resources"), resources):
            if id(font) in fonts:
                continue
            fonts.add(id(font))
            try:
                if font.get("/Encoding") not in ("/Identity-H", "/Identity-V") or "/ToUnicode" not in font:
                    continue
                descendant = font["/DescendantFonts"][0].get_object()
                if descendant.get("/Subtype") != "/CIDFontType2":
                    continue
                descriptor = descendant["/FontDescriptor"]
                raw = descriptor["/FontFile2"].get_data()
                name = str(descriptor.get("/FontName", descendant.get("/BaseFont", ""))).lstrip("/").split("+")[-1]
                cache_key = (id(descriptor["/FontFile2"]), name)
                if cache_key not in cache:
                    cache[cache_key] = _glyph_characters(raw, name)
                glyphs = cache[cache_key]
                gid_map = descendant.get("/CIDToGIDMap", "/Identity")
                gid_bytes = None if gid_map == "/Identity" else gid_map.get_object().get_data()
                replacements = 0

                def replace_pair(match):
                    nonlocal replacements
                    try:
                        value = bytes.fromhex(match[2].decode()).decode("utf-16-be", errors="surrogatepass")
                        if not SURROGATES.search(value):
                            return match[0]
                        cid = int(match[1], 16)
                        if gid_bytes is not None and cid * 2 + 2 > len(gid_bytes):
                            return match[0]
                        gid = int.from_bytes(gid_bytes[cid * 2:cid * 2 + 2], "big") if gid_bytes is not None else cid
                        char = glyphs.get(gid)
                        if not char:
                            return match[0]
                        replacements += 1
                        return b"<" + match[1] + b"> <" + char.encode("utf-16-be").hex().encode() + b">"
                    except (ValueError, UnicodeError):
                        return match[0]

                def replace_block(match):
                    return re.sub(rb"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>", replace_pair, match[0])

                cmap = font["/ToUnicode"].get_data()
                fixed = re.sub(rb"\d+\s+beginbfchar\b.*?\bendbfchar", replace_block, cmap, flags=re.S)
                if replacements:
                    stream = DecodedStreamObject()
                    stream.set_data(fixed)
                    font[NameObject("/ToUnicode")] = stream
                    repaired += replacements
            except (KeyError, ValueError, TypeError, IndexError, AttributeError, OSError, struct.error, TTLibError):
                # Missing or unsupported font evidence remains explicitly unresolved.
                continue
    return repaired


def extract_pdf(raw: bytes, max_pages: int) -> tuple[list[str], list[dict]]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(raw))
    if reader.is_encrypted:
        raise HTTPException(422, "PDF 已加密，请先导出未加密的副本。")
    if len(reader.pages) > max_pages:
        raise HTTPException(413, "文档超过 150 页，请按章节拆分。")
    texts = [page.extract_text() or "" for page in reader.pages]
    bad_counts = [len(SURROGATES.findall(text)) for text in texts]
    if any(bad_counts) and repair_font_maps(reader):
        texts = [(page.extract_text() or "") if bad else old
                 for page, old, bad in zip(reader.pages, texts, bad_counts)]
    quality = []
    for text, before in zip(texts, bad_counts):
        unresolved = len(SURROGATES.findall(text)) + text.count("\ufffd")
        quality.append(dict(method="embedded_font_recovery" if before > unresolved else "text_layer",
                            recovered_symbols=max(0, before - unresolved), unresolved_symbols=unresolved,
                            formula_layout=bool(MATH_SYMBOLS.search(text))))
    return texts, quality


def render_pdf_page(raw: bytes, number: int) -> bytes:
    import pypdfium2 as pdfium

    # PDFium calls must not run concurrently across worker threads.
    with PDFIUM_LOCK:
        document = pdfium.PdfDocument(raw)
        try:
            if not 1 <= number <= len(document):
                raise HTTPException(404, "没有这一页。")
            page = document[number - 1]
            try:
                width, height = page.get_size()
                bitmap = page.render(scale=min(2, 1800 / max(width, height)))
                try:
                    output = io.BytesIO()
                    bitmap.to_pil().save(output, format="PNG")
                    return output.getvalue()
                finally:
                    bitmap.close()
            finally:
                page.close()
        finally:
            document.close()
