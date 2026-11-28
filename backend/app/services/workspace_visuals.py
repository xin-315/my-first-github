"""Source-checked declarative teaching visuals; never accept model-generated code."""

from __future__ import annotations

import re

DIAGRAM_INSTRUCTIONS = (
    'For each concept, include diagrams only when they improve understanding (0-2 per point, prefer <=4 per section). '
    'Inspect source figures metadata and supplied images; never decide diagrams from the topic title alone. '
    'Choose kind=source_figure for a source artwork candidate using its EXACT figure_id and source_id. '
    'Without a supplied image you may retain that candidate, but mark evidence=needs_review and explain that its '
    'visual meaning is not verified; surrounding text is not proof of what a figure shows. '
    'Use flow for a supported process, concept_map for supported relationships, bar/line/scatter ONLY for explicit '
    'source numeric data. For line/scatter provide x and y for every datum; preserve source units and numeric values. '
    'Never invent a dataset, trend, causal arrow, geometry, or missing graphical detail. A conceptual diagram is '
    'evidence=illustration and must say it reorganizes source knowledge, not that it is a reproduced source figure. '
    'For normal distributions a generic interactive normal diagram may use kind=normal, evidence=illustration, '
    'normal_mode=shape/probability/standardize; its adjustable example values are NOT source parameters. '
    'Every diagram needs equivalent Chinese/English title, reading (what axes/nodes/arrows/area mean and how to read '
    'them), takeaway (one supported conclusion), and source_ids that are a subset of this point source_ids. '
    'Graph nodes have unique ids and bilingual labels; every edge from_id/to_id must name an existing node. '
    'Use short plain Unicode labels (e.g. σ), not LaTeX commands inside axis/node labels. '
    'Use at most 8 nodes/12 edges, 24 numeric data items. Do not output SVG, Mermaid, JavaScript, URLs or HTML. '
    'If no faithful useful visual is supported, return diagrams=[] and explain the knowledge clearly in reading_blocks. '
    'Do not use a diagram to insert worked solutions into knowledge notes. '
)


def gate_diagrams(section: dict, sources: list[dict], image_ids: set):
    by_id = {source['id']: source for source in sources}
    unseen = {source['id'] for source in sources if source.get('quality', {}).get('visual_only') and source['id'] not in image_ids}
    for point in section['points']:
        if not unseen.intersection(point['source_ids']):
            continue
        # Image-only material cannot yield a transcript or definite concepts without image input.
        point.update(title_zh='图片页内容待识别', title_en='Image content awaiting recognition',
                     explanation_zh='这部分资料没有可读取文字，本次模型尚未读取图片。',
                     explanation_en='This material has no readable text and its image was not provided to the model.',
                     takeaway_zh='开启原图辅助识别并使用支持图片的模型后，再生成这部分讲解。',
                     takeaway_en='Enable source image input with a vision model before generating this explanation.',
                     pitfalls_zh='不能从缺失的文字推断图意、公式或答案。',
                     pitfalls_en='Missing text does not establish image meaning, formulas or answers.', reading_blocks=[])
        point['diagrams'] = [diagram for diagram in point.get('diagrams', []) if diagram['kind'] == 'source_figure']
        for coverage in section['coverage']:
            if coverage['source_id'] in point['source_ids']:
                coverage.update(disposition='needs_review', note_zh='含尚未读取的图片页，讲解待核对。', note_en='Contains an unread image; explanation needs review.')
    section['formulas'] = [item for item in section.get('formulas', []) if not unseen.intersection(item['source_ids'])]
    section['worked_examples'] = [item for item in section.get('worked_examples', []) if not unseen.intersection(item['source_ids'])]
    for point in section['points']:
        for diagram in point.get('diagrams', []):
            ids = set(diagram['source_ids'])
            reason = ''
            if not ids or not ids.issubset(point['source_ids']) or not ids.issubset(by_id):
                # Citation violations are rejected by the final validator, never silently reassigned.
                continue
            kind = diagram['kind']
            if kind == 'source_figure':
                found = any(figure['id'] == diagram.get('figure_id') for source_id in ids for figure in by_id[source_id].get('figures', []))
                if not found:
                    reason = '未能在引用页找到指定原图，请对照原文件核对。'
                elif not all((source_id in image_ids if by_id[source_id].get('filename', '').lower().endswith('.pdf') else source_id + '#' + diagram.get('figure_id', '') in image_ids) for source_id in ids):
                    reason = '原图已在本机提取，模型尚未读取原图，图意与细节需要核对。'
            elif diagram['evidence'] == 'source_image' and not ids.issubset(image_ids):
                reason = '本次没有提供相应原页图片，无法确认图像依据。'
            elif kind in {'flow', 'concept_map'}:
                nodes = diagram.get('nodes', [])
                node_ids = {node['id'] for node in nodes}
                if len(nodes) < 2 or len(node_ids) != len(nodes) or not diagram.get('edges') or any(edge['from_id'] not in node_ids or edge['to_id'] not in node_ids for edge in diagram.get('edges', [])):
                    reason = '图解节点或连接不完整，暂不展示不确定的关系。'
            elif kind in {'bar', 'line', 'scatter'}:
                data = diagram.get('data', [])
                if len(data) < 2:
                    reason = '资料中的可核实数据不足，暂不绘制数值图。'
                elif diagram['evidence'] == 'illustration':
                    reason = '未提供课件数值依据，暂不把示例数值绘制为资料数据。'
                elif diagram['evidence'] == 'source_text':
                    # Check literal numbers, not fabricated/recovered calculations. Image-derived
                    # values are checked by the existing source-image reviewer instead.
                    text = '\n'.join(by_id[id]['text'] for id in ids)
                    numbers = []
                    for token in re.findall(r'(?<![A-Za-z0-9_.])[-+]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)(?:[eE][-+]?\d+)?', text):
                        try:
                            numbers.append(float(token.replace(',', '')))
                        except ValueError:
                            continue
                    required = [item['y'] for item in data] + ([item['x'] for item in data] if kind != 'bar' else [])
                    if any(not any(abs(value - n) <= 1e-9 * max(1, abs(value)) for n in numbers) for value in required):
                        reason = '绘图数值未能逐项对应原文，暂不展示，避免错误还原课件数据。'
            elif kind == 'normal' and not re.search(r'正态|normal\s+(distribution|curve)|gaussian', ' '.join(by_id[id]['text'] for id in ids), re.I):
                reason = '引用资料尚未确认正态分布概念，暂不添加此数学示意。'
            if reason:
                diagram.update(evidence='needs_review', title_zh='课件原图待核对' if kind == 'source_figure' else '图解待核对',
                               title_en='Source artwork awaiting review' if kind == 'source_figure' else 'Diagram awaiting review',
                               reading_zh='图解依据未完整核实，请打开引用资料核对。',
                               reading_en='Visual evidence is incomplete. Check the cited source.',
                               takeaway_zh='暂不根据未核实的图解给出确定结论。',
                               takeaway_en='An unverified visual does not establish a definite conclusion.', review_note_zh=reason,
                               review_note_en='The visual or its evidence is incomplete. Check the cited source before relying on it.')
                if kind == 'source_figure':
                    diagram.update(reading_zh='这是引用页提取的原图区域，图意尚未核实，请对照原页文字阅读。',
                                   reading_en='This is an artwork region from the cited page. Its meaning is unverified; compare the original text.',
                                   takeaway_zh='图形细节待核对，不能据此确定知识结论。',
                                   takeaway_en='Visual details need review before drawing a conclusion.')
                else:
                    diagram.update(nodes=[], edges=[], data=[])


def attach_source_candidates(section: dict, sources: list[dict]):
    """Do not lose original artwork when a model omits an optional diagram field."""
    seen = {(id, diagram.get('figure_id')) for point in section['points'] for diagram in point.get('diagrams', []) if diagram['kind'] == 'source_figure' for id in diagram['source_ids']}
    for source in sources:
        for figure in source.get('figures', []):
            if (source['id'], figure['id']) in seen:
                continue
            candidates = [point for point in section['points'] if source['id'] in point['source_ids'] and len(point.get('diagrams', [])) < 2]
            if not candidates:
                continue
            point = min(candidates, key=lambda item: len(item.get('diagrams', [])))
            point.setdefault('diagrams', []).append(dict(kind='source_figure', figure_id=figure['id'],
                title_zh='课件原图候选', title_en='Source artwork candidate',
                reading_zh='这是引用页中的原图区域，请结合本知识点及原页标题阅读。图意尚未由模型确认。',
                reading_en='This artwork comes from the cited page. Read it with the concept and original heading; its meaning has not been confirmed by the model.',
                takeaway_zh='先对照原图和文字，不能仅凭图形外观推断结论。',
                takeaway_en='Compare the source image and text; appearance alone does not establish a conclusion.',
                evidence='needs_review', source_ids=[source['id']], nodes=[], edges=[], data=[]))
            seen.add((source['id'], figure['id']))


def validate_diagrams(section: dict, sources: list[dict], image_ids: set):
    from backend.app.services.workspace_ai import ModelUnavailable
    expected = {item['id'] for item in sources}
    for point in section['points']:
        for diagram in point.get('diagrams', []):
            ids = set(diagram['source_ids'])
            if not ids or not ids.issubset(expected) or not ids.issubset(point['source_ids']):
                raise ModelUnavailable('图解包含无效知识点引用，已保留进度，请重试本批。')
            if diagram['evidence'] == 'source_image' and not ids.issubset(image_ids):
                raise ModelUnavailable('图解声称使用了未提供的图片，请核对原页。')
