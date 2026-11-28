"""Source-bound curriculum adapter for OpenMAIC runtime and DeepTutor ordering.

Planning previews organize sources; they never become evidence for explanations.
The caller owns storage, cancellation, credentials and measured model requests.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from types import SimpleNamespace

from backend.app.models.workspace import CourseCurriculum
from backend.app.services import workspace_ai as ai
from backend.app.services import openmaic_runtime
from backend.app.services.deeptutor_order import _topological_sort

PROMPTS = Path(__file__).resolve().parents[1] / 'data' / 'teaching'
CURRICULUM_PROMPT = (PROMPTS / 'curriculum.txt').read_text(encoding='utf-8')
MODULE_PROMPT = (PROMPTS / 'module.txt').read_text(encoding='utf-8')
WINDOW_SIZE = 32


async def plan(course, sources, config, earlier, *, telemetry=None):
    requirement = (CURRICULUM_PROMPT.replace('CourseCurriculum schema', 'OpenMAICCurriculum schema (outlines instead of modules)') +
                   '\nCourse and goal (data): ' + json.dumps(dict(name=course['name'], goal=course['goal']), ensure_ascii=False) +
                   '\nEarlier windows (navigation only): ' + json.dumps(earlier, ensure_ascii=False))
    value = await openmaic_runtime.plan_curriculum(requirement, sources, config, telemetry=telemetry)
    # Upstream enrichment preserves these local source and bilingual fields.
    modules = CourseCurriculum.model_validate(dict(modules=value['outlines'])).model_dump()['modules']
    ids = [m['id'] for m in modules]
    if len(ids) != len(set(ids)) or any(p not in ids for m in modules for p in m['prerequisites']):
        raise ai.ModelUnavailable('教学大纲模块或前置引用无效，请重试规划。')
    chapters = [SimpleNamespace(__pydantic_extra__=dict(covers=[m['id']]), value=m) for m in modules]
    graph = SimpleNamespace(nodes=ids, edges=[SimpleNamespace(src=p, dst=m['id'], relation='depends_on')
                                            for m in modules for p in m['prerequisites']])
    # DeepTutor provides stable dependency ordering. The strict local validator
    # then rejects self-references/cycles (the upstream utility alone falls back).
    ordered = dict(modules=[c.value for c in _topological_sort(chapters, graph)])
    return validate_curriculum(ordered, {s['fragment_index'] for s in sources})


def inventory(fragments: list[dict]) -> list[dict]:
    """Every fragment gets a bounded preview, with no omitted source identities."""
    return [dict(fragment_index=index, source_id=source['id'], segment=source['segment'],
                 filename=source.get('filename', '')[:160], title=(source.get('heading') or source.get('title', ''))[:120],
                 number=source.get('number'),
                 headings=[b['text'][:90] for b in source.get('blocks', [])
                           if b.get('kind') in {'title', 'section_header'}][:3],
                 excerpt=source['text'][:600], excerpt_is_partial=len(source['text']) > 600)
            for index, source in enumerate(fragments)]


def validate_curriculum(value: dict, expected: set[int]) -> dict:
    try:
        parsed = CourseCurriculum.model_validate(value).model_dump()
    except (ValueError, TypeError) as error:
        raise ai.ModelUnavailable('教学大纲结构不完整，请继续生成以重试规划。') from error
    seen, earlier = set(), set()
    for module in parsed['modules']:
        indices = module['source_indexes']
        prerequisites = module['prerequisites']
        if (module['id'] in earlier or len(prerequisites) != len(set(prerequisites))
                or not set(prerequisites).issubset(earlier)):
            raise ai.ModelUnavailable('教学大纲的前置模块引用无效或存在循环，请重试规划。')
        if len(indices) != len(set(indices)) or seen.intersection(indices) or not set(indices).issubset(expected):
            raise ai.ModelUnavailable('教学大纲重复分配或引用了不存在的资料片段，请重试规划。')
        seen.update(indices)
        earlier.add(module['id'])
    if seen != expected:
        raise ai.ModelUnavailable('教学大纲遗漏了资料片段，尚未开始生成讲解，请继续生成。')
    return parsed


def apply_curriculum(curriculum, fragments, pack_sources):
    batches, assignments, modules = [], [], []
    for module in curriculum['modules']:
        module = copy.deepcopy(module)
        # Preserve source order inside each topic, while allowing dependency order
        # to move whole topics. Original fragment dicts remain intact.
        sources = [fragments[index] for index in sorted(module['source_indexes'])]
        module_batches = pack_sources(sources)
        module['batch_indexes'] = list(range(len(batches), len(batches) + len(module_batches)))
        module['source_ids'] = list(dict.fromkeys(source['id'] for source in sources))
        batches.extend(module_batches)
        assignments.extend([module['id']] * len(module_batches))
        modules.append(module)
    return dict(modules=modules), batches, assignments


def module_context(guide, index):
    modules = guide.get('curriculum', {}).get('modules', [])
    assignment = guide.get('batch_modules', [])
    if index >= len(assignment):
        return ''
    module = next((m for m in modules if m['id'] == assignment[index]), None)
    if not module:
        return ''
    context = {key: module[key] for key in ['id', 'title_zh', 'title_en', 'objective_zh', 'objective_en',
                                           'bridge_zh', 'bridge_en', 'concepts', 'prerequisites']}
    context['part'] = module['batch_indexes'].index(index) + 1
    context['total_parts'] = len(module['batch_indexes'])
    context['earlier_modules'] = [dict(id=m['id'], title_zh=m['title_zh'], title_en=m['title_en'])
                                  for m in modules[:modules.index(module)]
                                  if m['id'] in module['prerequisites']]
    return '\n' + MODULE_PROMPT + '\nCURRICULUM_CONTEXT (data):\n' + json.dumps(context, ensure_ascii=False)
