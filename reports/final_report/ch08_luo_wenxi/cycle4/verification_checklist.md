# Independent Integration Verification Checklist — Cycle 4

**Owner:** Wenxi Luo (50106012) · **Verified Date:** 23 November 2026  
**Base Commit:** `5687727e903311a081896208e800e1d0f6c322cf` (`xin/master`) + Cycle 4 working tree additions  
**Raw evidence:** [`evidence/verification_summary.json`](evidence/verification_summary.json), [`evidence/pytest_full.xml`](evidence/pytest_full.xml)

## 1. Automated execution checks

| Check ID | Scope | Command / Artefact | Expected | Observed | Result |
| :-: | :--- | :--- | :--- | :--- | :-: |
| **IV-01** | Full regression + Cycle 4 test suite | `python -m pytest tests -q --junitxml=...` | `0` failures, `0` errors | **244 passed, 0 failed, 0 errors, 0 skipped** (`6.85 s`, 16 Pydantic deprecation warnings) | **Pass** |
| **IV-02** | Question Pack valid sample + diagnosis slice (Dong) | `scripts/validate_question_pack.py ... valid_pack.json --diagnose law_1:A` | Exit `0` | Exit `0` (`2 accepted`, `fallback_mode: true`) | **Pass** |
| **IV-03** | Question Pack invalid sample rejection (Dong) | `scripts/validate_question_pack.py ... invalid_pack.json` | Exit `1` | Exit `1` (`12 errors, 1 warning`) | **Pass** |
| **IV-04** | Bounded GraphRAG prototype + MMLU summary (Jiang) | `scripts/run_graphrag_prototype.py --demo --json` | Exit `0` | Exit `0` (`17 Q / 85 nodes / 68 edges`, MMLU `7W/3T/2L`) | **Pass** |
| **IV-05** | Clean-start packaging & route probe (Liang) | `ch05_liang_zixuan/cycle4/verify_clean_start.py` | Exit `0` | Exit `0` (`overall_pass: true`, all 10 probed routes HTTP `200`) | **Pass** |
| **IV-06** | User-scenario acceptance trial (Lin) | `ch01_lin_yongtong/cycle4/run_user_trial.py` | Exit `0` | Exit `0` (`US-01`–`US-05` observations saved) | **Pass** |
| **IV-07** | Dynamic quiz flow zero-CDN & contract tests (Xi) | Included in `tests/test_cycle4_dynamic_quiz_flow.py` | `4 passed` | `4 passed` (radar keys match `question_parser.RADAR_DIMENSIONS`) | **Pass** |
| **IV-08** | Binary archive & secret hygiene | Tree scan (`*.zip`, API key patterns) | `0` `.zip` archives; `0` live keys | `0` `.zip` archives; `0` real API keys (4 placeholder `neo4j+s://smartstudy-aura...` UI defaults flagged in `discrepancies_and_risks.md`) | **Pass with note** |

## 2. Cross-member deliverable consistency matrix

| # | Member | Deliverable Location / PR | Verified in this checkout? | Cross-Contract Consistency |
| :-: | :--- | :--- | :---: | :--- |
| 01 | Siqin Dong | `ch05_dong_siqin/cycle4/` (PR #25 merged) | Yes | `RADAR_DIMENSIONS` matches Xi's prototype; note C4-01 & C4-02 open from PR #29. |
| 02 | Hao Jiang | `ch05_jiang_hao/cycle4/` + `graphrag_prototype.py` | Yes | MMLU `7W/3T/2L` matches CSV ground truth; decoupled from live `/api/diagnose`. |
| 03 | Yuxuan Wu | `ch07_wu_yuxuan/cycle4/` | Yes | Integration checklist, PR reviews (#24–#29), weekly summaries, Project Update 3 evidence aligned with 244-test count. |
| 04 | Yusai Xi | `ch05_xi_yusai/cycle4/` | Yes | Zero external CDN; explicit loading/empty/error/fallback states; shares 5 radar keys with Dong. |
| 05 | Mingjie Yang | Remote **PR #29** (`xin-pr/29`, unmerged) | Inspected via git ref | Adds 30 cases (`26 passed, 4 strict xfail`) uncovering C4-01 (invalid UTF-8) & C4-02 (lossy export); pending merge into `master`. |
| 06 | Weixin Xie | Remote **PR #28** (`xin-pr/28`, unmerged) | Inspected via git ref | Adds Nov 9 & Nov 15 traceability/review logs (12 findings); pending merge into `master`. |
| 07 | Sijian Wang | `ch04_wang_sijian/cycle4/` | Yes | Diagrams reflect only implemented 9 routes + CLI slices; no stale `/api/answer` or `server.py`. |
| 08 | Zixuan Liang | `ch05_liang_zixuan/cycle4/` | Yes | Clean-start script passes offline; honestly discloses main SPA ECharts CDN gap. |
| 09 | Yongtong Lin | `ch01_lin_yongtong/cycle4/` | Yes | 5 scenarios + trial evidence; honestly flags Chinese backend text and `session_telemetry` label. |
| 10 | Wenxi Luo | `ch08_luo_wenxi/cycle4/` | Yes | Independent rerun & discrepancy log completed; oral understanding checkpoint pending. |

## 3. Course QA Principles Applied (Week 8–11)

- **Independent QA separation (Week 11 Practical 12)**: Verification is executed independently of feature authoring (`run_verification.py`) with external LLM keys stripped, ensuring schedule pressure does not suppress open discrepancies (`DR-01`–`DR-09`).
- **Validation vs. defect testing & incremental regression (`Regression testing.pdf`, Lectures 10–11)**: Combining the `244` passing regression checks (`pytest_full.xml`) with PR #29's `4` strict `xfail` defect cases ensures both existing behaviour preservation and honest visibility of edge failures (`C4-01`, `C4-02`).
- **Product vs. process standards & metrics caveat (Week 11 Activity)**: Automated suites enforce **product standards** (schema codes, zero 500s, zero `.zip` files), while `NEEDS REVIEW` vs. `UNDERSTOOD` enforces **process standards**. Consistent with Week 11 guidance, `244 passed` indicates healthy baseline coverage rather than proving the absence of defects.
