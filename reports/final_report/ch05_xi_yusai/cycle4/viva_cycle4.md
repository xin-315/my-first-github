# Understanding Checkpoint Notes — Dynamic Quiz User Flow

**Owner:** Yusai Xi (50105989) · **Status:** `NEEDS REVIEW` (owner must explain and demonstrate live in English before changing to `UNDERSTOOD`)

## 1. What problem does this change address?
In the Cycle 3 prototype, error, loading, and empty states were not isolated with dedicated recovery paths, and the main frontend HTML still relied on an external ECharts CDN. Cycle 4 required a demonstrable dynamic quiz flow that handles `loading`, `empty`, `error`, and `offline-fallback` states explicitly.

## 2. How does the prototype work?
`prototype/dynamic_quiz_flow.html` and `prototype/dynamic_quiz_flow.js` implement a finite state controller (`ready`, `loading`, `empty`, `error`) with `aria-busy` and `role="alert"` landmarks, a double-submission lock on `#btn-submit`, one-click recovery buttons (`Reset to All Subjects`, `Retry Request`, `Switch to Local Curated Sample`), and a session-scoped five-dimension readout aligned with Question Pack Contract v1.0.

## 3. Why a standalone zero-CDN prototype instead of rewriting `frontend/app.js` in place?
`frontend/app.js` is over 2,400 lines long and tightly coupled to existing E2E DOM tests (`tests/test_e2e_frontend.py`). Building a scoped, self-contained prototype keeps the change small and reviewable (Working Rule 2), avoids regressions in the 232-test baseline, and proves that the quiz flow and competency preview run with zero CDN dependencies.

## 4. What do the tests demonstrate, and what do they not demonstrate?
The 4 tests in `tests/test_cycle4_dynamic_quiz_flow.py` prove zero external CDN links in the prototype, presence of all required state containers and recovery controls, exact agreement with `question_parser.RADAR_DIMENSIONS`, and matching backend HTTP responses (`200 []`, `200` list, `422`, and `fallback_mode: true`). They do not prove headless-browser visual layout across mobile viewports or full migration of the main `frontend/index.html` page.

## 5. One limitation or unresolved question
Because backend report endpoints do not persist user attempts across page reloads, radar updates in the prototype reset when the browser tab refreshes; deciding whether to add local SQLite persistence belongs to the next release.
