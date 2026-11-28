#!/usr/bin/env python3
"""Run the bounded retrieval demo or reproduce its offline comparison evidence."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.app.models.retrieval import RetrievalRequest
from backend.app.services.retrieval_service import RetrievalService

CASES_PATH = REPO_ROOT / "reports/final_report/ch05_jiang_hao/cycle4/evaluation_cases.json"


async def evaluate(service: RetrievalService) -> dict:
    fixture = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    rows = []
    counts = {"true_positive": 0, "false_negative": 0, "false_positive": 0, "true_negative": 0}
    for case in fixture["cases"]:
        result = await service.compare(RetrievalRequest(query=case["query"], subject=case.get("subject")))
        retrieved = bool(result.retrieval.evidence)
        relevant = case["relevant"]
        classification = (
            "true_positive" if retrieved and relevant else
            "false_positive" if retrieved else
            "false_negative" if relevant else "true_negative"
        )
        counts[classification] += 1
        evidence = {fact.node.id: fact for fact in result.retrieval.evidence}
        relations = {edge.id: edge for edge in result.retrieval.relations}
        paths_valid = True
        for fact in evidence.values():
            paths_valid &= len(fact.path_nodes) == len(fact.path_edges) + 1
            for index, edge_id in enumerate(fact.path_edges):
                edge = relations.get(edge_id)
                paths_valid &= edge is not None and {
                    edge.source, edge.target
                } == {fact.path_nodes[index], fact.path_nodes[index + 1]}
        checks = {
            "status_matches_documented_observation": result.retrieval.status == case["observed_status"],
            "citations_resolve": set(result.graph_rag.citations).issubset(evidence),
            "sources_present": all(fact.node.source and fact.node.source_note for fact in evidence.values()),
            "paths_resolve": bool(paths_valid),
            "target_present_when_retrieved": not relevant or not retrieved or case["target"] in evidence,
            "only_evidence_changes_between_prompts": (
                json.loads(result.baseline.prompt)["question"] == json.loads(result.graph_rag.prompt)["question"]
                and json.loads(result.baseline.prompt)["graph_evidence"] == []
            ),
            "template_generation": result.generation_mode_used == "template",
        }
        rows.append({
            "case": case, "classification": classification, "checks": checks,
            "response_changed": result.baseline.text != result.graph_rag.text,
            "comparison": result.model_dump(),
        })
    return {
        "schema_version": "1.0",
        "evaluation_kind": "authored_retrieval_contract_checks",
        "corpus": service.describe() | {"live_key_configured": "not inspected by this evaluation"},
        "cases_sha256": hashlib.sha256(CASES_PATH.read_bytes()).hexdigest(),
        "case_count": len(rows), "classification_counts": counts,
        "all_contract_checks_passed": all(all(row["checks"].values()) for row in rows),
        "interpretation": (
            "Known false positives and false negatives are retained. Passing contract checks "
            "does not mean every retrieval is relevant. No answer-accuracy, latency, LLM "
            "improvement or educational-effectiveness result is measured."
        ),
        "results": rows,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--query", help="one free-text question")
    action.add_argument("--evaluate", action="store_true", help="run the fixed offline cases")
    parser.add_argument("--subject", default=None)
    parser.add_argument("--max-hops", type=int, default=1)
    parser.add_argument("--top-k", type=int, default=4)
    parser.add_argument("--live", action="store_true", help="explicitly request two Qwen calls; needs a backend key")
    parser.add_argument("--output", type=Path, help="save JSON; otherwise print JSON to stdout")
    args = parser.parse_args(argv)
    if args.evaluate and (args.live or args.subject is not None or args.max_hops != 1 or args.top_k != 4):
        parser.error("--evaluate uses the fixed offline defaults; use --query to change settings")
    try:
        service = RetrievalService()
        if args.evaluate:
            result = asyncio.run(evaluate(service))
        else:
            request = RetrievalRequest(
                query=args.query, subject=args.subject, max_hops=args.max_hops,
                top_k=args.top_k, generation_mode="live" if args.live else "template",
            )
            result = asyncio.run(service.compare(request)).model_dump()
    except (ValueError, OSError) as error:
        print("Retrieval input/corpus error: " + str(error), file=sys.stderr)
        return 2
    content = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
        print("Saved retrieval evidence to " + str(args.output))
    else:
        print(content, end="")
    return 0 if result.get("all_contract_checks_passed", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
