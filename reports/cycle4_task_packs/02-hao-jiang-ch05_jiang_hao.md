# Cycle 4 Task Pack - Hao Jiang (50106065)

**Cycle:** 3-30 November 2026
**Owner:** Hao Jiang (50106065)
**Personal folder:** `reports/final_report/ch05_jiang_hao/`
**Source of truth:** [`reports/cycle4_task_assignment_2026-11-03.md`](../cycle4_task_assignment_2026-11-03.md)
**Status:** `NEEDS REVIEW` — engineering slice implemented and verified locally on 9 November 2026; independent owner walkthrough pending.

**Delivery:** [Runnable prototype, comparison evidence and review guide](../final_report/ch05_jiang_hao/cycle4/README.md).

This pack is a per-member extract of the single Cycle 4 assignment table. It does not replace the master document; if the two disagree, the master document wins.

## 1. Responsibility

Prototype the GraphRAG retrieval path with a clearly bounded dataset and explain how retrieved graph evidence affects the response.

## 2. Required evidence

- A runnable prototype.
- A baseline comparison.
- Reproducible checks.
- A note describing cases where retrieval does not help.

## 3. Checkpoints

- **3-7 November:** Agree the bounded feature slice, acceptance criteria, and technical approach. Each owner explains the intended change before implementation.
- **By 15 November:** Demonstrate the initial parser/retrieval prototype or document a specific blocker with evidence.
- **By 22 November:** Demonstrate the selected quiz or dashboard slice and its failure states.
- **By 25 November:** Prepare Project Update 3 evidence and report progress accurately.
- **By 30 November:** Run the verification suite, record results, review limitations, and present the integrated Cycle 4 prototype.

These are planning targets. Check them against the latest MyAberdeen schedule and supervisor instructions.

## 4. Working rules

1. All Cycle 4 task documents, code comments, commit messages, pull requests, test descriptions, and deliverables must be written in English.
2. Keep each change small and reviewable. Before implementation, record the problem, expected behaviour, affected files, and a testable acceptance criterion.
3. Do not claim work that has not been implemented or verified. Record limitations, failed attempts, and unresolved questions.
4. AI assistance must follow university guidance. Each member must review, understand, and take responsibility for submitted work.
5. Do not add credentials, personal data, or unverified performance claims to the repository.
6. A task is not complete until its owner can explain the change and demonstrate the relevant test or workflow.

## 5. Understanding checkpoint

At each checkpoint the owner explains in English: what problem the change addresses; how the relevant code or workflow works; why the chosen approach was used and what alternative was considered; what the tests demonstrate and what they do not demonstrate; one failure, limitation, or unresolved question.

Record one of:

- `UNDERSTOOD`: the member explained the work and demonstrated the relevant behaviour or test.
- `NEEDS REVIEW`: the member could not yet explain or demonstrate part of the work. Record the specific gap and agree a follow-up action.

`NEEDS REVIEW` is a learning status, not a punishment.

## 6. Contribution record

| Date | Change / evidence | Artefact or PR | Status |
|---|---|---|---|
| 9 November 2026 | Bounded three-topic graph retrieval, source/path evidence, paired response comparison, browser lab and CLI | [Cycle 4 package](../final_report/ch05_jiang_hao/cycle4/README.md) | `NEEDS REVIEW` |
| 9 November 2026 | 43 retrieval tests and 275 project tests passed; 12 fixed cases include a known miss and false match; desktop/mobile verified | [Verification evidence](../final_report/ch05_jiang_hao/cycle4/evidence/verification.json) | Verified locally; owner review pending |
| 9 November 2026 | Learning revision: three bilingual authored cards, examples, two practice questions per card, feedback and review; 42 added tests and 317 project tests passed | [Learning revision and current evidence](../final_report/ch05_jiang_hao/cycle4/learning_revision.md) | Verified locally; NEEDS REVIEW |

## 7. Notes

The bounded MMLU-style CSV datasets live in `graphrag（终）/` on `master`. Do not add credentials or live API keys.

The delivered slice deliberately uses an authored graph adapted from the existing
`cs_1`, `cs_2` and `cs_3` seed topics, rather than presenting the historical CSVs as
a new independent benchmark. It has 12 facts and 9 edges. Default comparisons are
offline templates; explicit live Qwen generation is implemented but was verified
with fake provider responses only. See the delivery's limitations and contribution
record. Do not mark UNDERSTOOD before Hao Jiang's actual explanation and demonstration.

## 8. Definition of Done (team-wide)

- The agreed PoC slice runs from the documented setup instructions.
- Automated tests cover changed behaviour and relevant failure cases.
- Integration and evaluation results are reproducible and accurately reported.
- Each member has an English contribution record and an understanding status for their assigned work.
- Known limitations, failed attempts, and risks are recorded rather than hidden.
- The team has a short demonstration showing the implemented behaviour and its evidence.

The goal is a credible, explainable prototype, not a claim that every proposed feature is complete. Any substantial change to the agreed project scope should be discussed with the supervisor.
