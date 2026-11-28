"""MinerU 4 local basic tier. Paddle OCR/formula models, no VLM server or cloud API."""

from __future__ import annotations

import json
import sys
from importlib.metadata import version
from pathlib import Path


def text_content(value):
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        separator = '\n' if any(isinstance(v, dict) and v.get('type') in {'text', 'list'} and isinstance(v.get('content'), list) for v in value) else ''
        return separator.join(text_content(v) for v in value)
    if isinstance(value, dict):
        text = text_content(value.get('content', ''))
        if value.get('type') == 'equation_inline':
            return '\\(' + text + '\\)'
        for style in value.get('styles', []):
            if style in {'superscript', 'subscript'}:
                text = ('^' if style == 'superscript' else '_') + '{' + text + '}'
        return text
    return ''


def inline_formulas(value):
    if isinstance(value, dict):
        if value.get('type') == 'equation_inline':
            yield value['content']
        else:
            yield from inline_formulas(value.get('content', []))
    elif isinstance(value, list):
        for item in value:
            yield from inline_formulas(item)


def convert(source: Path, page_range=None) -> dict:
    from mineru import parse
    from mineru.config import VlmConfig
    # The current course PDF has broken embedded font maps. Reading its text layer
    # reintroduced replacement characters even when formula recognition succeeded.
    # OCR the original pixels for PDFs rather than silently trusting that layer.
    result = parse(source, tier='basic', image_analysis=False, ocr_mode='ocr' if source.suffix.lower() == '.pdf' else 'auto',
                   page_range=f'{page_range[0]}-{page_range[1]}' if page_range else '',
                   vlm_config=VlmConfig(server_url=''))
    pages = []
    labels = {'doc_title': 'title', 'paragraph_title': 'section_header', 'equation': 'formula',
              'image': 'picture', 'chart': 'picture', 'list': 'list_item', 'table': 'table',
              'page_footnote': 'footnote', 'page_header': 'page_header', 'page_footer': 'page_footer'}
    for page in result.pages:
        blocks = []
        for raw in page.blocks:
            item = raw.model_dump(mode='json')
            kind = labels.get(item['type'], 'text')
            content = text_content(item.get('content', ''))
            block = dict(kind=kind, text=content if kind != 'picture' else '')
            box = item.get('bbox')
            if box and box != [0, 0, 1, 1] and box[0] < box[2] and box[1] < box[3]:
                block['box'] = box
            blocks.append(block)
            if kind == 'picture' and content.strip():
                blocks.append(dict(kind='caption', text=content))
            for latex in inline_formulas(item.get('content', [])):
                blocks.append(dict(block, kind='formula', text=latex, inline=True))
        pages.append(dict(number=page.page_idx + 1, blocks=blocks))
    return dict(engine='mineru', version=version('mineru'), pages=pages)


if __name__ == '__main__':
    source, output = map(Path, sys.argv[1:3])
    page_range = tuple(map(int, sys.argv[3:5])) if len(sys.argv) >= 5 else None
    output.write_text(json.dumps(convert(source, page_range), ensure_ascii=False))
    output.chmod(0o600)
