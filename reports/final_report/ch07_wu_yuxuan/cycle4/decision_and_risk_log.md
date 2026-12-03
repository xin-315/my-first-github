# Cycle 4 Decision and Risk Log

**Owner:** Yuxuan Wu (50106070) · **Updated:** 23 November 2026

## 1. Key Cycle 4 Decisions

| ID | Date | Decision | Rationale | Consequence / Trade-Off |
| :-: | :--- | :--- | :--- | :--- |
| **D-01** | 2026-11-03 | Keep `master` as the single source of truth (`submit-in-this-branch` synced via PRs only) and enforce English-only Cycle 4 deliverables. | Avoided Cycle 3 branch drift between `develop`, `master`, and `submit-in-this-branch`. | All work enters via reviewable PRs into `master`. |
| **D-02** | 2026-11-06 | Keep the Question Pack parser (`question_parser.py`) as an offline CLI/service slice with `DiagnosticService(quiz_repo=...)` injection rather than adding an unauthenticated HTTP upload route. | Prevents unauthenticated content mutation under `AD-6`/`AD-7` while demonstrating the full parse-to-diagnose slice. | Production upload endpoint deferred until real auth and persistence exist. |
| **D-03** | 2026-11-23 | Keep the Cycle 4 GraphRAG prototype (`graphrag_prototype.py`) offline over the bounded 17-question / 85-node / 68-edge graph and decoupled from live `POST /api/diagnose`. | Guarantees zero-credential offline reproducibility and avoids unpruned neighbour noise observed on `High School Physics` (`-1.32 pp`) and `High School Us History` (`-1.00 pp`). | Live web diagnosis remains curated table lookup (`AD-4`). |
| **D-04** | 2026-11-23 | Prototype the 5-state dynamic quiz flow (`loading`, `empty`, `error`, `ready`, `offline-fallback`) as a standalone zero-CDN HTML/JS module rather than rewriting `frontend/app.js` in place. | Keeps changes small and reviewable, avoids breaking existing DOM tests, and proves zero-CDN operation immediately. | Main `frontend/index.html` still retains the ECharts CDN script until bundled locally. |
| **D-05** | 2026-11-23 | Mark understanding status honestly as `NEEDS REVIEW` on all packages prepared before individual live oral walkthroughs. | Complies strictly with Working Rule 4 & Rule 6: no task is marked `UNDERSTOOD` until the owner demonstrates and explains it in English. | Requires scheduled oral walkthroughs before 30 November sign-off. |

## 2. Active Risk Register

| Risk ID | Severity | Risk Description | Linked Evidence | Mitigation & Owner |
| :-: | :-: | :--- | :--- | :--- |
| **RK-01** | **High** | **Unmerged PRs (#28, #29) and pending Week 3 branch integration** could cause last-minute merge conflicts before 30 November. | `pr_review_log.md`, `DR-01` | Merge #28 and #29 first on GitHub, rebase Week 3 branch on `master`, and rerun `run_verification.py`. (**Yuxuan Wu**) |
| **RK-02** | **High** | **Individual Understanding Checkpoints (`UNDERSTOOD`) incomplete**: supervisor viva may fail any member who cannot explain their code/evidence independently. | `cycle4_task_assignment_2026-11-03.md` §5, `DR-02` | Hold mandatory 5-minute English dry-run per member using each folder's `viva_cycle4.md` before 29 November. (**All members**) |
| **RK-03** | **Medium** | **Parser edge defects C4-01 (invalid UTF-8 -> exit 2) and C4-02 (lossy export of `graph`/`socratic_prompt`)** flagged as strict `xfail` in PR #29. | PR #29 `results.md`, `DR-03` | Patch `UnicodeError` handling in `question_parser.py` and confirm export schema decision with Siqin Dong & Mingjie Yang. |
| **RK-04** | **Medium** | **Air-gapped browser gap in main SPA** (`frontend/index.html` line 45 loads ECharts from `fastly.jsdelivr.net`). | `verify_clean_start.py`, `DR-04` | Vendor `echarts.min.js` locally in `frontend/vendor/` before final demo, or demonstrate air-gapped UI via `dynamic_quiz_flow.html`. (**Yusai Xi & Zixuan Liang**) |
| **RK-05** | **Medium** | **Public `/api/quiz` exposes answer/trap fields and `/api/reports/summary` labels static demo data as `session_telemetry`**. | PR #28 `review_log.md`, `trial_evidence.md`, `DR-05`, `DR-06` | Document clearly in Project Update 3; schedule a separate public response schema (`QuizPublicItem`) and `demo_baseline` relabelling for next sprint. (**Hao Jiang**) |
| **RK-06** | **Low** | **Cycle 4 ownership ambiguity for Zijian Zhang (`50106035`)** (not listed in the 10-row Cycle 4 master table). | `reports/cycle4_task_packs/README.md`, `DR-09` | Raise explicitly with Dr. Mumtaz in Project Update 3; Cycle 3 Ch2 (`T4-Ch2`) already reconciled separately. (**Yuxuan Wu**) |

## 3. Software Evolution & Configuration Governance (Lectures 12 & 14)

- **Maintenance classification (Lecture 12)**: Remaining Cycle 4 work separates clearly into **fault repair** (`C4-01` UTF-8 handling in `question_parser.py`, `C4-02` export completeness), **environmental adaptation** (local `echarts.min.js` vendoring in `frontend/` for air-gapped browsers), and **functionality/contract refactoring** (`QuizPublicItem` DTO split and `demo_baseline` relabelling).
- **Distributed CM & change impact analysis (Lecture 14)**: `master` serves as the single authoritative baseline (`5687727`), changes arrive only via scoped PR branches (#24–#29 and Week 3 slices), and every change request is assessed against regression impact (`run_verification.py`) before release reproduction.
