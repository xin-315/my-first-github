# English User Scenarios — Cycle 4 PoC Slice

**Owner:** Yongtong Lin (50106038) · **Date:** 23 November 2026

All five scenarios below stay within the bounded Cycle 4 Proof-of-Concept scope and avoid unverified claims about external user surveys.

## US-01: Independent learner diagnoses a distractor misconception
- **Actor:** Undergraduate student revising a rule-dense course (e.g., Civil Law).
- **Goal:** Understand *why* a chosen wrong option is incorrect and what prerequisite concept to review next.
- **Flow:** The student filters questions to `law` (`GET /api/quiz?subject=law`), reads `law_1`, submits wrong option `A` (`POST /api/diagnose`), inspects the named misconception (`trap_title`), prerequisite (`prerequisite`), radar dimension (`radar_dimension`), and Socratic prompt, then verifies how a correct submission (`B`) differs.

## US-02: Learner filters an unsupported discipline and sees a safe empty state
- **Actor:** Undergraduate student searching for a subject not yet curated (e.g., `archaeology`).
- **Goal:** Receive a clear empty-state message without a crash or misleading fake attempt count, and recover back to available subjects in one click.
- **Flow:** The student queries `GET /api/quiz?subject=archaeology` (returns `[]`) and `GET /api/reports/summary?subject=archaeology` (returns `attempt_count: 0`, `data_source: "session_telemetry (empty)"`), then resets the filter to `All subjects` in the dynamic quiz prototype.

## US-03: Content author validates a new JSON question pack before integration
- **Actor:** Teaching assistant or team content author preparing a new question file.
- **Goal:** Catch missing traps, wrong option counts, or invalid radar dimension names *before* shipping the file to learners.
- **Flow:** The author runs `scripts/validate_question_pack.py` against `valid_pack.json` (accepted, exit `0`) and `invalid_pack.json` (rejected, exit `1`, listing all 12 errors and 1 warning with exact JSON paths in one pass).

## US-04: Learner studies offline and understands degraded/error states
- **Actor:** Student revising on a laptop with no `QWEN_API_KEY` or unreliable Wi-Fi.
- **Goal:** Know plainly whether live LLM guidance is active or offline fallback is being used, and recover from fetch errors without losing control of the interface.
- **Flow:** The user or marker checks `GET /api/health/llm` (`ok: false`, `kind: "no_key"`, actionable English suggestion) and exercises the `loading`, `error`, and `offline-fallback` recovery buttons in `dynamic_quiz_flow.html`.

## US-05: Reviewer inspects when GraphRAG evidence helps and when it does not
- **Actor:** Course examiner or technical reviewer evaluating the GraphRAG claim.
- **Goal:** See side-by-side how retrieved graph triples change a diagnostic response on supported items, and confirm that out-of-domain queries and negative MMLU subjects are disclosed rather than hidden.
- **Flow:** The reviewer runs `scripts/run_graphrag_prototype.py --demo` and inspects both helpful triples (`law_1:A`, `cs_2:B`, `econ_1:A`) and non-helpful cases (`evidence_found: false`, `High School Physics -1.32 pp`, `High School Us History -1.00 pp`).
