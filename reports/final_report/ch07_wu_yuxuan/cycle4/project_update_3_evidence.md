# Project Update 3 — Evidence Summary (Checkpoint: 25 November 2026)

**Course:** JC2001 Software Engineering · **Group:** Group 5 (`StudyGraph`)  
**Prepared by:** Yuxuan Wu (50106070) · **Date:** 23 November 2026  
**Repository:** `xin-315/my-first-github` (default branch `master`)

## 1. Executive progress summary

Cycle 4 (3–30 November 2026) focuses on delivering a small, explainable, offline-verifiable Proof-of-Concept slice rather than claiming unverified platform features. As of **23 November 2026**:

- **Automated test suite (verified offline, zero API keys)**: **`244 passed, 0 failed, 0 errors`** in `4.55 s` (`183` Cycle 3 baseline + `49` PR #25 parser tests + `8` bounded GraphRAG prototype tests + `4` dynamic quiz flow acceptance tests). An additional **30 integration/failure tests** (`26 passed, 4 strict xfail`) are ready in open **PR #29** (`Mingjie Yang`). Note that per Week 11 QA principles, passing `244` tests confirms incremental regression stability rather than proving zero defects.
- **Working vertical slices demonstrated offline**:
  1. **Question Pack Parser & Validation Gate** (Siqin Dong, PR #25 merged): `backend/app/services/question_parser.py` + `scripts/validate_question_pack.py` + `DiagnosticService(quiz_repo=...)`. Valid sample exits `0` (`2` accepted) and diagnoses `law_1:A` end-to-end; invalid sample exits `1` (`12` errors, `1` warning with JSON paths).
  2. **Bounded Offline GraphRAG Retrieval Prototype** (Hao Jiang): `backend/app/services/graphrag_prototype.py` + `scripts/run_graphrag_prototype.py` indexes `17` curated questions (`9` subjects, `85` nodes, `68` directed edges), contrasts binary baseline vs. graph-grounded feedback, parses `graphrag（终）/final_systematic_report.csv` (`12` MMLU subjects, `n = 4,445`: `7` wins / `3` ties / `2` losses), and explicitly documents where retrieval fails (`High School Physics -1.32 pp`, `High School Us History -1.00 pp`, and out-of-domain misses).
  3. **Zero-CDN Dynamic Quiz User Flow Prototype** (Yusai Xi): `ch05_xi_yusai/cycle4/prototype/dynamic_quiz_flow.html` + `.js` demonstrates explicit `ready`, `loading`, `empty`, `error`, and `offline-fallback` states with one-click recovery controls and shared 5-dimension radar vocabulary (`recall`, `boundary`, `trapDefense`, `synthesis`, `precision`).
  4. **Architecture, Packaging, User Acceptance & Independent Verification** (Sijian Wang, Zixuan Liang, Yongtong Lin, Wenxi Luo, plus open PR #28 by Weixin Xie and PR #29 by Mingjie Yang): All 10 assigned Cycle 4 tracks now have concrete English artefacts and reproducible verification scripts.

## 2. Reproducible verification commands (run from repository root)

```powershell
# Full offline regression & Cycle 4 test suite (244 passed expected before PR #29 merge)
python -m pytest tests -q

# Independent multi-slice verification runner (writes JUnit XML + summary JSON)
python reports/final_report/ch08_luo_wenxi/cycle4/run_verification.py

# Clean-start route & hygiene probe (zero .env, zero API keys, zero .zip archives)
python reports/final_report/ch05_liang_zixuan/cycle4/verify_clean_start.py

# Question pack parser & diagnosis slice (exit 0 valid / exit 1 invalid)
python scripts/validate_question_pack.py reports/final_report/ch05_dong_siqin/cycle4/samples/valid_pack.json --diagnose law_1:A
python scripts/validate_question_pack.py reports/final_report/ch05_dong_siqin/cycle4/samples/invalid_pack.json

# Bounded GraphRAG prototype & MMLU CSV summary
python scripts/run_graphrag_prototype.py --demo
```

## 3. Honest limitations and actions remaining before 30 November

1. **Pending GitHub merges**: Open PR #28 (Weixin Xie) and PR #29 (Mingjie Yang) plus the newly completed Week 3 slices need to be merged into `master` and re-verified together.
2. **Oral Understanding Checkpoints pending**: Every member's technical artefacts are currently marked `NEEDS REVIEW` until each owner completes a live English walkthrough and explanation (Working Rule 6).
3. **Open technical gaps disclosed transparently**:
   - Parser edge cases **C4-01** (invalid UTF-8 -> exit 2) and **C4-02** (lossy optional-field export) identified by PR #29.
   - Main SPA (`frontend/index.html:45`) still loads ECharts from an external CDN (unlike the zero-CDN Cycle 4 prototype).
   - `GET /api/quiz` still includes answer/trap fields in public responses, and `GET /api/reports/summary` returns static demo baselines labelled `session_telemetry` for known subjects.
   - `ch02_zhang_zijian/` (Zijian Zhang, `50106035`) has no Cycle 4 row in the master table; supervisor confirmation requested.
