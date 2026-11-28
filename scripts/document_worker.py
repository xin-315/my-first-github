"""Docling subprocess: private local input only; no remote enrichment or plugins."""

from __future__ import annotations

import json
import sys
from importlib.metadata import version
from pathlib import Path


def convert(source: Path, page_range=None) -> dict:
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, RapidOcrOptions
    options = PdfPipelineOptions()
    options.artifacts_path = Path(__file__).resolve().parents[1] / '.local/documents/artifacts'
    options.enable_remote_services = False
    options.allow_external_plugins = False
    options.do_ocr = True
    options.ocr_options = RapidOcrOptions(force_full_page_ocr=True)
    options.do_formula_enrichment = True
    converter = DocumentConverter(allowed_formats=[InputFormat.PDF, InputFormat.PPTX, InputFormat.DOCX],
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
    kwargs = dict(page_range=page_range) if page_range else {}
    result = converter.convert(source, max_num_pages=150, max_file_size=12 * 1024 * 1024, **kwargs)
    if str(result.status.value) != 'success':
        raise ValueError('Document conversion incomplete')
    doc = result.document
    pages = {}
    for item, _ in doc.iterate_items():
        label = str(item.label.value)
        provenance = list(item.prov)
        if not provenance:
            continue
        # Multi-page tables have separate provenance boxes. Do not duplicate a table
        # onto every page or claim a single-page bounding box for its full content.
        for prov in provenance[:1]:
            number = prov.page_no
            text = getattr(item, 'text', '')
            if label == 'table':
                text = item.export_to_markdown(doc=doc)
            block = dict(kind=label, text=text)
            if label == 'formula':
                # Real-course comparison found a dropped minus in a normal density.
                # Keep the alternative engine usable for structure, but never let
                # its mathematical enrichment silently become trusted evidence.
                block['needs_review'] = True
            page = doc.pages.get(number)
            if len(provenance) == 1 and page and page.size and page.size.width and page.size.height:
                rect = prov.bbox.to_top_left_origin(page_height=page.size.height)
                block['box'] = [max(0., min(1., value)) for value in
                    [rect.l / page.size.width, rect.t / page.size.height,
                     rect.r / page.size.width, rect.b / page.size.height]]
                if block['box'][0] >= block['box'][2] or block['box'][1] >= block['box'][3]:
                    block.pop('box')
            pages.setdefault(number, []).append(block)
    # Retain known blank pages for a reliable coverage check.
    for number in doc.pages:
        pages.setdefault(number, [])
    return dict(engine='docling', version=version('docling'),
                pages=[dict(number=number, blocks=blocks) for number, blocks in sorted(pages.items())])


if __name__ == '__main__':
    source, output = map(Path, sys.argv[1:3])
    page_range = tuple(map(int, sys.argv[3:5])) if len(sys.argv) >= 5 else None
    result = convert(source, page_range)
    output.write_text(json.dumps(result, ensure_ascii=False))
    output.chmod(0o600)
