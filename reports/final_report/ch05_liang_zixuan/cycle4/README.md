# Cycle 4 — Runnable Package, Clean-Start Run-Through & Offline Fallback

**Owner:** Zixuan Liang (50106037) · **Cycle:** 4 (3–30 November 2026) · **Date:** 23 November 2026  
**Task status:** `IN PROGRESS` · **Understanding checkpoint:** `NEEDS REVIEW` (owner oral explanation and live demonstration pending)

This directory holds the Cycle 4 deliverables for *"Maintain the runnable package and reproducibility instructions for the Cycle 4 prototype."*

## 1. Deliverables

| Required evidence | Location | Status |
| :--- | :--- | :--- |
| Clean-start run-through instructions & automated probe | [`clean_start_runthrough.md`](clean_start_runthrough.md) & [`verify_clean_start.py`](verify_clean_start.py) | Done (`overall_pass: true`) |
| Recorded clean-start machine evidence | [`evidence/clean_start_report.json`](evidence/clean_start_report.json) | Done |
| Dependency & configuration notes (no `.zip` binaries in Git) | [`dependencies_and_config.md`](dependencies_and_config.md) | Done |
| Offline execution & failure fallback guide | [`offline_and_fallback_guide.md`](offline_and_fallback_guide.md) | Done |
| Understanding checkpoint preparation | [`viva_cycle4.md`](viva_cycle4.md) | Done (`NEEDS REVIEW`) |

## 2. Reproduce from a clean checkout

```powershell
# 1. Install minimal Python dependencies (no Node.js / Docker / Neo4j required)
pip install -r requirements.txt

# 2. Run the automated clean-start probe (zero .env, zero API keys)
python reports/final_report/ch05_liang_zixuan/cycle4/verify_clean_start.py

# 3. Run the full automated test suite
python -m pytest tests -q

# 4. Launch the single-process local web console
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
