# Quiz Content & Mastery Dashboard Contract Alignment

**Owners:** Yusai Xi (50105989) & Siqin Dong (50106060) · **Date:** 23 November 2026

This note closes the coordination item recorded in `reports/final_report/ch05_dong_siqin/cycle4/README.md` (§5) regarding how Question Pack v1.0 (`contract.md`) connects to the quiz flow and mastery dashboard UI.

## Agreed boundaries

1. **Authoring pack stays content-focused**: Question Pack JSON (`schema_version: "1.0"`) carries pedagogical fields (`id`, `subject`, `stem`, `options`, `traps`, `explanation`, optional `graph` and `socratic_prompt`). UI chrome labels, theme tokens, loading/empty/error copy, and bilingual interface strings stay in the frontend layer rather than bloating content packs.
2. **Shared case-sensitive radar vocabulary**: Both the parser validator (`backend/app/services/question_parser.py`, `RADAR_DIMENSIONS`) and the dynamic quiz prototype (`prototype/dynamic_quiz_flow.js`, `RADAR_DIMENSIONS`) enforce the exact five keys:
   `recall`, `boundary`, `trapDefense`, `synthesis`, `precision`.
   This alignment is locked by `tests/test_cycle4_dynamic_quiz_flow.py::test_prototype_radar_vocabulary_matches_question_parser_contract`.
3. **Honest session-scoped dashboard rule**: Because `GET /api/reports/summary` and `GET /api/reports/trend` currently return fixed backend demonstration baselines for known subjects, the UI clearly labels live radar updates as client-side, session-scoped deltas (`+4/+5/+3` on correct, `-6/-4` on wrong, clamped `[30, 100]`) rather than persistent multi-session analytics.
4. **Open follow-up**: Reconciling the legacy client-side ID spelling (`stat_1` in `frontend/app.js` vs. `prob_stat_1` in `backend/app/data/seed_questions.py`) and wiring a validated pack import endpoint remain post-Cycle 4 integration items.
