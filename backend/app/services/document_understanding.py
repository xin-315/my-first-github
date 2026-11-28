"""Local document-parser boundary. No provider credentials or network input URLs."""

from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STATE = ROOT / '.local' / 'documents'
WORKER = ROOT / 'scripts' / 'document_worker.py'
PARSE_LOCK = threading.RLock()
VERSION = 1
RUNNING = {'queued', 'parsing'}
LABELS = {'title', 'section_header', 'text', 'list_item', 'formula', 'table', 'picture',
          'caption', 'footnote', 'page_header', 'page_footer', 'code'}


def runtime_config() -> dict:
    try:
        value = json.loads((STATE / 'runtime.json').read_text())
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def engine_config(engine: str) -> dict:
    config = runtime_config()
    return config if engine == 'docling' else config.get('mineru', {})


def parser_status(engine: str | None = None) -> dict:
    engine = engine or runtime_config().get('default_engine', 'docling')
    config = engine_config(engine)
    python = Path(config.get('python', ROOT / f'.local/{"document" if engine == "docling" else "mineru"}-runtime/bin/python'))
    ready = bool(config.get('ready') and python.is_file())
    return dict(engine=engine, available=ready, version=config.get('version', ''),
                local=True, formula_recognition=ready, ocr=ready,
                message='本机结构化文档理解已就绪。' if ready else '本机文档理解模型尚未安装；文字与原图仍可导入。')


class DocumentParseError(Exception):
    pass


def worker_environment() -> dict:
    # A local parser needs no model API keys, database path, shell startup or proxy.
    env = {key: os.environ[key] for key in ('PATH', 'HOME', 'TMPDIR', 'LANG', 'LC_ALL', 'SYSTEMROOT') if key in os.environ}
    env.update(HF_HOME=str(STATE / 'models'), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
               HF_HUB_DISABLE_TELEMETRY='1', DO_NOT_TRACK='1', TOKENIZERS_PARALLELISM='false',
               HF_HUB_DISABLE_IMPLICIT_TOKEN='1',
               OMP_NUM_THREADS='4', VECLIB_MAXIMUM_THREADS='4')
    env.update(MINERU_HOME=str(STATE / 'mineru'), MINERU_MODEL_SOURCE='local')
    return env


def run_parser(filename: str, raw: bytes, engine: str = 'docling') -> dict:
    config = engine_config(engine)
    if not parser_status(engine)['available']:
        raise DocumentParseError('文档理解模型尚未就绪，请先完成本机安装。')
    # One local inference at a time; page-level parallelism is handled by Docling.
    with PARSE_LOCK:
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='parse-', dir=STATE) as directory:
            folder = Path(directory)
            source = folder / ('source' + Path(filename).suffix.lower())
            output = folder / 'result.json'
            source.write_bytes(raw)
            source.chmod(0o600)
            try:
                worker = WORKER if engine == 'docling' else ROOT / 'scripts/mineru_worker.py'
                completed = subprocess.run([config['python'], str(worker), str(source), str(output)],
                    cwd=ROOT, env=worker_environment(), stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900, check=False)
            except subprocess.TimeoutExpired as error:
                raise DocumentParseError('本机结构化识别超过 15 分钟，原资料已保留；请按章节拆分后重试。') from error
            if completed.returncode or not output.is_file():
                raise DocumentParseError('本机结构化识别未完成，原资料已保留。请重试或按章节拆分；不会自动调用云端 OCR。')
            if output.stat().st_size > 8 * 1024 * 1024:
                raise DocumentParseError('结构化内容过大，请按章节拆分。')
            try:
                return json.loads(output.read_text())
            except (ValueError, OSError) as error:
                raise DocumentParseError('文档解析器返回了无法读取的数据，原资料已保留。') from error


def normalize_blocks(result: dict, material: dict) -> list[dict]:
    """Validate parser output before persistence, prompts and source-region rendering."""
    raw_pages = result.get('pages')
    if not isinstance(raw_pages, list) or not raw_pages or len(raw_pages) > 150:
        raise DocumentParseError('解析器未返回有效页面。')
    pages, total, seen = [], 0, set()
    for item in raw_pages:
        number = item.get('number')
        if type(number) is not int or number < 1 or number > material['page_count'] or number in seen:
            raise DocumentParseError('解析结果页码与原文件不一致。')
        seen.add(number)
        blocks = []
        raw_blocks = item.get('blocks', [])
        if not isinstance(raw_blocks, list) or len(raw_blocks) > 1200:
            raise DocumentParseError('页面内容块数量异常。')
        for raw in raw_blocks:
            kind = raw.get('kind', 'text')
            kind = kind if kind in LABELS else 'text'
            text = raw.get('text', '')
            if not isinstance(text, str) or len(text) > 18000:
                raise DocumentParseError('内容块文字过长或格式异常。')
            text = text.strip()
            if not text and kind not in {'picture', 'formula'}:
                continue
            total += len(text)
            if total > 180000:
                raise DocumentParseError('资料文字超过上限，请按章节拆分。')
            block = dict(id=f"{material['id']}:p{number}:b{len(blocks) + 1}", kind=kind, text=text,
                         evidence='parser_transcription', needs_review=bool(raw.get('needs_review') or '\ufffd' in text or kind == 'formula' and not text))
            if kind == 'formula' and (raw.get('inline') or any(
                    other.get('kind') == 'text' and raw.get('box') == other.get('box') and
                    '\\(' + text + '\\)' in other.get('text', '') for other in raw_blocks)):
                block['inline'] = True
            box = raw.get('box')
            if box is not None:
                if (not isinstance(box, list) or len(box) != 4 or
                    any(type(v) not in (float, int) or not math.isfinite(v) or not 0 <= v <= 1 for v in box) or
                    box[0] >= box[2] or box[1] >= box[3]):
                    raise DocumentParseError('解析结果区域坐标无效。')
                block['box'] = box
            blocks.append(block)
        old = next((p for p in material['pages'] if p['number'] == number), {})
        text = '\n\n'.join((f"\\[{b['text']}\\]" if b['kind'] == 'formula' and b['text'] else b['text'])
                            for b in blocks if b['kind'] not in {'picture', 'page_header', 'page_footer'} and not b.get('inline'))
        if len(text) > 24000:
            raise DocumentParseError('单页解析内容过长，请拆分文件。')
        if not blocks:
            # Never silently replace a readable page with an empty parser result.
            if old.get('text', '').strip():
                raise DocumentParseError(f'第 {number} 页结构化解析为空，已保留原有资料。')
            continue
        headings = [b['text'] for b in blocks if b['kind'] in {'title', 'section_header'} and b['text']]
        quality = dict(old.get('quality', {}), unresolved_symbols=text.count('\ufffd'),
                       visual_only=not bool(text.strip()), structured=True,
                       method=f"{result.get('engine', 'local')}_structured", ocr_used=material['filename'].lower().endswith('.pdf'),
                       formula_layout=bool(any(b['kind'] == 'formula' for b in blocks) or old.get('quality', {}).get('formula_layout')))
        figures = old.get('figures', [])
        if material['filename'].lower().endswith('.pdf'):
            detected = [dict(id=f'p{number}_structured{index}', kind='pdf_crop',
                             box=[max(0, block['box'][0] - .065), max(0, block['box'][1] - .06),
                                  min(1, block['box'][2] + .065), min(1, block['box'][3] + .11)],
                             source_block_id=block['id'], interpretation='unverified')
                        for index, block in enumerate(blocks, 1) if block['kind'] == 'picture' and block.get('box')]
            if detected:
                figures = detected[:4]
        pages.append(dict(old, id=f"{material['id']}:p{number}", number=number, figures=figures,
                          kind=old.get('kind', 'slide' if material['filename'].lower().endswith('.pptx') else 'page'),
                          title=(headings[0] if headings else text.split('\n')[0] or f'原图页 {number}')[:120],
                          text=text, blocks=blocks, quality=quality))
    missing = {p['number'] for p in material['pages'] if p.get('text', '').strip()} - seen
    if missing:
        raise DocumentParseError('结构化解析遗漏了正文页面，已保留原有资料。')
    if not pages:
        raise DocumentParseError('没有识别到可用内容。')
    return sorted(pages, key=lambda page: page['number'])


def parse_material(repository, owner: str, course_id: str, material_id: str, job_id: str):
    """Commit only this claimed job, preserving paid guides and unrelated fields."""
    with PARSE_LOCK:
        _parse_material(repository, owner, course_id, material_id, job_id)


def _parse_material(repository, owner: str, course_id: str, material_id: str, job_id: str):
    from backend.app.services.material_parser import extract_exercises
    started = time.monotonic()
    try:
        if not repository.update_understanding(owner, course_id, material_id, job_id, dict(status='parsing')):
            return
        material = repository.material(owner, course_id, material_id)
        raw = repository.material_source(owner, course_id, material_id)
        engine = material['understanding'].get('engine', 'docling')
        result = run_parser(material['filename'], raw, engine)
        pages = normalize_blocks(result, material)
        blocks = [b for p in pages for b in p['blocks']]
        update = dict(status='ready', engine=engine, version=result.get('version', ''),
                      elapsed_seconds=round(time.monotonic() - started, 1), block_count=len(blocks),
                      formula_count=sum(b['kind'] == 'formula' for b in blocks),
                      review_blocks=sum(b['needs_review'] for b in blocks),
                      message='结构化识别完成；识别结果有原页依据，不代表人工核验。')
        repository.update_understanding(owner, course_id, material_id, job_id, update,
            dict(pages=pages, readable_pages=len(pages), exercises=extract_exercises(pages),
                 figure_count=sum(len(p.get('figures', [])) for p in pages),
                 lessons_stale=bool(material.get('lessons')),
                 initial_extraction_warnings=material.get('initial_extraction_warnings', material.get('warnings', [])),
                 warnings=([f"有 {update['review_blocks']} 个内容块存在识别疑点，可定位到原文区域核对。"] if update['review_blocks'] else []),
                 quality=dict(method=f'{engine}_structured', ocr_used=material['filename'].lower().endswith('.pdf'),
                              unresolved_symbols=sum(p['text'].count('\ufffd') for p in pages),
                              review_pages=[p['number'] for p in pages if any(b.get('needs_review') for b in p['blocks'])]),
                 understanding_version=VERSION, analysis_note='文档结构、公式及来源区域已整理，可以生成知识讲解。'))
    except Exception as error:
        message = str(error) if isinstance(error, DocumentParseError) else '本机文档理解中断，原资料已保留，请重试。'
        repository.update_understanding(owner, course_id, material_id, job_id,
            dict(status='failed', message=message, elapsed_seconds=round(time.monotonic() - started, 1)))


def semantic_fragments(source: dict, limit=6000) -> list[dict]:
    """Split at source block boundaries, retaining headings and exact evidence IDs."""
    blocks = source.get('blocks', [])
    if not blocks:
        return [dict(source, text=source['text'][start:start + limit]) for start in range(0, len(source['text']), limit)]
    fragments, batch, size, heading = [], [], 0, ''
    def flush():
        if batch:
            fragments.append(dict(source, blocks=list(batch), heading=heading,
                                  text='\n\n'.join(f"\\[{b['text']}\\]" if b['kind'] == 'formula' else b['text'] for b in batch if not b.get('inline'))))
    for block in blocks:
        if block['kind'] in {'picture', 'page_header', 'page_footer'} or not block['text']:
            continue
        if batch and (size + len(block['text']) > limit or block['kind'] in {'title', 'section_header'} and size > 1000):
            flush()
            batch, size = [], 0
        if block['kind'] in {'title', 'section_header'}:
            heading = block['text']
        # A huge paragraph may split, but never split mathematical expressions.
        pieces = [block] if block['kind'] == 'formula' else [dict(block, text=block['text'][i:i + limit]) for i in range(0, len(block['text']), limit)]
        for piece in pieces:
            if batch and size + len(piece['text']) > limit:
                flush()
                batch, size = [], 0
            batch.append(piece)
            size += len(piece['text'])
    flush()
    return fragments


def formula_block_ids(latex: str, sources: list[dict], source_ids: list[str]) -> list[str]:
    import re
    def canonical(text):
        return re.sub(r'\s+', '', text).replace('\\displaystyle', '').strip('$').removeprefix('\\[').removesuffix('\\]')
    target = canonical(latex)
    return [block['id'] for source in sources if source['id'] in source_ids
            for block in source.get('blocks', []) if block['kind'] == 'formula' and not block.get('needs_review')
            and target and canonical(block['text']) == target]


def grounded_example(example: dict, sources: list[dict], image_ids: set) -> bool:
    """A readable, explicit source exercise may support a solution without a page image.

    This checks the presence of the original problem, not the correctness of a solution.
    Never let a model-created example or an unseen visual become a source problem.
    """
    import re
    from backend.app.services.material_parser import EXERCISE_START
    selected = set(example.get('source_block_ids', []))
    if not selected:
        return False
    blocks = {b['id']: (source, b) for source in sources if source['id'] in example['source_ids'] for b in source.get('blocks', [])}
    if not selected.issubset(blocks):
        return False
    if any(blocks[key][1].get('needs_review') for key in selected):
        return False
    if not any(EXERCISE_START.match(blocks[key][1]['text']) for key in selected):
        return False
    original = '\n'.join(blocks[key][1]['text'] for key in selected if blocks[key][1]['kind'] != 'picture')
    # An "Example" heading alone supplies no question or conditions. Nor may a
    # generated paraphrase hide a diagram dependence stated in the cited source.
    if len(re.sub(r'\s+', '', EXERCISE_START.sub('', original))) < 16:
        return False
    problem = original + ' ' + example.get('problem_zh', '') + ' ' + example.get('problem_en', '')
    depends_on_image = bool(re.search(r'如图|下图|阴影|图中|\b(?:diagram|shaded|figure|graph)\b', problem, re.I))
    if depends_on_image and not set(example['source_ids']).issubset(image_ids):
        return False
    return all(blocks[key][1]['kind'] != 'picture' or blocks[key][0]['id'] in image_ids for key in selected)
