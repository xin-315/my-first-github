# Trial Evidence & Peer-Review Response — Cycle 4

**Owner:** Yongtong Lin (50106038) · **Trial Date:** 23 November 2026  
**Raw machine log:** [`evidence/trial_observations.json`](evidence/trial_observations.json)

## 1. Findings from trying the implemented flows (`run_user_trial.py`)

### What is clear and understandable for users
1. **Option-specific feedback (`US-01`)**: Submitting `law_1:A` returns a distinct misconception title, statutory prerequisite, radar dimension (`trapDefense`), and Socratic question rather than a bare "Wrong" label.
2. **Actionable authoring errors (`US-03`)**: Running `validate_question_pack.py` on `invalid_pack.json` reports all 12 errors and 1 warning with exact paths (`questions[0].subject`, `questions[0].explanation`, `questions[0].options`), so a content author can fix every defect in a single edit cycle.
3. **Plain-English offline status (`US-04`)**: `GET /api/health/llm` returns `kind: "no_key"` and the clear suggestion: *"Set QWEN_API_KEY (or DASHSCOPE_API_KEY) in .env, then restart the backend. Until then every diagnosis uses the offline fallback."*
4. **Honest graph boundaries (`US-05`)**: `run_graphrag_prototype.py --demo` states explicitly when no graph nodes match and prints both negative MMLU subjects without hiding them.

### Understandability gaps observed during trial (recorded for follow-up)
1. **Language mismatch in backend curated data (`US-01`)**: Although the Cycle 4 deliverables and dynamic quiz prototype are in English, `backend/app/data/seed_questions.py` stores stems, trap titles, and prerequisites primarily in Simplified Chinese. An English-speaking examiner querying `/api/diagnose` directly sees Chinese trap strings unless an English pack is loaded.
2. **Confusing `data_source` label on known subjects (`US-02`)**: `GET /api/reports/summary?subject=law` returns fixed demonstration numbers while setting `data_source: "session_telemetry"`. Renaming this label to `"demo_baseline"` (matching Xie Weixin's PR #28 review log) would prevent learners from mistaking demo numbers for their own attempt history.
3. **Answer disclosure in `GET /api/quiz`**: Public quiz payloads include `is_correct`, `explanation`, and `traps`, which means answer hiding currently relies on frontend rendering discipline rather than server-side projection.
4. **External ECharts script in `frontend/index.html`**: The main SPA still needs ECharts bundled locally to match the offline clarity already achieved in `dynamic_quiz_flow.html`.

## 2. Response to Chapter 1 peer review (`reports/final_report/reviews/review-ch01-by-50105989.md`)

PR #27 added a 6-point peer review of Chapter 1 by Yusai Xi (`50105989`). Status of each comment in Cycle 4:

1. **Requirement traceability**: Addressed in Cycle 4 via explicit `US-01`–`US-05` to `AC-U1`–`AC-U5` mappings above and alignment with Ch2 `R01`–`R14` and Ch3 `UC-01`–`UC-08`.
2. **Academic citations**: Chapter 1 already contains 10 Harvard references (`Hattie & Timperley 2007`, `VanLehn 2011`, `Roediger & Karpicke 2006`, `Corbett & Anderson 1995`, `Kulik & Fletcher 2016`, `Lewis et al. 2020`, plus competitor sources); remaining cross-chapter target (`≥25`) is met across the assembled report.
3. **Figure caption standardisation**: Noted for the final Cycle 4/report integration pass (`Figure X.X: Description`).
4. **Validation and risk consideration**: Directly addressed by `trial_evidence.md` and the four usability gaps logged above.
5. **Terminology consistency**: Enforced `StudyGraph` and `Five Project Objectives` (zero legacy brand/acronym wording).
6. **Section length balance**: Deferred to the final report assembly edit so Chapter 1 stays aligned with the 40–60 page team budget.
