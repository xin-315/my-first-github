#!/usr/bin/env python3
"""CLI entrypoint for the Cycle 4 bounded GraphRAG retrieval prototype.

Owner: Hao Jiang (50106065)

Runs 100% offline with zero credentials or external Neo4j/LLM calls.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.services.graphrag_prototype import (
    BoundedGraphRetriever,
    load_mmlu_benchmark_summary,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the Cycle 4 bounded offline GraphRAG retrieval prototype."
    )
    parser.add_argument("--query", help="Free-text concept query against the bounded 17-question graph.")
    parser.add_argument("--subject", help="Optional subject filter (e.g. law, cs, econ, se).")
    parser.add_argument("--max-hops", type=int, default=1, help="Bounded hop limit (1 or 2).")
    parser.add_argument("--question", help="Question ID for baseline-vs-graph comparison (e.g. law_1).")
    parser.add_argument("--option", help="Option key for comparison (e.g. A).")
    parser.add_argument(
        "--mmlu-summary",
        action="store_true",
        help="Print deterministic summary parsed from graphrag（终）/final_systematic_report.csv.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run a reproducible multi-case demonstration (helpful cases + non-helpful failure cases).",
    )
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    args = parser.parse_args(argv)

    retriever = BoundedGraphRetriever()
    payload: dict = {
        "graph_stats": {
            "questions": retriever.question_count,
            "subjects": retriever.subject_codes,
            "nodes": retriever.total_graph_nodes,
            "edges": retriever.total_graph_edges,
        }
    }

    if args.query is not None:
        payload["retrieval"] = retriever.retrieve(
            args.query, subject=args.subject, max_hops=args.max_hops
        ).to_dict()

    if args.question and args.option:
        payload["comparison"] = retriever.compare_baseline_vs_graph(
            args.question, args.option, max_hops=args.max_hops
        ).to_dict()

    if args.mmlu_summary or args.demo:
        payload["mmlu_summary"] = load_mmlu_benchmark_summary()

    if args.demo or (args.query is None and not args.question and not args.mmlu_summary):
        payload["demo_comparisons"] = [
            retriever.compare_baseline_vs_graph("law_1", "A", max_hops=1).to_dict(),
            retriever.compare_baseline_vs_graph("cs_2", "B", max_hops=1).to_dict(),
            retriever.compare_baseline_vs_graph("econ_1", "A", max_hops=1).to_dict(),
        ]
        payload["non_helpful_cases"] = [
            retriever.retrieve("quantum_mechanics_hamiltonian_eigenvalue", max_hops=1).to_dict(),
            retriever.retrieve("Revocation period", subject="cs", max_hops=1).to_dict(),
        ]

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    stats = payload["graph_stats"]
    print(
        f"Bounded Graph Index: {stats['questions']} questions, "
        f"{len(stats['subjects'])} subjects, {stats['nodes']} nodes, {stats['edges']} directed edges."
    )

    if "retrieval" in payload:
        r = payload["retrieval"]
        print(f"\n[Query] '{r['query']}' (subject={r['subject_filter']}, max_hops={r['max_hops']})")
        print(f"  evidence_found: {r['evidence_found']} | matched_questions: {r['matched_question_ids']}")
        print(f"  note: {r['note']}")
        for stmt in r["statements"][:6]:
            print(f"    - {stmt}")

    if "comparison" in payload:
        c = payload["comparison"]
        print(f"\n[Comparison] {c['question_id']}:{c['selected_option']} ({c['subject']})")
        print(f"  Baseline       : {c['baseline_response']}")
        print(f"  Graph-Augmented: {c['graph_augmented_response']}")

    if "demo_comparisons" in payload:
        print("\n=== Baseline vs Graph-Augmented Comparisons ===")
        for c in payload["demo_comparisons"]:
            print(f"- {c['question_id']}:{c['selected_option']} ({c['subject']}) -> triples={c['retrieved_triple_count']}, changed={c['evidence_changed_response']}")
            print(f"  Baseline: {c['baseline_response']}")
            print(f"  Graph   : {c['graph_augmented_response']}")

    if "non_helpful_cases" in payload:
        print("\n=== Cases Where Retrieval Does Not Help ===")
        for r in payload["non_helpful_cases"]:
            print(f"- query='{r['query']}' (subject={r['subject_filter']}) -> evidence_found={r['evidence_found']} | {r['note']}")

    if "mmlu_summary" in payload:
        m = payload["mmlu_summary"]
        print("\n=== Offline MMLU 12-Subject Summary (final_systematic_report.csv) ===")
        print(
            f"  Subjects: {m['subject_count']} | Wins: {m['wins']} | Ties: {m['ties']} | Losses: {m['losses']} | "
            f"Mean Base: {m['mean_base']:.4f} | Mean Ours: {m['mean_ours']:.4f} | Mean Delta: {m['mean_delta_pp']:+.2f} pp"
        )
        print(f"  Best: {m['best_subject']} | Negative regressions: {m['negative_subjects']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
