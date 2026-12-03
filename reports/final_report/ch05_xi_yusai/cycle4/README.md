# Cycle 4 — Dynamic Quiz User Flow Prototype

**Owner:** Yusai Xi (50105989) · **Cycle:** 4 (3–30 November 2026) · **Date:** 23 November 2026  
**Task status:** `IN PROGRESS` · **Understanding checkpoint:** `NEEDS REVIEW` (owner oral explanation and live demonstration pending)

This directory holds the Cycle 4 deliverables for *"Specify and prototype the dynamic-quiz user flow, including loading, error, and empty states."*

## 1. Deliverables

| Required evidence | Location | Status |
| :--- | :--- | :--- |
| Interactive scoped prototype (zero CDN, offline runnable) | [`prototype/dynamic_quiz_flow.html`](prototype/dynamic_quiz_flow.html) & [`prototype/dynamic_quiz_flow.js`](prototype/dynamic_quiz_flow.js) | Done |
| User-flow specification & state transitions | [`flow_spec.md`](flow_spec.md) | Done |
| UI decisions and accessibility rationale | [`ui_decisions.md`](ui_decisions.md) | Done |
| Automated & manual acceptance checks | [`acceptance_checks.md`](acceptance_checks.md) & `tests/test_cycle4_dynamic_quiz_flow.py` (4 tests) | Done (4 passed) |
| Coordination with Siqin Dong on shared quiz/radar contract | [`dashboard_contract_alignment.md`](dashboard_contract_alignment.md) | Done |
| Understanding checkpoint preparation | [`viva_cycle4.md`](viva_cycle4.md) | Done (`NEEDS REVIEW`) |

## 2. How to demonstrate

```powershell
# 1. Run automated acceptance checks for prototype DOM, contract alignment, and backend states
python -m pytest tests/test_cycle4_dynamic_quiz_flow.py -v

# 2. Open the interactive prototype directly in any browser (zero external CDN requests)
start reports/final_report/ch05_xi_yusai/cycle4/prototype/dynamic_quiz_flow.html
```

Use the control bar at the top of the prototype to inspect `ready`, `loading`, `empty`, `error`, and `offline-fallback` states live, or serve the repository locally via FastAPI to call `/api/quiz` and `/api/diagnose`.
