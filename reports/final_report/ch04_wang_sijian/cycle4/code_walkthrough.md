# Diagram-to-Code Walkthrough — Cycle 4

**Owner:** Sijian Wang (50106045) · **Date:** 23 November 2026

Every component in [`diagrams/cycle4_implemented_dataflow.mmd`](diagrams/cycle4_implemented_dataflow.mmd) and [`diagrams/cycle4_diagnose_and_parser_seq.mmd`](diagrams/cycle4_diagnose_and_parser_seq.mmd) maps to an exact checked-in file and symbol below.

| Diagram Element | Repository File | Verified Symbol / Route | Notes |
| :--- | :--- | :--- | :--- |
| **FastAPI App Factory** | `backend/app/main.py` | `create_app()` (L26–67), `app` | Registers 5 routers under `/api` + `StaticFiles` mount at `/` + wildcard CORS (`AD-6`). |
| **`GET /api/quiz`** | `backend/app/routers/quiz.py` | `get_quiz_questions()` (L13–22) | Accepts `subject` (with alias normalisation) and `limit`; delegates to `quiz_service.get_questions()`. |
| **`POST /api/diagnose`** | `backend/app/routers/diagnose.py` | `diagnose_option_selection()` (L12–19) | Accepts `DiagnoseRequest` (`backend/app/models/diagnose.py`) and calls `await diagnostic_service.diagnose_answer(req)`. |
| **`GET /api/reports/summary` & `/trend`** | `backend/app/routers/reports.py` | `get_report_summary()`, `get_report_trend()` | Delegates to `ReportService` (`backend/app/services/report_service.py`), which returns demo baselines for known subjects and zero/neutral fallbacks for unknown subjects. |
| **`/api/auth/*`** | `backend/app/routers/auth.py` | `get_demo_users()`, `login()`, `register()` | Delegates to `AuthService` (`backend/app/services/auth_service.py`) for demo profile switching (`AD-7`). |
| **`GET /api/health` & `/api/health/llm`** | `backend/app/routers/health.py` | `health_check()`, `llm_health_check()` | Calls `probe_llm_connectivity()` (`backend/app/services/llm_diagnostics.py`), returning masked key diagnostics with zero 5xx throws. |
| **`DiagnosticService` (injected repo)** | `backend/app/services/diagnostic_service.py` | `DiagnosticService.__init__(timeout=4.0, quiz_repo=None)` (L22–30), `diagnose_answer()` (L95–273) | Uses `self._quiz_repo` (defaulting to global `quiz_service`) so CLI packs can be diagnosed in isolation. |
| **`question_parser.py`** | `backend/app/services/question_parser.py` | `parse_question_pack()`, `parse_question_pack_file()`, `KNOWN_SUBJECTS`, `RADAR_DIMENSIONS` | Enforces Contract v1.0 (4 options `A`–`D`, 1 correct, resolvable traps, 5 radar dimensions, graph edge integrity). |
| **Pack Validator CLI** | `scripts/validate_question_pack.py` | `main()` | Validates JSON packs (exit `0`/`1`/`2`) and runs `--diagnose QUESTION_ID:OPTION` via `quiz_repo` injection. |
| **`BoundedGraphRetriever`** | `backend/app/services/graphrag_prototype.py` | `BoundedGraphRetriever.retrieve()`, `compare_baseline_vs_graph()`, `load_mmlu_benchmark_summary()` | Builds an in-memory 85-node / 68-edge graph from `SEED_QUESTIONS` and parses `final_systematic_report.csv`. |
| **GraphRAG Prototype CLI** | `scripts/run_graphrag_prototype.py` | `main()` | Offline CLI for `--demo`, `--query`, `--question/--option`, and `--mmlu-summary`. |
| **Shipped Seed Bank** | `backend/app/data/seed_questions.py` | `SEED_QUESTIONS` (L16–932) | 17 questions, 9 subjects, 68 options, 51 traps, 85 graph nodes, 68 directed edges. |
| **Cycle 4 Dynamic Quiz Prototype** | `reports/final_report/ch05_xi_yusai/cycle4/prototype/` | `dynamic_quiz_flow.html`, `dynamic_quiz_flow.js` | Zero-CDN 5-state UI prototype aligned with `RADAR_DIMENSIONS`. |
| **Main SPA** | `frontend/index.html`, `frontend/app.js`, `frontend/style.css` | `handleSelectOption`, `renderGraph`, `updateRadarCharts` | Still loads ECharts from `fastly.jsdelivr.net` (`index.html` L45) and retains `stat_1` client ID mismatch. |
