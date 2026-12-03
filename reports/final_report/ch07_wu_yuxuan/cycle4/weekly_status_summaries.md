# Cycle 4 Weekly Status Summaries

**Coordinator:** Yuxuan Wu (50106070) · **Cycle:** 3–30 November 2026

## Week 1 (3–7 November 2026) — Scope Freeze, Task Packs & First Vertical Slice
- **Completed & verified**:
  - Published master Cycle 4 assignment (`25289b9`) and split it into 10 per-member task packs plus personal-folder index (`5687727`).
  - Completed repository credential hygiene purge (`e9ae9b0`), removing hardcoded offline keys and `.zip` archives.
  - Merged **PR #24** (Ch6 testing package), **PR #25** (Siqin Dong's question-pack parser, CLI gate, `DiagnosticService(quiz_repo=...)`, and 49 tests -> **232 passed**), **PR #26**, and **PR #27** (Ch5.5 + Ch1 peer review).
- **Open risks at end of Week 1**:
  - 8 of 10 Cycle 4 member tracks were still `NOT STARTED`.
  - No Cycle 4 row was listed for Zijian Zhang (`50106035`); flagged for supervisor confirmation.

## Week 2 (8–15 November 2026) — Independent Verification & Traceability Checkpoints
- **Completed & verified**:
  - **PR #28** submitted by Weixin Xie (`bf59381`): Nov 9 & Nov 15 traceability updates, repeatable `run_review.py`, 68-option mapping audit, and 12-finding review log.
  - **PR #29** submitted by Mingjie Yang (`98e7bf1`): 30 integration/failure tests (`26 passed, 4 strict xfail`) with clean-checkout evidence uncovering parser edge issues **C4-01** (invalid UTF-8) and **C4-02** (lossy optional-field export).
- **Open risks at end of Week 2**:
  - PR #28 and PR #29 remained unmerged on `master`.
  - Bounded GraphRAG prototype (Jiang), dynamic quiz states (Xi), updated architecture diagrams (Wang), clean-start packaging (Liang), user-scenario trial (Lin), and independent verification (Luo) had not yet landed.

## Week 3 (16–23 November 2026) — Completing Remaining Slices for Project Update 3 (25 Nov)
- **Completed & verified (on `cycle4/task-assignment-master` based on `xin/master` `5687727`)**:
  - **02 Hao Jiang**: Offline bounded GraphRAG prototype (`backend/app/services/graphrag_prototype.py`, 17 Q / 85 nodes / 68 edges), CLI demo, CSV MMLU parser (`7W/3T/2L`), non-helpful failure-case analysis, and **8 passing tests**.
  - **04 Yusai Xi**: Zero-CDN interactive dynamic quiz flow prototype (`dynamic_quiz_flow.html` + `.js`) covering `ready`, `loading`, `empty`, `error`, and `offline-fallback` states, aligned with Siqin Dong's `RADAR_DIMENSIONS`, plus **4 passing acceptance tests**.
  - **07 Sijian Wang**: Cycle 4 architecture & data-flow review, 2 implemented-only Mermaid + SVG diagrams (no stale `/api/answer` or `server.py`), and element-to-code walkthrough.
  - **08 Zixuan Liang**: Automated clean-start verification script (`verify_clean_start.py`, `overall_pass: true`), dependency/config notes, and offline fallback guide honestly flagging `frontend/index.html` ECharts CDN.
  - **09 Yongtong Lin**: 5 English user scenarios (`US-01`–`US-05`), testable acceptance criteria (`AC-U1`–`AC-U5`), reproducible trial script (`run_user_trial.py`), and response to PR #27 peer review.
  - **10 Wenxi Luo**: Independent full rerun (`run_verification.py`) verifying **244 passed, 0 failed** in `6.85 s` with JUnit XML evidence and a 9-item discrepancy/risk register (`DR-01`–`DR-09`).
  - **03 Yuxuan Wu**: Integration checklist, PR #24–#29 review log, weekly summaries, decision/risk log, and Project Update 3 evidence pack.
- **Open items before 30 November deadline**:
  1. Merge PR #28, PR #29, and the Week 3 Cycle 4 branch into `master`, then rerun combined `pytest` (`270 passed, 4 strict xfail` expected before C4-01/C4-02 fixes).
  2. Complete individual English Understanding Checkpoints with every member so `NEEDS REVIEW` entries can be legitimately promoted to `UNDERSTOOD`.
  3. Confirm Zijian Zhang's Cycle 4 ownership status with the supervisor.
