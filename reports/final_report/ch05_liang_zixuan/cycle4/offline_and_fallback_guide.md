# Offline Execution and Failure Fallback Guide — Cycle 4

**Owner:** Zixuan Liang (50106037) · **Date:** 23 November 2026

## 1. Failure scenarios and verified fallback behaviour

| Failure / Offline Condition | Component Affected | Observed Behaviour | How to Verify |
| :--- | :--- | :--- | :--- |
| **No `QWEN_API_KEY` configured (default grading mode)** | `POST /api/diagnose` & `GET /api/health/llm` | `GET /api/health/llm` returns HTTP `200` with `ok: false, kind: "no_key"`. `POST /api/diagnose` serves curated `TrapDetail` and `socratic_prompt` from `seed_questions.py` with `fallback_mode: true` (`< 5 ms`). | `python reports/final_report/ch05_liang_zixuan/cycle4/verify_clean_start.py` |
| **Revoked key, rate limit, or DashScope timeout (`> 4.0 s`)** | `DiagnosticService` & `llm_diagnostics.py` | Timeout/HTTP errors are caught and classified (`auth_error`, `rate_limited`, `timeout`, `network_error`); diagnosis degrades cleanly to local curated text with `fallback_mode: true` and zero HTTP `500` responses. | `python -m pytest tests/test_llm_health.py tests/test_diagnose.py -q` |
| **Unknown `question_id` or malformed JSON** | `POST /api/diagnose` | Unknown `question_id` returns HTTP `200` with `trap_id: "trap_fallback"` and `fallback_mode: true`. Malformed JSON returns HTTP `422`. | `python -m pytest tests/test_adversarial_backend.py -q` |
| **Invalid authoring Question Pack** | `scripts/validate_question_pack.py` | Collects all errors in one pass with stable codes and JSON paths, returns exit code `1`, and never mutates `SEED_QUESTIONS`. | `python scripts/validate_question_pack.py reports/final_report/ch05_dong_siqin/cycle4/samples/invalid_pack.json` |
| **GraphRAG concept not in bounded 17-question graph** | `scripts/run_graphrag_prototype.py` | Returns `evidence_found: false` with empty `triples: []` and explicit fallback note instead of fabricating edges. | `python scripts/run_graphrag_prototype.py --query "quantum_mechanics_hamiltonian_eigenvalue"` |
| **Port `8000` already occupied on host** | `uvicorn` startup | Launch on an alternate local port: `uvicorn backend.app.main:app --host 127.0.0.1 --port 8080`. | Manual check |

## 2. Known offline limitation (disclosed honestly)

- **Main SPA ECharts CDN dependency (`frontend/index.html` line 45)**: On a fresh browser with an empty cache and disabled network interfaces, the FastAPI backend (`GET /api/*`) and static HTML/CSS/JS serve cleanly, **but** `<script src="https://fastly.jsdelivr.net/npm/echarts@5.5.1/dist/echarts.min.js"></script>` fails to download, preventing the ECharts radar canvas from rendering in the main console.
- **Cycle 4 mitigation / fallback**:
  1. For Cycle 4 quiz-flow verification in an air-gapped environment, open the zero-CDN prototype at `reports/final_report/ch05_xi_yusai/cycle4/prototype/dynamic_quiz_flow.html`, which renders the five competency dimensions natively with zero external requests.
  2. Before final production packaging, bundle `echarts.min.js` locally under `frontend/vendor/` and remove the remote `<script>` tag.
