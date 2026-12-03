# Acceptance Criteria — Cycle 4 PoC Slice

**Owner:** Yongtong Lin (50106038) · **Date:** 23 November 2026

| Scenario | Criterion ID | Testable Acceptance Criterion | Observed Status | Evidence / Gap Note |
| :---: | :---: | :--- | :---: | :--- |
| **US-01** | **AC-U1** | Selecting a wrong distractor returns a named misconception, prerequisite, valid radar dimension (`RADAR_DIMENSIONS`), and Socratic guidance; selecting the correct option returns `is_correct: true`. | **Met (with language caveat)** | Verified on `law_1:A` & `law_1:B`. Caveat: backend `seed_questions.py` trap text is primarily Chinese; English-only readers need the English UI copy or translated packs. |
| **US-02** | **AC-U2** | Filtering an unknown subject returns HTTP `200 []` and zero-attempt empty summary without HTTP `500`, and the Cycle 4 prototype exposes a one-click reset control. | **Partially Met** | Unknown subject returns `[]` and `attempt_count: 0`, and `#btn-empty-reset` exists. Gap: known subjects on `/api/reports/summary` still return static demo numbers labelled `"session_telemetry"`. |
| **US-03** | **AC-U3** | Valid pack exits `0` and accepts all items; broken pack exits `1` and prints every error with a stable code and JSON path in one run. | **Met** | Verified: `valid_pack.json` -> exit `0` (`2` accepted); `invalid_pack.json` -> exit `1` (`12` errors, `1` warning with paths like `questions[0].subject`). |
| **US-04** | **AC-U4** | Without `QWEN_API_KEY`, `/api/health/llm` explains the fallback state in plain English, `/api/diagnose` sets `fallback_mode: true`, and UI error/empty states offer explicit retry/fallback buttons. | **Partially Met** | Met for backend APIs and the zero-CDN Cycle 4 prototype; unmet for uncached offline browser loads of the main `frontend/index.html` due to the external ECharts CDN script. |
| **US-05** | **AC-U5** | Running the GraphRAG demo prints both baseline-vs-graph evidence deltas and explicit non-helpful cases (out-of-domain miss + negative MMLU subjects). | **Met** | Verified: `3` helpful comparisons, `2` explicit `evidence_found: false` misses, and negative MMLU rows (`High School Physics -1.32 pp`, `High School Us History -1.00 pp`). |

## Methodological Basis (Week 8 Practical 9 & Lecture 11)

- **Requirements-based & scenario testing**: Each criterion (`AC-U1`–`AC-U5`) maps one concrete user scenario (`US-01`–`US-05`) directly to observable inputs, expected outputs, and failure/empty states rather than vague usability claims.
- **Alpha / internal acceptance boundary (Lecture 11)**: These checks correspond to internal alpha-style acceptance trials run by team members against the local service (`run_user_trial.py`); external student Beta/acceptance trials remain outside this Cycle 4 scope and are logged honestly as a limitation.
