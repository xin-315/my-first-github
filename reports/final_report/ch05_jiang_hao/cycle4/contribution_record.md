# Cycle 4 contribution and review record

Assigned owner: Hao Jiang (50106065). Delivery prepared with Codex assistance.

| Date | Change / evidence | Artefact | Status |
|---|---|---|---|
| 9 November 2026 | Recorded problem, bounded scope, affected files, acceptance criteria and existing test failure before implementation | `design_note.md` | Implemented |
| 9 November 2026 | Added 12-node/9-edge corpus, lexical entry points, bounded graph traversal, provenance and paired generation | Backend retrieval models/service/router and graph fixture | Verified locally |
| 9 November 2026 | Added independent browser lab and CLI/evaluation path | `frontend/retrieval.*`, `scripts/evaluate_retrieval.py` | Verified locally |
| 9 November 2026 | Tested representative queries, graph paths, limits, invalid inputs, live success/failures and known lexical errors | `tests/test_retrieval.py`, 43 passed | Verified locally |
| 9 November 2026 | Preserved an existing failure-injection test while correcting its Python 3.9 mock target resolution | `tests/test_adversarial_backend.py` | Full suite: 275 passed |
| 9 November 2026 | Recorded baseline comparisons, failures, desktop/mobile behaviour and source fingerprints | `evidence/` | Reproducible local evidence |
| 9 November 2026 | Responded to owner usability feedback with authored bilingual lessons, examples, practice feedback and a separate source/research inspection area | `learning_revision.md`, learning fixture/models/service and revised browser page | Verified locally; AI assistance disclosed |
| 9 November 2026 | Added 42 learning API/data tests, exercised 14 grouped browser scenarios, and checked the 317-test suite | `evidence/learning_revision/` | Verified locally; no paid model call or learning-gain claim |
| Pending | Hao Jiang reviews the implementation, reproduces the demonstration and explains the limitations independently | `viva_cycle4.md` | NEEDS REVIEW |

## Understanding record

- **Current status:** NEEDS REVIEW.
- **Reason:** the engineering deliverables were prepared with AI assistance; no
  independent owner explanation or reviewer assessment has yet been recorded.
- **Required action:** use the walkthrough, run the checks, explain one retrieved
  path and one failure, and record reviewer/date after an actual discussion.
- **Not claimed:** teammate approval, supervisor scope approval, a completed oral
  assessment, new real-model accuracy results or completion of the entire team's
  Cycle 4 milestones.

The implementation is ready for owner review and team integration. This status
must not be changed to UNDERSTOOD solely because automated tests pass.
