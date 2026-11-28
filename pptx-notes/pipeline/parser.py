import json
import os
import re
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from lxml.etree import XMLSyntaxError
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.exc import PackageNotFoundError
from pydantic import BaseModel

from pipeline.config import Settings
from pipeline.fingerprint import compact, normalize, sha256

IGNORED_PLACEHOLDERS = {PP_PLACEHOLDER.HEADER, PP_PLACEHOLDER.FOOTER,
                        PP_PLACEHOLDER.SLIDE_NUMBER, PP_PLACEHOLDER.DATE}
SECTION_TITLES = re.compile(r"^(?:目录|课程目录|agenda|table of contents|contents|致谢|谢谢|感谢聆听|thank you)[:：!！。]?$", re.I)


class ParseError(ValueError):
    pass


class SlideData(BaseModel):
    idx: int
    title: str
    body_text: str
    notes: str
    image_keys: list[str]

    def fields(self) -> tuple[str, str, str]:
        return self.title, self.body_text, self.notes

    def source(self) -> str:
        return "\n\n".join(field for field in self.fields() if field)


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(data)
            handle.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def clean(text: str, patterns: tuple[re.Pattern[str], ...]) -> str:
    lines = [line.strip() for line in normalize(text).splitlines()]
    return "\n".join(line for line in lines if not any(pattern.fullmatch(line) for pattern in patterns)).strip()


def parse_pptx(path: Path, folder: Path, settings: Settings) -> list[SlideData]:
    patterns = tuple(re.compile(pattern, re.I) for pattern in settings.noise_patterns)
    try:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            if len(entries) > 12000 or sum(entry.file_size for entry in entries) > settings.max_unpacked_mb * 1024**2:
                raise ParseError("archive_too_large")
            if "ppt/presentation.xml" not in archive.namelist():
                raise ParseError("invalid_pptx")
        ppt = Presentation(path)
        if len(ppt.slides) > settings.max_slides:
            raise ParseError("too_many_slides")
        if not len(ppt.slides):
            raise ParseError("no_slides")
        result: list[SlideData] = []
        for idx, slide in enumerate(ppt.slides, 1):
            slide_title = slide.shapes.title
            original_title = normalize(slide_title.text).strip() if slide_title else ""
            body, images = [], {}
            groups = list(reversed(list(slide.shapes)))
            while groups:
                shape = groups.pop()
                if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                    groups.extend(reversed(list(shape.shapes)))
                if shape.is_placeholder and shape.placeholder_format.type in IGNORED_PLACEHOLDERS:
                    continue
                if shape.has_text_frame and (slide_title is None or shape.shape_id != slide_title.shape_id):
                    body.append("\n\n".join(p.text for p in shape.text_frame.paragraphs))
                if shape.has_table:
                    body.append("\n".join(" | ".join(cell.text for cell in row.cells if not cell.is_spanned)
                                          for row in shape.table.rows))
                if shape.shape_type == MSO_SHAPE_TYPE.PICTURE or hasattr(shape, "image"):
                    image = shape.image
                    suffix = image.ext.lower()
                    if not re.fullmatch(r"[a-z0-9]{1,8}", suffix):
                        suffix = "bin"
                    key = f"img/{sha256(image.blob)}.{suffix}"
                    if not (folder / key).exists():
                        write_atomic(folder / key, image.blob)
                    images[key] = None
            notes_frame = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
            is_section = any(p.fullmatch(original_title) for p in patterns) and SECTION_TITLES.fullmatch(original_title)
            data = SlideData(idx=idx, title=clean(original_title, patterns),
                             body_text="" if is_section else clean("\n\n".join(body), patterns),
                             notes="" if is_section else clean(notes_frame.text if notes_frame else "", patterns),
                             image_keys=list(images))
            result.append(data)
    except ParseError:
        raise
    except (BadZipFile, PackageNotFoundError, XMLSyntaxError, ValueError, KeyError, AttributeError, OSError, RuntimeError) as error:
        raise ParseError("invalid_pptx") from error

    # Deduplicate exact paragraph repeats within an individual slide, not across
    # slides: a repeated definition can still be legitimate evidence on each page.
    for slide in result:
        seen = Counter()
        paragraphs = []
        for paragraph in re.split(r"\n\s*\n", slide.body_text):
            key = compact(paragraph)
            if key and not seen[key]:
                paragraphs.append(paragraph)
            seen[key] += 1
        slide.body_text = "\n\n".join(paragraphs)
        write_atomic(folder / "parsed" / f"{slide.idx}.json", slide.model_dump_json().encode())
    return result
