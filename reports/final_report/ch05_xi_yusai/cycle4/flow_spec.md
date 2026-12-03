# Dynamic Quiz User Flow Specification (Cycle 4)

**Owner:** Yusai Xi (50105989) · **Date:** 23 November 2026

## 1. Problem statement

The main Cycle 3 SPA (`frontend/app.js`) focused on the happy path of selecting a bundled question and rendering a diagnosis card. It did not isolate explicit UI states for slow fetches (`loading`), zero-result subject filters (`empty`), or failed HTTP calls (`error`), and `frontend/index.html` still loads ECharts from an external CDN. This Cycle 4 specification and scoped prototype defines a deterministic state machine for the dynamic quiz flow with explicit recovery actions and zero external CDN assets.

## 2. Finite state model

| State | Trigger | Visible UI elements | Control guards & recovery actions |
| :--- | :--- | :--- | :--- |
| **`loading`** | Subject changed or `Load from API / Local Pack` clicked | `#state-loading` skeleton placeholder; `aria-busy="true"`; `#state-indicator` badge | Submission controls hidden/locked so duplicate requests cannot fire during fetch. |
| **`empty`** | `GET /api/quiz?subject=...` returns `[]` (e.g. `unknown_dept`) | `#state-empty` warning banner explaining zero results and confirming zero attempts recorded | `#btn-empty-reset` resets subject filter to `all` and returns to `ready`. |
| **`error`** | Network outage, timeout, or non-2xx HTTP status | `#state-error` `role="alert"` banner showing the specific failure reason | `#btn-error-retry` retries the request; `#btn-error-fallback` switches cleanly to the local curated sample. |
| **`ready`** | Non-empty question array loaded | `#state-ready` stem, 4 option buttons (`A`–`D`), submit button, next button | Submit button stays disabled until one option is selected (`aria-pressed="true"`), then locks after submission to prevent double counting. |
| **`offline-fallback`** | `fallback_mode: true` returned by `/api/diagnose` or prototype opened via `file://` | `#fallback-banner` badge visible alongside diagnosis drawer | Informs the student transparently that curated local diagnosis is active rather than cloud LLM guidance. |

## 3. State transition sequence

1. **Initial load** → `ready` (local curated sample) or `loading` → `ready` when querying `/api/quiz`.
2. **`ready` (select option)** → enables `#btn-submit`; no attempt is counted before clicking submit.
3. **`ready` (submit answer)** → calls `POST /api/diagnose` when served over HTTP, or local curated lookup when offline/on network failure → renders `#diagnosis-drawer` and updates the session-scoped 5-dimension preview (`recall`, `boundary`, `trapDefense`, `synthesis`, `precision`).
4. **`loading` → `empty`** → user clicks **Reset to All Subjects** → `ready`.
5. **`loading` → `error`** → user clicks **Retry Request** (`loading`) or **Switch to Local Curated Sample** (`ready` with `fallback-banner` shown).
