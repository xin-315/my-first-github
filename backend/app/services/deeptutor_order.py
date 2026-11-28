"""DeepTutor dependency ordering utility (Apache-2.0).

Extracted from deeptutor/book/agents/spine_synthesizer.py at
4c1e000d8563c5ac3b231baaaf149dc4dc4d2406. Function body unchanged.
Changes: standalone imports and deferred type annotations; local adapter supplies
chapter/graph objects. See third_party/teaching/NOTICE.md and DeepTutor-LICENSE.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

Chapter = Any
ConceptGraph = Any


def _topological_sort(chapters: list[Chapter], graph: ConceptGraph) -> list[Chapter]:
    """Re-order chapters so that ``covers`` follow concept-graph dependencies.

    Falls back to original order on any inconsistency.
    """
    if not chapters or not graph.nodes:
        return chapters

    # Map each concept id → first chapter index that covers it.
    chapter_of: dict[str, int] = {}
    for idx, chapter in enumerate(chapters):
        covers = (chapter.__pydantic_extra__ or {}).get("covers") or []
        for nid in covers:
            chapter_of.setdefault(nid, idx)

    # Build chapter-level dependency graph.
    n = len(chapters)
    chapter_adj: dict[int, set[int]] = defaultdict(set)
    indeg: dict[int, int] = {i: 0 for i in range(n)}
    for edge in graph.edges:
        if edge.relation != "depends_on":
            continue
        src_idx = chapter_of.get(edge.src)
        dst_idx = chapter_of.get(edge.dst)
        if src_idx is None or dst_idx is None or src_idx == dst_idx:
            continue
        if dst_idx in chapter_adj[src_idx]:
            continue
        chapter_adj[src_idx].add(dst_idx)
        indeg[dst_idx] += 1

    # Kahn — break ties by original order to keep author intent.
    ready = sorted([i for i in range(n) if indeg[i] == 0])
    ordered: list[int] = []
    while ready:
        i = ready.pop(0)
        ordered.append(i)
        for j in sorted(chapter_adj[i]):
            indeg[j] -= 1
            if indeg[j] == 0:
                ready.append(j)
                ready.sort()

    if len(ordered) != n:
        # Cycle in chapter graph → bail out, keep original order.
        return chapters
    return [chapters[i] for i in ordered]
