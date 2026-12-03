# Cycle 4 — Independent Integration Verification & Consistency Audit

**Owner:** Wenxi Luo (50106012) · **Cycle:** 4 (3–30 November 2026) · **Date:** 23 November 2026  
**Task status:** `IN PROGRESS` · **Understanding checkpoint:** `NEEDS REVIEW` (owner oral explanation and live demonstration pending)

This directory contains the Cycle 4 deliverables for *"Independently verify integration, test results, and evidence consistency."*

## 1. Deliverables

| Required evidence | Location | Status |
| :--- | :--- | :--- |
| Independent verification checklist across all 10 member tracks | [`verification_checklist.md`](verification_checklist.md) | Done |
| Reproducible verification runner & full test artifacts | [`run_verification.py`](run_verification.py), [`evidence/verification_summary.json`](evidence/verification_summary.json), [`evidence/pytest_full.txt`](evidence/pytest_full.txt), [`evidence/pytest_full.xml`](evidence/pytest_full.xml) | Done (`244 passed, 0 failed`) |
| Independent list of discrepancies and remaining risks | [`discrepancies_and_risks.md`](discrepancies_and_risks.md) | Done |
| Understanding checkpoint preparation | [`viva_cycle4.md`](viva_cycle4.md) | Done (`NEEDS REVIEW`) |

## 2. Reproduce the independent run

```powershell
python reports/final_report/ch08_luo_wenxi/cycle4/run_verification.py
```

Running this command strips `QWEN_API_KEY`, `DASHSCOPE_API_KEY`, and `ZHIPU_API_KEY` from child processes, executes the entire `pytest` suite with JUnit XML capture, reruns five cross-member CLI checks, inventories Cycle 4 deliverables, and performs archive/credential hygiene scanning.
