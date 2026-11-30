# Cycle 4 User Acceptance Review

- **Owner:** Yongtong Lin
- **Review date:** 30 November 2026
- **Delivery status:** IN PROGRESS. The scenarios, criteria and technical evidence are ready for owner and team review.

## Scope

The review follows one existing student workflow on `master` at `5687727e903311a081896208e800e1d0f6c322cf`. A learner opens the workspace, chooses a subject, answers one practice item and reads the feedback. The reference item is `law_1`, which is also available in the merged question-pack sample. The browser serves questions from its bundled banks, while the pack validator is a separate CLI workflow. The review does not measure learning gains, user satisfaction or performance of an external model.

The scenario definitions build on the Chapter 1 personas. They are design scenarios, with browser observations recorded separately from learner research.

| Scenario | Learner need | Checks |
|---|---|---|
| S1. Targeted revision after a mistake | An exam-sprint student studying in English selects the three-year distractor in the Law item. They need to identify the rule they confused and the concept to review before attempting another question. | AC1, AC2, AC3, AC5 |
| S2. Confirming the right reasoning | A student selects the keyed answer on the same item in a fresh attempt. They need a clear correct state and a brief explanation in the language they selected. | AC2, AC4, AC5 |
| S3. Continuing when diagnosis is unavailable | A student has already loaded a practice question when the diagnosis service temporarily returns an error. They need feedback they can use and a way to continue. | AC6 |
| S4. Understanding missing content | A student chooses a subject whose bank has no items. They need a clear empty-state message and a way back to a subject with items. | AC7 |
| S5. Starting a local demo on restricted Wi-Fi | A student opens a clean browser session while external assets are blocked. The local quiz should still initialise, even if optional charts are unavailable. | AC8 |

## Acceptance criteria and observed status

| ID | Given / when / then | Observed |
|---|---|---|
| AC1 · R01/R02 | Given a fresh English session, when the learner opens Practice and selects Law, then show an English stem, four choices and item position. After Next Item, clear the old response and allow another selection. | **Pass.** The next item opens in Operations Research because this English Law bank has one item. The button gives no advance notice of the subject change. |
| AC2 · R02 | Given an unanswered item, when the learner selects one option and the response is delayed, then show a visible processing message, lock all four option cards and clear the processing state when feedback arrives. | **Pass.** All four cards locked while the real response was held in the test. |
| AC3 · R03 | Given `law_1`, when the learner picks A, then mark A incorrect and B correct and display the specific misconception, prerequisite and guidance. | **Pass** for the presence and mapping of feedback. Language is evaluated under AC5. |
| AC4 · R02 | Given a fresh `law_1` attempt, when the learner picks B, then mark B correct, display a success state and withhold any wrong-answer marker. | **Pass.** `or_1:B` also returned a success state as a second check. |
| AC5 · R07 | Given the English interface, when the live local API returns feedback for either choice, then the heading, explanation and prerequisite shown to the learner should be readable in English. | **Fail.** The wrong-answer heading, explanation and prerequisite content included Chinese. The correct-answer heading was English and its explanation was Chinese. |
| AC6 · R09 | Given the question is already on screen, when the diagnosis request returns HTTP 503, then finish loading, mark the answer using the built-in question content, make the fallback visible and retain the next action. | **Partial.** The simulated HTTP 503 on `law_1:A` produced English feedback from the bundled bank and Next Item worked. The fallback badge existed in the page markup but its CSS hid it from the learner. |
| AC7 · R01 | Given a valid request with no matching questions, when the bank is empty, then explain the state and offer a way to return to a populated subject. | **Gap.** The API returned HTTP 200 with an empty array. The reviewed browser path did not request `/api/quiz`, so the proposed browser empty state could not be demonstrated through that flow. |
| AC8 · R09 | Given a fresh session with external assets unavailable and the local API reachable, when the learner opens the site, then the site should offer a working route into the quiz with selectable options. | **Fail.** Blocking the ECharts script produced an initialisation error, left the workspace closed and rendered zero options. |

Requirement IDs are from [Chapter 2](../../ch02_zhang_zijian/draft.md). A passing result here applies to the stated scenario and build.

## Follow-up for integration review

| Priority | Finding and acceptance condition |
|---|---|
| High | Allow the practice UI to initialise when ECharts is unavailable. Recheck AC8 with all external assets blocked in a fresh browser. |
| High | Keep the diagnosis payload and visible feedback in the selected language. Recheck AC5 for both the correct and incorrect branches, with the local API responding normally. |
| Medium | Make the local fallback state visible, for example with a short message that the practice session can continue. Recheck AC6 while returning HTTP 503. |
| Medium | Decide whether the student UI should consume the validated question bank. If that is within the agreed slice, connect the bank and provide an actionable empty state. Recheck AC7 through the UI. |
| Medium | Verify or remove a prevalence statement in the valid sample's fallback explanation. The CLI exposed a percentage about students, and this review found no supporting evidence in the sample or its accompanying contract. |
| Low | Identify demo-only progress in the interface. The question counter showed 18 items practised even in the fresh demo session, and the frontend sets that number directly in the label. |

[Reproduction and observed results](evidence.md)

## English understanding checkpoint

Start at the workspace, open the quiz, select Law and choose A. Explain that the interface submits an option key to `POST /api/diagnose`, which looks up the seeded question and its selected distractor. Show the correct-answer path with B. Explain how a failed request switches the browser to its bundled question content, and why this keeps an already-open item usable even though a fresh offline start can fail. Use the language mismatch or the ECharts issue as the limitation to demonstrate.

The local API and the browser's bundled content are two sources for quiz behaviour. The merged parser can also validate and diagnose a pack via the CLI. Demonstrating the CLI and browser separately provides a reproducible baseline and identifies the integration work still needed. Change the understanding status to `UNDERSTOOD` after the owner explains and demonstrates the work.
