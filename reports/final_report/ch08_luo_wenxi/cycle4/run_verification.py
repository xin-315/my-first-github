#!/usr/bin/env python3
"""Independent Cycle 4 integration verification and evidence-consistency checker.

Owner: Wenxi Luo (50106012)

Runs the full automated test suite (producing stdout + JUnit XML), validates
cross-member Cycle 4 scripts, checks secret/archive hygiene, and cross-checks
evidence files across all member folders.
"""

from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
OUT_DIR = Path(__file__).resolve().parent / "evidence"


def _run(cmd: list[str], strip_keys: bool = True) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if strip_keys:
        env.pop("QWEN_API_KEY", None)
        env.pop("DASHSCOPE_API_KEY", None)
        env.pop("ZHIPU_API_KEY", None)
    return subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _scan_secrets_and_hygiene() -> dict:
    secret_patterns = [
        ("dashscope_sk", re.compile(r"sk-[A-Za-z0-9]{20,}")),
        ("neo4j_uri_literal", re.compile(r"neo4j\+s://[A-Za-z0-9._-]+")),
    ]
    hits = []
    for path in REPO_ROOT.rglob("*"):
        if ".git" in path.parts or not path.is_file():
            continue
        if path.suffix.lower() not in {".py", ".md", ".json", ".js", ".html", ".mmd", ".svg", ".txt", ".yml", ".yaml"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for label, pat in secret_patterns:
            for match in pat.finditer(text):
                # Allow obviously fake test fixtures containing 'test' or 'dummy' or repeated chars
                val = match.group(0)
                if "test" in str(path).lower() or "dummy" in val.lower() or "example" in val.lower() or "xxxx" in val.lower():
                    continue
                hits.append({"file": str(path.relative_to(REPO_ROOT)), "kind": label})
    zips = [str(p.relative_to(REPO_ROOT)) for p in REPO_ROOT.rglob("*.zip") if ".git" not in p.parts]
    return {"suspected_secret_hits": hits, "zip_archives_in_tree": zips}


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    junit_path = OUT_DIR / "pytest_full.xml"
    pytest_txt = OUT_DIR / "pytest_full.txt"

    # 1. Full pytest suite
    pt = _run([sys.executable, "-m", "pytest", "tests", "-q", f"--junitxml={junit_path}"])
    pytest_txt.write_text(pt.stdout + ("\n--- STDERR ---\n" + pt.stderr if pt.stderr else ""), encoding="utf-8")

    root = ET.parse(junit_path).getroot()
    suite = root.find("testsuite") if root.tag == "testsuites" else root
    test_summary = {
        "returncode": pt.returncode,
        "tests": int(suite.attrib.get("tests", 0)),
        "failures": int(suite.attrib.get("failures", 0)),
        "errors": int(suite.attrib.get("errors", 0)),
        "skipped": int(suite.attrib.get("skipped", 0)),
        "time_s": float(suite.attrib.get("time", 0.0)),
    }

    # 2. Independent cross-member script reruns
    scripts_checked = [
        ("dong_valid_pack", [sys.executable, "scripts/validate_question_pack.py", "reports/final_report/ch05_dong_siqin/cycle4/samples/valid_pack.json", "--diagnose", "law_1:A"], 0),
        ("dong_invalid_pack", [sys.executable, "scripts/validate_question_pack.py", "reports/final_report/ch05_dong_siqin/cycle4/samples/invalid_pack.json"], 1),
        ("jiang_graphrag_demo", [sys.executable, "scripts/run_graphrag_prototype.py", "--demo", "--json"], 0),
        ("liang_clean_start", [sys.executable, "reports/final_report/ch05_liang_zixuan/cycle4/verify_clean_start.py"], 0),
        ("lin_user_trial", [sys.executable, "reports/final_report/ch01_lin_yongtong/cycle4/run_user_trial.py"], 0),
    ]
    cli_results = {}
    for name, cmd, expected_rc in scripts_checked:
        proc = _run(cmd)
        cli_results[name] = {
            "returncode": proc.returncode,
            "expected_rc": expected_rc,
            "passed": proc.returncode == expected_rc,
        }

    # 3. Member Cycle 4 folder inventory in this checkout
    member_folders = {
        "01_siqin_dong": "reports/final_report/ch05_dong_siqin/cycle4",
        "02_hao_jiang": "reports/final_report/ch05_jiang_hao/cycle4",
        "03_yuxuan_wu": "reports/final_report/ch07_wu_yuxuan/cycle4",
        "04_yusai_xi": "reports/final_report/ch05_xi_yusai/cycle4",
        "05_mingjie_yang_local": "reports/final_report/ch06_yang_mingjie/cycle4",
        "06_weixin_xie_local": "reports/final_report/ch03_xie_weixin/cycle4",
        "07_sijian_wang": "reports/final_report/ch04_wang_sijian/cycle4",
        "08_zixuan_liang": "reports/final_report/ch05_liang_zixuan/cycle4",
        "09_yongtong_lin": "reports/final_report/ch01_lin_yongtong/cycle4",
        "10_wenxi_luo": "reports/final_report/ch08_luo_wenxi/cycle4",
    }
    folder_presence = {
        k: {
            "exists_in_checkout": (REPO_ROOT / rel).exists(),
            "file_count": sum(1 for p in (REPO_ROOT / rel).rglob("*") if p.is_file()) if (REPO_ROOT / rel).exists() else 0,
        }
        for k, rel in member_folders.items()
    }

    hygiene = _scan_secrets_and_hygiene()
    overall = (
        test_summary["returncode"] == 0
        and test_summary["failures"] == 0
        and test_summary["errors"] == 0
        and all(v["passed"] for v in cli_results.values())
        and len(hygiene["zip_archives_in_tree"]) == 0
    )

    summary = {
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "pytest": test_summary,
        "cli_checks": cli_results,
        "member_folder_presence": folder_presence,
        "hygiene": hygiene,
        "overall_pass": overall,
    }
    (OUT_DIR / "verification_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
