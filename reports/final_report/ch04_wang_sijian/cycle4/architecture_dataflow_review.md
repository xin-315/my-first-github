# Architecture and Data-Flow Review — Cycle 4

**Owner:** Sijian Wang (50106045) · **Date:** 23 November 2026

## 1. Summary of implemented Cycle 4 architectural changes

Compared against the Cycle 3 modular monolith baseline (`backend/app/main.py` serving 9 REST endpoints and static `frontend/`), Cycle 4 added three concrete, bounded engineering slices without altering the single-process offline runtime (`AD-1`, `AD-3`):

1. **Question pack ingestion gate (PR #25 — Siqin Dong)**
   - Added `backend/app/services/question_parser.py` (643 lines) and CLI `scripts/validate_question_pack.py`.
   - Added optional dependency injection `DiagnosticService(quiz_repo: Optional[QuizService] = None)` in `backend/app/services/diagnostic_service.py` so a parsed JSON question pack can be diagnosed end-to-end without mutating the process-wide `SEED_QUESTIONS` singleton.
   - **Important boundary**: The parser runs via Python import and CLI (`scripts/validate_question_pack.py --diagnose`). There is **no** production HTTP upload endpoint (`POST /api/quiz/upload` does not exist).
2. **Bounded offline GraphRAG retrieval prototype (Cycle 4 — Hao Jiang)**
   - Added `backend/app/services/graphrag_prototype.py` and CLI `scripts/run_graphrag_prototype.py`.
   - Indexes the embedded `GraphData` subgraphs of `SEED_QUESTIONS` (17 questions, 9 subjects, 85 nodes, 68 directed edges) in memory for bounded 1-hop / 2-hop retrieval and parses `graphrag（终）/final_systematic_report.csv` deterministically.
   - **Important boundary**: Kept decoupled from `POST /api/diagnose` (`AD-4`, `AD-5`) because unpruned retrieval degraded MMLU accuracy on `High School Physics` (`-1.32 pp`) and `High School Us History` (`-1.00 pp`).
3. **Scoped zero-CDN dynamic quiz flow prototype (Cycle 4 — Yusai Xi)**
   - Added standalone `reports/final_report/ch05_xi_yusai/cycle4/prototype/dynamic_quiz_flow.html` + `.js` demonstrating `ready`, `loading`, `empty`, `error`, and `offline-fallback` states against `/api/quiz` and `/api/diagnose` using the shared `RADAR_DIMENSIONS` contract (`recall`, `boundary`, `trapDefense`, `synthesis`, `precision`).
   - **Important boundary**: The main SPA (`frontend/index.html`) still references ECharts over CDN (`fastly.jsdelivr.net`), which remains an open offline gap documented in Chapter 6.

## 2. Diagram audit findings (what was corrected from Cycle 3)

Inspecting the earlier Cycle 3 figures under `reports/final_report/ch04_wang_sijian/figures/` confirmed three stale elements that must not be repeated in Cycle 4:

- `figures/fig_seq_diagnose.svg` still depicted non-existent `POST /api/answer`, `server.py`, and `questions.json` instead of `POST /api/diagnose`, `backend/app/routers/diagnose.py`, and `backend/app/data/seed_questions.py`.
- `figures/fig4_1_four_layer_architecture.svg` and `fig_context_model.svg` still displayed the superseded `12 items / 36 traps / 657 lines` bank scale rather than the shipped `17 questions / 9 subjects / 51 traps / 932 lines` (`seed_questions.py` on `master`).
- None of the Cycle 3 diagrams showed `GET /api/health/llm`, `question_parser.py`, `DiagnosticService(quiz_repo=...)`, or the bounded offline `graphrag_prototype.py` module.

Rather than overwriting historical Cycle 3 artefacts without review, the two updated diagram sources under `cycle4/diagrams/` document the exact implemented Cycle 4 system cleanly.

## 3. Data-flow invariants verified in code

- **Single runtime HTTP surface (9 routes)**: `GET /api/health`, `GET /api/health/llm`, `GET /api/quiz`, `POST /api/diagnose`, `GET /api/reports/summary`, `GET /api/reports/trend`, `GET /api/auth/demo-users`, `POST /api/auth/login`, `POST /api/auth/register`.
- **No unhandled 500 path in diagnosis**: `DiagnosticService.diagnose_answer()` catches unknown question IDs and external LLM errors, returning HTTP `200` with `fallback_mode=True`.
- **Dual-path separation**: Offline CLI/prototype slices (`validate_question_pack.py`, `run_graphrag_prototype.py`) reuse domain models (`QuizItem`, `QuizService`, `DiagnosticService`) without weakening the offline-first FastAPI server.
- **Unresolved architectural debts carried forward**:
  1. `GET /api/quiz` serialises answer keys and traps to the browser (`backend/app/models/quiz.py`).
  2. `GET /api/reports/summary` and `/trend` return fixed demonstration baselines for known subjects (`backend/app/services/report_service.py`), while live radar updates remain client-side and session-scoped (`R04` partial).
  3. `frontend/app.js` uses `stat_1` whereas `seed_questions.py` uses `prob_stat_1`.
  4. `CORSMiddleware` still uses `allow_origins=["*"]` (`AD-6`) and `auth_service.py` remains demo-only (`AD-7`).

## 4. Alignment with JC2001 Week 10–13 Software Engineering Principles

- **Layered architecture & design patterns (Week 13 Review)**: `backend/app/` enforces a strict layered split (`routers` -> `services` -> `models`/`data`). `CamelModel` (`backend/app/models/common.py`) acts as an **Adapter** unifying Python `snake_case` and JS `camelCase` contracts, while `DiagnosticService` applies a **Strategy/Façade fallback** switching cleanly between optional DashScope Qwen wording and local curated `TrapDetail` records (`AD-4`).
- **Interface error prevention & sequence-driven testing (Lecture 11)**: Adding `DiagnosticService(quiz_repo=...)` isolates parameter/procedural interfaces (`QuizService` injection) so pack-validation tests exercise `cycle4_diagnose_and_parser_seq.mmd` end-to-end without mutating shared global state.
- **Component/framework reuse and third-party reuse risk (Lecture 15)**: Reusing `FastAPI`, `Pydantic v2`, `QuizItem`, and `QuizService` accelerated Cycle 4 slice delivery, while exposing two concrete reuse risks: `frontend/index.html:45` creates an external CDN dependency on ECharts (`fastly.jsdelivr.net`), and `backend/app/models/auth.py` emits 16 Pydantic v2 `Field(example=...)` deprecation warnings pending migration to `json_schema_extra`.
