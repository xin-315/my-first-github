# Pull Request Review Log — Cycle 4

**Coordinator / Reviewer:** Yuxuan Wu (50106070) · **Updated:** 23 November 2026  
**Repository:** `xin-315/my-first-github` (`master`)

## 1. Merged Pull Requests (6 November 2026)

| PR | Author | Branch / Scope | Merge Commit | Review Summary |
| :-: | :--- | :--- | :---: | :--- |
| **#24** | Mingjie Yang (`50106061`) | `report/ch06-yang-mingjie` — Ch6 testing report, Appendix C, user manual, evidence ledgers | `1647a47` | Verified honest requirement crosswalk (marking `R09` offline browser load `Unmet` due to CDN ECharts and `R04`/`R10` `Partial`). Accepted. |
| **#25** | Siqin Dong (`50106060`) | `feature/dongsiqin-question-parser` — Cycle 4 question pack parser, CLI gate, `DiagnosticService(quiz_repo=...)`, 49 tests | `c190161` | Clean vertical slice; all 232 tests pass offline; zero regressions on default `DiagnosticService` behaviour. Accepted; follow-up items C4-01 & C4-02 later raised by PR #29. |
| **#26** | Yusai Xi (`50105989`) | `patch-4` — Ch5.5 outline (`ch05_5_xi_yusai/outline.md`) | `45b2781` | Merged for traceability; canonical folder kept as `ch05_xi_yusai/`. |
| **#27** | Yusai Xi (`50105989`) | `patch-5` — Ch5.5 draft, assets, evidence updates + peer review of Ch1 (`review-ch01-by-50105989.md`) | `cf16faa` | Clean documentation and peer-review addition; Ch1 owner responded in `ch01_lin_yongtong/cycle4/trial_evidence.md`. |

## 2. Open Pull Requests Reviewed (Ready for Merge into `master`)

### PR #28 — Weixin Xie (`50106034`): `docs(cycle4): add Weixin Nov 15 review` (`bf59381`)
- **Files changed**: 28 files (`+3,389 / -7`), centred on `reports/final_report/ch03_xie_weixin/cycle4/` (`traceability_update.md`, `evaluation_procedure.md`, `review_log.md`, `run_review.py`, Nov 9 + Nov 15 evidence runs) plus small link updates in `ch03_xie_weixin/README.md`, `draft.md`, `appendix_B_RTM.md`, `reports/rtm.md`, and `06-weixin-xie-ch03_xie_weixin.md`.
- **Technical review**:
  - Reproduces `232 passed` baseline and checks all 68 option mappings independently.
  - Preserves all 25 inherited FR/NFR rows without silent renumbering and records 12 concrete, evidence-backed findings (including public quiz answer exposure and static `session_telemetry` labels).
  - Dates fixed from 2025 to 2026; zero credentials or unverified claims added.
- **Verdict**: **Approved for merge.** Remaining action after merge: record oral understanding checkpoint once Weixin presents the walkthrough.

### PR #29 — Mingjie Yang (`50106061`): `test(cycle4): add backend integration tests and results` (`98e7bf1`)
- **Files changed**: 19 files (`+739`), adding `tests/test_cycle4_integration.py` (256 lines, 30 test cases) and `reports/final_report/ch06_yang_mingjie/cycle4/` (test plan, matrix, results, clean-checkout evidence, `run_checks.py`, viva notes) plus updating `05-mingjie-yang-ch06_yang_mingjie.md`.
- **Technical review**:
  - Cleanly separates baseline passes (`232`) from new personal tests (`26 passed, 4 strict xfail`) and explains explicitly why strict `xfail` cases must not be counted as passes.
  - Surfaces two real parser edge issues: **C4-01** (invalid UTF-8 bytes raise `UnicodeDecodeError` -> CLI exit 2 instead of coded exit 1) and **C4-02** (pack exporter omits `graph` and `socratic_prompt`).
  - Zero production files mutated; zero credentials added.
- **Verdict**: **Approved for merge.** After merging PR #29 alongside the remaining Cycle 4 slices, rerun the combined test suite and coordinate with Siqin Dong on C4-01 / C4-02.
