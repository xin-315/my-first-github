# UI Decisions and Trade-Offs — Dynamic Quiz Flow

**Owner:** Yusai Xi (50105989) · **Date:** 23 November 2026

1. **Explicit recovery action in every non-happy state**: Neither `empty` nor `error` is allowed to end in a dead screen. `empty` provides a single-click reset to all subjects; `error` offers both a retry action and an explicit switch to local curated data.
2. **Double-submission lock on option selection**: `#btn-submit` starts disabled until an option is chosen and locks immediately once submitted. Moving to `#btn-next` resets the lock cleanly, preventing accidental duplicate score updates.
3. **Transparent offline disclosure**: Instead of hiding fallback behaviour, `#fallback-banner` stays visible whenever `fallback_mode` is active, matching `NFR-10` / Cycle 4 Rule 3 honesty requirements.
4. **Zero external CDN dependency in the Cycle 4 prototype**: Unlike `frontend/index.html` (which still references `fastly.jsdelivr.net` for ECharts), `prototype/dynamic_quiz_flow.html` uses native HTML/CSS/ES6 cards to display the five radar dimensions (`recall`, `boundary`, `trapDefense`, `synthesis`, `precision`). This guarantees instant cold loads in air-gapped environments, at the cost of a tabular card readout rather than a polar ECharts polygon.
5. **Accessible status landmarks**: `#quiz-flow-root` sets `aria-live="polite"` and toggles `aria-busy` during `loading`; `#state-error` uses `role="alert"` so assistive technologies announce failures immediately.
6. **Honest session-scope label on the competency preview**: The preview panel explicitly states that scores are client-side and session-scoped (`R04` partial satisfaction), avoiding any false claim of cross-session persistence.
