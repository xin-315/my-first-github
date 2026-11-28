# Learning workflow revision

Owner: Hao Jiang. Recorded before implementation on 9 November 2026.
Status: implemented and verified locally on 9 November 2026. Understanding: NEEDS REVIEW.

## Problem

The comparison lab exposes developer evidence instead of a learning task. Its
English fact list is difficult to read through browser translation. A missing live
key becomes a technical message, and a generic evidence-free template is easily
mistaken for a model baseline. Students cannot tell what they should learn or
whether they understood it. More stored facts alone would not address these issues.

## Expected behaviour and scope

Replace the default page with a Chinese-first, bilingual three-lesson learning
workflow: choose a concrete learning goal, read an authored explanation and worked
example, answer two new practice questions, receive option-specific feedback and
review the relevant step. These are fixed teaching cards selected by topic, not
arbitrary answers to every question. Disclose this beside the search field.

Retain the existing raw retrieval and comparison contracts for research evidence.
Place comparison, original graph facts, prompts and paths in collapsed experiment
details. Default learning makes no external requests and requires no API key.
A separate explicit live comparison retains paired fallback disclosure. Include
English display support and explicit source/provenance inspection. Chinese text
is intentional user-facing content; engineering notes and comments remain English.

Each teaching statement and practice rationale references existing graph facts.
Only use a card when its supporting facts were actually retrieved. Distinguish
retrieved, used and unused facts; TLB recovery is supplementary to the miss/fault
lesson. Validate IDs and references when loading authored lessons. Check broad
course material against university teaching notes and the official RISC-V
supervisor specification, without implying an independent factual certification.

Keep research matcher failures reproducible; add a separate, conservative learning
scope guard for explicit non-processor pipeline/cache contexts. Do not claim a
semantic retriever. Unknown and mixed queries show useful scope guidance without
a substituted lesson. Quiz feedback is returned by a stateless server endpoint;
answers are not added to the retrieval corpus. Browser progress describes this
practice session only, not verified mastery or persistent learning analytics.

## Affected files

New authored lesson fixture, learning models/service, learning API routes, tests,
and this revision evidence. Rewrite the retrieval HTML/CSS/JS as a learning-first
page while retaining comparison inspection. Update delivery documentation and
links where instructions changed. Existing main quiz/diagnosis/report contracts
remain in scope only for regression checks.

## Acceptance criteria

1. All three lessons have a goal, direct takeaway, definitions, ordered explanation,
   worked example, misconception and two independently authored practice questions.
2. Every cited fact exists in the graph and is present in the response evidence;
   unused supplementary evidence is distinguishable. Invalid lesson data fails
   validation. Limited evidence cannot produce a partially unsupported lesson.
3. Wrong and correct answers return specific rationale, supporting citations and
   a valid review step. Unknown lesson/question/option/language inputs are rejected.
4. No key is needed for the full learning path. Model availability and actual
   comparison mode are explained in plain language. Templates make no quality claim.
5. Unknown, mixed-topic and explicit sales-pipeline inputs do not become unrelated
   learning cards. Existing raw retrieval evaluations remain unchanged and labelled.
6. Browser checks cover all topics, wrong/correct feedback, retry and progression,
   session summary, language change, empty/error recovery, stale request handling,
   source details and comparison. Desktop/mobile have no page-level overflow or
   uncaught errors. Run the full existing backend regression suite.

## Verification

The current project suite passed **317 tests** with 17 existing dependency
warnings. This includes the previous 43 retrieval tests and **42 new learning
tests**. The retained 12-case research evaluation was not reclassified; its graph,
matcher and comparison outputs remain unchanged.

The browser acceptance script passed **14 grouped scenarios**, including all
three complete two-question sessions, wrong-answer review/retry, first-attempt
counting, Chinese/English display, source navigation, optional template comparison,
out-of-scope and mixed queries, failure recovery, safe query text, stale-request
cancellation and 390px mobile overflow checks. No uncaught page errors or real
model requests occurred. Microsoft Edge was used through Playwright because the
bundled Playwright Chromium executable was not installed on this machine.

Current evidence is in [evidence/learning_revision/](evidence/learning_revision/):

- [Project test output](evidence/learning_revision/project_pytest.txt).
- [Browser scenarios and runtime](evidence/learning_revision/browser_checks.json).
- [Three teaching cards, all 18 option-feedback results and four withheld cases](evidence/learning_revision/learning_flow.json).
- [Source fingerprints and reproducibility metadata](evidence/learning_revision/verification.json).
- [Desktop](evidence/learning_revision/learning_desktop.png),
  [mobile](evidence/learning_revision/learning_mobile.png) and
  [initial selection screen](evidence/learning_revision/learning_start.png).

The earlier `evidence/verification.json`, `evidence/browser_checks.json` and
`evidence/retrieval_*.png` describe the original comparison lab and are historical.

## Run and inspect

Start `python3 backend/run.py`, open `/retrieval.html`, then choose the TLB card.
Read the takeaway and worked example, choose the disk-read option, follow its
specific feedback to explanation step 2, and retry. Complete the second question
and distinguish the first-attempt score from mastery. Inspect sources to see that
four facts were retrieved but three support this lesson. The instruction-restart
node is retained as unused supplementary evidence.

Try `Our sales pipeline needs more leads.` in the search field. The learning
layer withholds an unrelated processor card; the raw research endpoint still
records the known alias collision. Try an astronomy question and a mixed cache/TLB
query to demonstrate the other scope states. These checks do not establish general
semantic understanding.

```bash
python3 -m pytest tests/ -q --disable-warnings
python3 scripts/evaluate_retrieval.py --evaluate
# Optional browser development dependency: Playwright for Node.js.
# Set BROWSER_EXECUTABLE when using an installed Chromium-family browser.
node scripts/check_learning_browser.cjs
```

The browser script accepts `LEARNING_BASE_URL`, `LEARNING_EVIDENCE_DIR`, and
`BROWSER_EXECUTABLE`; use Node's `NODE_PATH` if Playwright is installed outside the
project. No new production dependency was introduced.

## Concept review sources

The graph remains explicitly adapted from project seed topics. While preparing
the authored teaching cards, the following primary sources were checked:

- RISC-V Privileged Architecture, section 12.3.2, virtual-address translation:
  `https://docs.riscv.org/reference/isa/_attachments/riscv-privileged.pdf#page=141`.
- Cornell CS3410 virtual-memory lecture, TLB-miss versus page-fault distinction:
  `https://www.cs.cornell.edu/courses/cs3410/2019sp/schedule/slides/14-vm.pdf`.
- Cornell Virtual Workshop, cache associativity and capacity/set/way relationship:
  `https://cvw.cac.cornell.edu/code-optimization/cache-considerations/cache-associativity`.
- University of Maryland data-hazard teaching chapter, RAW, forwarding and load-use
  boundaries: `https://www.cs.umd.edu/~meesh/cmsc411/CourseResources/CA-online/chapter/handling-data-hazards/index.html`.
- UC Berkeley CS61C notes, data availability and forwarding:
  `https://notes.cs61c.org/content/pipeline-hazards/data-hazards/`.

These sources were consulted during authoring; they are not a live external
retriever, an independent content certification or a measured teaching outcome.

## Remaining limits

There are still only three fixed lessons. The page does not generate a tailored
answer to every question, persist learning history, establish mastery, or connect
to the main application's wrong-answer workflow. Relevance guards cover explicit
examples only. Meaningful learning and model-quality claims need separate studies.
