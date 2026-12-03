#!/usr/bin/env python3
"""Reproducible clean-start verification script for the Cycle 4 StudyGraph prototype.

Owner: Zixuan Liang (50106037)

Verifies package imports, offline FastAPI routes (zero credentials, no .env required),
question-pack validator CLI, bounded GraphRAG CLI, and archive/secret hygiene.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _check_imports() -> dict:
    versions = {}
    for mod_name in ("fastapi", "uvicorn", "pydantic", "httpx", "pytest"):
        mod = __import__(mod_name)
        versions[mod_name] = getattr(mod, "__version__", "installed")
    return versions


def _check_http_routes() -> list[dict]:
    from fastapi.testclient import TestClient
    from backend.app.main import app

    client = TestClient(app)
    probes = [
        ("GET", "/", None),
        ("GET", "/api/health", None),
        ("GET", "/api/health/llm", None),
        ("GET", "/api/quiz", None),
        ("GET", "/api/quiz?subject=law", None),
        ("GET", "/api/quiz?subject=unknown_dept", None),
        ("POST", "/api/diagnose", {"question_id": "law_1", "selected_key": "A"}),
        ("GET", "/api/reports/summary", None),
        ("GET", "/api/reports/trend", None),
        ("GET", "/api/auth/demo-users", None),
    ]
    results = []
    for method, path, body in probes:
        t0 = time.perf_counter()
        if method == "GET":
            resp = client.get(path)
        else:
            resp = client.post(path, json=body)
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        item = {
            "method": method,
            "path": path,
            "status_code": resp.status_code,
            "elapsed_ms": elapsed_ms,
        }
        if path == "/api/health/llm":
            payload = resp.json()
            item["llm_ok"] = payload.get("ok")
            item["llm_kind"] = payload.get("kind")
        elif path == "/api/diagnose":
            payload = resp.json()
            item["fallback_mode"] = payload.get("fallback_mode")
            item["radar_dimension"] = payload.get("radar_dimension")
        elif path == "/api/quiz":
            item["question_count"] = len(resp.json())
        results.append(item)
    return results


def _run_cli(args: list[str], expected_rc: int) -> dict:
    env = dict(os.environ)
    env.pop("QWEN_API_KEY", None)
    env.pop("DASHSCOPE_API_KEY", None)
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "command": " ".join(args),
        "returncode": proc.returncode,
        "expected_rc": expected_rc,
        "passed": proc.returncode == expected_rc,
        "elapsed_ms": elapsed_ms,
        "stdout_head": proc.stdout.strip().splitlines()[:4],
    }


def _check_hygiene() -> dict:
    zips = [str(p.relative_to(REPO_ROOT)) for p in REPO_ROOT.rglob("*.zip") if ".git" not in p.parts]
    env_files = [str(p.relative_to(REPO_ROOT)) for p in REPO_ROOT.glob(".env")]
    index_html = (REPO_ROOT / "frontend" / "index.html").read_text(encoding="utf-8", errors="ignore")
    cdn_in_main_spa = "jsdelivr.net" in index_html.lower()
    return {
        "tracked_or_present_zip_archives": zips,
        "dotenv_present_at_root": env_files,
        "main_spa_has_external_cdn_echarts_gap": cdn_in_main_spa,
    }


def main() -> int:
    report = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "repo_root": REPO_ROOT.name,
        "packages": _check_imports(),
        "http_routes": _check_http_routes(),
        "cli_checks": [
            _run_cli(
                [
                    "scripts/validate_question_pack.py",
                    "reports/final_report/ch05_dong_siqin/cycle4/samples/valid_pack.json",
                    "--diagnose",
                    "law_1:A",
                ],
                expected_rc=0,
            ),
            _run_cli(
                [
                    "scripts/validate_question_pack.py",
                    "reports/final_report/ch05_dong_siqin/cycle4/samples/invalid_pack.json",
                ],
                expected_rc=1,
            ),
            _run_cli(["scripts/run_graphrag_prototype.py", "--demo", "--json"], expected_rc=0),
        ],
        "hygiene": _check_hygiene(),
    }

    routes_ok = all(r["status_code"] == 200 for r in report["http_routes"])
    cli_ok = all(c["passed"] for c in report["cli_checks"])
    hygiene_ok = len(report["hygiene"]["tracked_or_present_zip_archives"]) == 0
    report["overall_pass"] = routes_ok and cli_ok and hygiene_ok

    out_dir = Path(__file__).resolve().parent / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "clean_start_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
