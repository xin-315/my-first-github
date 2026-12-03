# Understanding Checkpoint Notes — Coordination, Integration & Risk Management

**Owner:** Yuxuan Wu (50106070) · **Status:** `NEEDS REVIEW` (final walkthrough with supervisor/team pending)

## 1. What problem does this coordination work address?
Cycle 3 revealed branch drift, stale report numbers, and uneven PR visibility. In Cycle 4, my responsibility is to keep `master` as the single source of truth, break work into small verifiable slices, review incoming PRs (#24–#29), maintain a decision/risk register, and assemble accurate Project Update 3 evidence without overclaiming completion.

## 2. How does the integration workflow work?
Each member has a dedicated task pack under `reports/cycle4_task_packs/` linked to their `reports/final_report/<member>/cycle4/` folder. Technical slices are checked via automated `pytest` tests (`244 passed, 0 failed`), clean-start probes (`verify_clean_start.py`), and Wenxi Luo's independent `run_verification.py` runner before merging.

## 3. Why keep understanding statuses at `NEEDS REVIEW` instead of marking everything `UNDERSTOOD`?
Cycle 4 Working Rule 6 explicitly states that a task is not complete until its owner can explain the change and demonstrate the test or workflow independently in English. Marking packages `NEEDS REVIEW` is accurate until each member completes their live walkthrough before 30 November.

## 4. What does the current evidence prove and not prove?
It proves that all implemented Cycle 4 slices (parser gate, bounded GraphRAG prototype, zero-CDN 5-state quiz prototype, architecture diagrams, clean-start verification, user-scenario trial, and independent verification) run cleanly offline (`244 passed`) and that PR #28 and PR #29 have been reviewed. It does **not** prove that PR #28/#29 are merged on GitHub yet, nor that every member has passed their oral walkthrough.

## 5. Top open risk before 30 November
Merging PR #28, PR #29, and the Week 3 slices cleanly into `master` while ensuring all members personally review and rehearse their English explanations ahead of the final demonstration.
