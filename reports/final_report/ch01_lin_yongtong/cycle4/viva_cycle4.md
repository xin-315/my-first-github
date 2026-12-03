# Understanding Checkpoint Notes — User Needs & Acceptance Review

**Owner:** Yongtong Lin (50106038) · **Status:** `NEEDS REVIEW` (owner must explain and demonstrate live in English before changing to `UNDERSTOOD`)

## 1. What problem does this review address?
Technical tests can pass while user-facing behaviour remains confusing or misleading. This review defines five concrete English user scenarios (`US-01`–`US-05`), attaches testable acceptance criteria (`AC-U1`–`AC-U5`), and records what actually happens when trying the implemented flows.

## 2. How was the implemented flow tried?
`run_user_trial.py` exercises `/api/quiz`, `/api/diagnose`, `/api/reports/summary`, `/api/health/llm`, `validate_question_pack.py`, `dynamic_quiz_flow.html`, and `run_graphrag_prototype.py`, capturing raw outputs in `evidence/trial_observations.json` so every claim in `trial_evidence.md` is reproducible.

## 3. Why separate `Met` from `Partially Met` criteria?
Marking every scenario `Met` would hide genuine user-facing gaps—specifically Chinese-only backend seed text for English API inspection, static demo summary values labelled `session_telemetry`, and the external ECharts CDN script in `frontend/index.html`. Recording them openly aligns with Cycle 4 Rule 3.

## 4. What does the trial demonstrate and not demonstrate?
It demonstrates that all five Cycle 4 user flows execute cleanly offline without crashes and that authoring errors and missing-key fallbacks are clearly explained. It does **not** demonstrate external student usability testing or learning-gain measurement.

## 5. One unresolved user-experience question
Should `seed_questions.py` add full English fields (`stem_en`, `trap_title_en`, `prereq_en`) or should English demonstration runs load a separate validated English Question Pack via `question_parser.py`?
