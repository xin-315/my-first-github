"""One source-scoped practice catalogue for parsed and reviewed AI examples."""
from __future__ import annotations

import hashlib
import json
import re


def practice_catalog(materials: list[dict], guide: dict | None = None) -> list[dict]:
    pages = {page['id']: (material, page) for material in materials for page in material['pages']}
    result = []
    for material in materials:
        for exercise in material['exercises']:
            page = pages.get(exercise['source_id'])
            if not page:
                continue
            quality = page[1].get('quality', {})
            result.append(dict(exercise, source_ids=[exercise['source_id']], material_id=material['id'],
                               filename=material['filename'], guide_examples=[],
                               needs_review=bool(quality.get('formula_layout') or quality.get('unresolved_symbols'))))
    seen = set()
    # Drafts have not passed source review and must not become practice questions.
    for section in (guide or {}).get('sections', []):
        for example in section.get('worked_examples', []):
            ids = list(dict.fromkeys(example.get('source_ids', [])))
            if not ids or not set(ids).issubset(pages):
                continue
            identity = json.dumps([sorted(ids), re.sub(r'\s+', '', example['problem_zh']).casefold(),
                                   re.sub(r'\s+', '', example['problem_en']).casefold()], ensure_ascii=False)
            if identity in seen:
                continue
            seen.add(identity)
            matches = [item for item in result if item.get('extraction') != 'guide_example'
                       and set(item['source_ids']) & set(ids)]
            if matches:
                # Keep original question IDs and answers; model explanations are supplemental.
                for item in matches:
                    item['guide_examples'].append(example)
                continue
            material, page = pages[ids[0]]
            pending = example['status'] == 'needs_review' or bool(set(ids) & set(section.get('layout_review_source_ids', [])))
            prompt = '\n\n'.join(pages[id][1]['text'] for id in ids) if pending else example['problem_zh']
            result.append(dict(id='guide_q_' + hashlib.sha256(identity.encode()).hexdigest()[:24],
                               source_id=ids[0], source_ids=ids, material_id=material['id'], filename=material['filename'],
                               prompt=prompt, prompt_en='' if pending else example['problem_en'],
                               reference_answer='', extraction='guide_example', needs_review=pending,
                               guide_examples=[example]))
    order = {id: index for index, id in enumerate(pages)}
    return sorted(result, key=lambda item: order[item['source_id']])


def public_practice(exercises: list[dict]) -> list[dict]:
    return [{key: value for key, value in item.items() if key != 'reference_answer'}
            | {'has_reference_answer': bool(item.get('reference_answer'))} for item in exercises]
