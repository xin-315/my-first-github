# Understanding Checkpoint Notes — Independent Integration Verification

**Owner:** Wenxi Luo (50106012) · **Status:** `NEEDS REVIEW` (owner must explain and demonstrate live in English before changing to `UNDERSTOOD`)

## 1. What problem does this verification address?
Individual feature tests confirm that each module works in isolation, but do not prove that all member contributions coexist cleanly, pass together with zero API keys, and match what the team's reports claim. Independent verification closes that gap and surfaces discrepancies before Project Update 3 and final Cycle 4 presentation.

## 2. How does the verification workflow operate?
`run_verification.py` clears external LLM environment variables, runs the entire `pytest` suite (`244 passed, 0 failed`, saved to `evidence/pytest_full.txt` and `evidence/pytest_full.xml`), executes five cross-member CLI checks (valid/invalid pack parser, bounded GraphRAG demo, clean-start probe, and user-trial script), inventories member folders, and runs archive/credential hygiene scans.

## 3. Why log 9 discrepancies (`DR-01`–`DR-09`) when `pytest` passed 244/244?
Green unit tests do not automatically mean there are no risks or contract gaps. Inspecting PR #28, PR #29, and source code revealed unmerged PRs (`DR-01`), pending oral checkpoints (`DR-02`), two real parser edge defects (`DR-03`), the ECharts CDN offline gap (`DR-04`), quiz answer exposure (`DR-05`), misleading `session_telemetry` labels on static demo reports (`DR-06`), and legacy placeholder strings (`DR-07`).

## 4. What does this verification demonstrate and not demonstrate?
It demonstrates that every checked-in test and Cycle 4 CLI tool reproduces offline with zero failures and zero committed `.zip` archives on the current checkout. It does **not** prove merged behaviour after PR #28 and PR #29 are combined on GitHub, nor does it certify that each member has completed their oral understanding check.

## 5. One unresolved risk to resolve next
Merging PR #28 and PR #29 into `master` and deciding whether to fix `C4-01`/`C4-02` before the 30 November verification run.
