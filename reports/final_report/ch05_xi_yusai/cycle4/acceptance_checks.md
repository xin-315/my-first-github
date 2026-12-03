# Acceptance Checks — Dynamic Quiz Flow Prototype

**Owner:** Yusai Xi (50105989) · **Date:** 23 November 2026

| Check ID | Criterion | Verification Method | Result |
| :---: | :--- | :--- | :---: |
| **AC-01** | Prototype opens offline with zero external HTTP/CDN asset requests. | `tests/test_cycle4_dynamic_quiz_flow.py::test_prototype_files_exist_and_have_zero_external_cdn_links` | Pass |
| **AC-02** | `loading`, `empty`, `error`, `ready`, and `offline-fallback` containers plus recovery controls exist in DOM. | `tests/test_cycle4_dynamic_quiz_flow.py::test_prototype_declares_all_required_flow_states_and_recovery_controls` | Pass |
| **AC-03** | Five radar dimension keys match `question_parser.RADAR_DIMENSIONS` exactly (`recall`, `boundary`, `trapDefense`, `synthesis`, `precision`). | `tests/test_cycle4_dynamic_quiz_flow.py::test_prototype_radar_vocabulary_matches_question_parser_contract` | Pass |
| **AC-04** | Backend returns `200 []` for unknown subject (empty), `200` list for `law` (ready), `422` for malformed diagnose payload (error), and `fallback_mode: true` when offline or for unknown IDs. | `tests/test_cycle4_dynamic_quiz_flow.py::test_backend_endpoints_support_empty_error_ready_and_fallback_flow_states` | Pass |
| **AC-05** | Manual browser walkthrough confirms clicking each Simulate button transitions `#state-indicator` cleanly and resets via recovery buttons. | Interactive check of `prototype/dynamic_quiz_flow.html` | Pending owner live demo |

## What these checks do not prove

- Automated tests inspect HTML/JS structure and FastAPI HTTP responses via `TestClient`; they do not execute a headless Chromium browser click trace or screen-reader audit.
- Integrating these explicit states back into the main `frontend/index.html` + `frontend/app.js` console (and replacing the ECharts CDN script with a local vendor file) remains an integration task tracked in Cycle 4 risks.
