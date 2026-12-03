# Cycle 4 Integration Checklist

**Owner:** Yuxuan Wu (50106070) · **Updated:** 23 November 2026  
**Target Branch:** `xin-315/my-first-github` (`master`)

## 1. Per-member integration tracker

| # | Member | Responsibility | Artefact / PR | Automated Check | Understanding Status |
| :-: | :--- | :--- | :--- | :--- | :-: |
| 01 | Siqin Dong (`50106060`) | Question-pack parser & validation gate | PR #25 (**Merged** in `master`) + `ch05_dong_siqin/cycle4/` | 49 tests pass; CLI valid=0, invalid=1 | `NEEDS REVIEW` (demo pending) |
| 02 | Hao Jiang (`50106065`) | Bounded GraphRAG prototype & baseline comparison | `backend/app/services/graphrag_prototype.py`, `scripts/run_graphrag_prototype.py`, `tests/test_graphrag_prototype.py`, `ch05_jiang_hao/cycle4/` | 8 tests pass; CLI `--demo` exits 0 | `NEEDS REVIEW` |
| 03 | Yuxuan Wu (`50106070`) | Scope, integration, PR reviews, weekly status, decision/risk log | `ch07_wu_yuxuan/cycle4/` | Cross-checked against `run_verification.py` | `NEEDS REVIEW` |
| 04 | Yusai Xi (`50105989`) | Dynamic quiz flow prototype (loading/empty/error/fallback) | `ch05_xi_yusai/cycle4/prototype/`, `tests/test_cycle4_dynamic_quiz_flow.py` | 4 tests pass; zero CDN; shared 5 radar keys | `NEEDS REVIEW` |
| 05 | Mingjie Yang (`50106061`) | Backend & integration failure tests | **PR #29** (`xin-pr/29`, open — ready to merge) | 26 pass + 4 strict xfail (C4-01, C4-02) | `NEEDS REVIEW` |
| 06 | Weixin Xie (`50106034`) | Traceability update, evaluation procedure & review log | **PR #28** (`xin-pr/28`, open — ready to merge) | 232 baseline pass + 68 option checks | `NEEDS REVIEW` |
| 07 | Sijian Wang (`50106045`) | Architecture/data-flow review & implemented-only diagrams | `ch04_wang_sijian/cycle4/` (`.mmd` + `.svg` + walkthrough) | Verified against 9 routes & CLI modules | `NEEDS REVIEW` |
| 08 | Zixuan Liang (`50106037`) | Clean-start run-through, dependency notes & offline fallback | `ch05_liang_zixuan/cycle4/verify_clean_start.py` | `overall_pass: true`; 0 `.zip` in tree | `NEEDS REVIEW` |
| 09 | Yongtong Lin (`50106038`) | User scenarios, acceptance criteria & trial evidence | `ch01_lin_yongtong/cycle4/run_user_trial.py` | All 5 scenarios executed (`US-01`–`US-05`) | `NEEDS REVIEW` |
| 10 | Wenxi Luo (`50106012`) | Independent verification & discrepancy/risk register | `ch08_luo_wenxi/cycle4/run_verification.py` | **244 passed, 0 failed** (`6.85 s`) | `NEEDS REVIEW` |
| — | Zijian Zhang (`50106035`) | Cycle 3 Ch2 owner (`T4-Ch2` reconciled on local `main`) | No Cycle 4 row in master table — confirm with supervisor | Ch2 directory audited (`0` contradictions) | Supervisor check open |

## 2. Integration merge sequence and gates before 30 November

- [x] Security purge completed (`e9ae9b0`): hardcoded keys removed and `*.zip` blocked in `.gitignore`.
- [x] PRs #24, #25, #26, #27 merged into `master` (6 November 2026) and task packs published (`5687727`).
- [x] Remaining seven Cycle 4 technical slices and documentation packages built and verified offline (`244 passed, 0 failed`, all 5 CLI checks passing).
- [ ] **Merge PR #28 (Weixin Xie)** into `master` on GitHub (zero code conflicts expected; check `reports/cycle4_task_packs/06-weixin-xie-ch03_xie_weixin.md`).
- [ ] **Merge PR #29 (Mingjie Yang)** into `master` on GitHub, then rerun `python -m pytest tests -q` (expected `270 passed, 4 strict xfailed` until C4-01 & C4-02 are resolved).
- [ ] **Owner review & PR submission**: Have each member review their `cycle4/` deliverables and submit/confirm under their own GitHub account.
- [ ] **Oral Understanding Checkpoints (by 30 November)**: Conduct short English live walkthroughs with all members and update verified statuses from `NEEDS REVIEW` to `UNDERSTOOD`.
- [ ] **Supervisor confirmation**: Confirm Cycle 4 ownership status for Zijian Zhang (`50106035`) and decide whether C4-01/C4-02 and main-SPA ECharts local bundling should land before 30 November.
