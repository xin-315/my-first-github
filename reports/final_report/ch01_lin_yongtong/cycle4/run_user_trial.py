#!/usr/bin/env python3
"""Reproducible user-scenario trial runner for Cycle 4 acceptance review.

Owner: Yongtong Lin (50106038)

Executes five concrete user-facing scenarios against the implemented FastAPI routes,
question-pack validator CLI, dynamic quiz flow prototype, and bounded GraphRAG CLI,
recording raw observations and user-understandability findings.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient
from backend.app.main import app


def main() -> int:
    client = TestClient(app)
    observations: dict = {}

    # US-01: Independent learner filters by Law and submits wrong option A on law_1
    law_items = client.get("/api/quiz?subject=law").json()
    diag_wrong = client.post("/api/diagnose", json={"question_id": "law_1", "selected_key": "A"}).json()
    diag_right = client.post("/api/diagnose", json={"question_id": "law_1", "selected_key": "B"}).json()
    observations["US-01_option_level_diagnosis"] = {
        "law_question_count": len(law_items),
        "wrong_option_response": {
            "is_correct": diag_wrong.get("is_correct"),
            "trap_title": diag_wrong.get("trap_title"),
            "prerequisite": diag_wrong.get("prerequisite"),
            "radar_dimension": diag_wrong.get("radar_dimension"),
            "fallback_mode": diag_wrong.get("fallback_mode"),
            "contains_socratic_guidance": bool(diag_wrong.get("socratic_guidance")),
        },
        "correct_option_response": {
            "is_correct": diag_right.get("is_correct"),
            "has_explanation": bool(diag_right.get("explanation")),
        },
        "usability_note": (
            "Diagnosis clearly names the misconception, prerequisite, and radar dimension, "
            "but curated strings in seed_questions.py are predominantly Chinese even when an English learner inspects the API."
        ),
    }

    # US-02: Learner enters an unsupported subject filter and encounters empty state
    empty_items = client.get("/api/quiz?subject=archaeology").json()
    empty_summary = client.get("/api/reports/summary?subject=archaeology").json()
    observations["US-02_empty_and_unknown_subject"] = {
        "quiz_response": empty_items,
        "summary_attempt_count": empty_summary.get("attempt_count"),
        "summary_data_source": empty_summary.get("data_source"),
        "usability_note": (
            "Unknown subjects degrade cleanly to [] and zero-attempt summaries rather than crashing; "
            "known subjects still display static demo baselines labelled 'session_telemetry', which can confuse learners."
        ),
    }

    # US-03: Content author validates a good pack and a broken pack before release
    valid_proc = subprocess.run(
        [
            sys.executable,
            "scripts/validate_question_pack.py",
            "reports/final_report/ch05_dong_siqin/cycle4/samples/valid_pack.json",
            "--json",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    invalid_proc = subprocess.run(
        [
            sys.executable,
            "scripts/validate_question_pack.py",
            "reports/final_report/ch05_dong_siqin/cycle4/samples/invalid_pack.json",
            "--json",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    valid_json = json.loads(valid_proc.stdout)
    invalid_json = json.loads(invalid_proc.stdout)
    observations["US-03_author_pack_validation"] = {
        "valid_exit_code": valid_proc.returncode,
        "valid_question_count": valid_json.get("question_count"),
        "invalid_exit_code": invalid_proc.returncode,
        "invalid_error_count": len([i for i in invalid_json.get("issues", []) if i.get("severity") == "error"]),
        "invalid_warning_count": len([i for i in invalid_json.get("issues", []) if i.get("severity") == "warning"]),
        "sample_error_paths": [i.get("path") for i in invalid_json.get("issues", [])[:4]],
        "usability_note": (
            "Each authoring defect reports a stable code and JSON path in one pass, making fixes actionable for non-developers."
        ),
    }

    # US-04: Offline learner checks LLM status and dynamic quiz flow recovery controls
    llm_health = client.get("/api/health/llm").json()
    proto_html = (
        REPO_ROOT / "reports" / "final_report" / "ch05_xi_yusai" / "cycle4" / "prototype" / "dynamic_quiz_flow.html"
    ).read_text(encoding="utf-8")
    observations["US-04_offline_and_failure_clarity"] = {
        "llm_health_ok": llm_health.get("ok"),
        "llm_health_kind": llm_health.get("kind"),
        "llm_health_suggestion": llm_health.get("suggestion"),
        "prototype_has_error_recovery": ("btn-error-retry" in proto_html and "btn-error-fallback" in proto_html),
        "prototype_has_empty_reset": "btn-empty-reset" in proto_html,
        "usability_note": (
            "/api/health/llm gives an actionable English suggestion when no key is set, and the Cycle 4 prototype "
            "provides explicit retry/fallback/reset buttons; main frontend/index.html still needs local ECharts bundling."
        ),
    }

    # US-05: Reviewer checks GraphRAG evidence transparency (where it helps vs. where it does not)
    graph_proc = subprocess.run(
        [sys.executable, "scripts/run_graphrag_prototype.py", "--demo", "--json"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    graph_json = json.loads(graph_proc.stdout)
    observations["US-05_graph_evidence_transparency"] = {
        "exit_code": graph_proc.returncode,
        "helpful_demo_count": sum(1 for c in graph_json["demo_comparisons"] if c["evidence_changed_response"]),
        "non_helpful_count": sum(1 for c in graph_json["non_helpful_cases"] if not c["evidence_found"]),
        "mmlu_negative_subjects": graph_json["mmlu_summary"]["negative_subjects"],
        "usability_note": (
            "Output states plainly when no graph triples exist and exposes the two negative MMLU subjects rather than hiding them."
        ),
    }

    out_dir = Path(__file__).resolve().parent / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "trial_observations.json").write_text(
        json.dumps(observations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(observations, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
