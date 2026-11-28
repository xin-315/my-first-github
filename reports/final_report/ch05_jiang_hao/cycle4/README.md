# Cycle 4: bounded GraphRAG retrieval prototype

Owner: Hao Jiang (50106065)

Delivery date: 9 November 2026

Engineering status: implemented and verified locally

Individual understanding status: **NEEDS REVIEW — owner walkthrough pending**

This delivers the retrieval responsibility in the [Cycle 4 assignment](../../../cycle4_task_assignment_2026-11-03.md).
Preparation used Codex assistance. Hao Jiang must review the work, reproduce it and
explain it independently before any reviewer records UNDERSTOOD.

## What is implemented

- An explicitly bounded graph: **3 computer architecture topics, 12 facts, 9 edges**.
- English/Chinese alias matching, English word boundaries, deterministic graph
  traversal, hop/result limits, source references and auditable evidence paths.
- A comparison with the same question and policy, with and without graph evidence.
- Default offline teaching templates and optional, explicit paired Qwen generation.
- A learning page with three bilingual fixed cards, worked examples, two practice
  questions per card, option-specific feedback and review links. The interface
  defaults to Chinese and offers authored English content without browser translation.
- Five API endpoints, a CLI, 43 retrieval tests and 42 learning tests. Optional
  research comparison and original graph details remain inspectable.

The [learning revision](learning_revision.md) responds to owner feedback that the
original fact-list comparison did not support an understandable learning task.
Learning cards are authored, not model-generated. Citations must resolve to
retrieved facts; missing support withholds the card. The separate practice bank
contains six new teaching questions and is not ingested into the graph.

This slice does not connect the FastAPI application to Neo4j. It prototypes the
retrieval-to-response contract in memory. The separate existing Neo4j programs
remain experiments. It does not change quiz scoring or claim real learning gains.

## Run from a checkout

Use an interpreter with the root `requirements.txt` installed. The project
recommends Python 3.10 or newer; this delivery was also tested on the available
Python 3.9.6 environment. No new runtime package is required for this slice.

```bash
python3 -m pip install -r requirements.txt
python3 backend/run.py
```

Open `http://127.0.0.1:8000/retrieval.html`, or enter the workspace and use the new
**Concept learning** sidebar link. Restart an already running backend after updating
its Python sources. The page has no CDN, font, graph-database or model dependency
in its default learning mode.

Choose TLB, read the takeaway and example, then intentionally choose the disk-read
answer in practice. Inspect its misconception feedback, follow the review link,
retry, and complete the second question. The summary reports first-attempt answers
for this session only. Source inspection and developer comparison are collapsed
below the lesson. Live comparison is disabled when no server key is configured.

On systems where the interpreter is named `python`, replace `python3` accordingly.

## Reproduce the CLI and evaluation

From the repository root:

```bash
python3 scripts/evaluate_retrieval.py --query "Does a TLB miss always mean a page fault?"
python3 scripts/evaluate_retrieval.py --query "TLB" --max-hops 0
python3 scripts/evaluate_retrieval.py --query "How does stellar nucleosynthesis work?"
python3 scripts/evaluate_retrieval.py --evaluate --output reports/final_report/ch05_jiang_hao/cycle4/evidence/retrieval_evaluation.json
python3 -m pytest tests/test_retrieval.py -q --disable-warnings
python3 -m pytest tests/ -q --disable-warnings
```

The evaluation uses fixed offline defaults even if the environment has a key.
Running it again produces the same JSON bytes with unchanged sources. No model
answer letters, random sampling or previous benchmark scores enter the checks.

For an optional real paired experiment, configure `QWEN_API_KEY` or
`DASHSCOPE_API_KEY` in the existing environment/`.env`, then explicitly run:

```bash
python3 scripts/evaluate_retrieval.py --query "Does a TLB miss always mean a page fault?" --live
```

Live mode can make **two billable model requests**. Both arms use the same model,
system policy, question, temperature and token budget. Only `graph_evidence`
changes. Missing keys, network failures, invalid payloads or invalid citation IDs
lead to disclosed template fallback for both arms. No real paid model calls were
made during this delivery; live branches were tested with fake responses.

## Results and interpretation

| Check | Observed result |
|---|---|
| New retrieval tests | 43 passed |
| New learning-workflow tests | 42 passed |
| Whole project after learning revision | 317 passed; 17 existing dependency warnings |
| Fixed retrieval cases | 12; all documented contract checks passed |
| Supported relevant alias queries | 6 correct topic retrievals |
| Relevant unseen paraphrase | 1 missed topic |
| Irrelevant query with an alias collision | 1 false topic retrieval |
| Other queries outside this contract | 4 correctly supplied no evidence |
| Learning browser | 14 grouped scenarios on desktop and 390px mobile; no uncaught page errors |

The cases were authored alongside the prototype and are not a held-out test set.
The deliberate false positive and false negative remain in the evidence. Passing
contract checks means the implementation behaves as documented, not that retrieval
is always useful. Template changes demonstrate how supplied evidence changes
output; they do not establish an improvement in LLM accuracy.

The original project suite had 231 passed and one failed before this work. The
existing failure was a Python 3.9 string-mock-path resolution issue. A one-line
`patch.object(QuizService, ...)` correction preserves the simulated failure and
its original assertion, after which all 232 existing tests pass.

## Files and evidence

| Artefact | Purpose |
|---|---|
| [design_note.md](design_note.md) | Problem, chosen scope, pre-implementation acceptance criteria and baseline |
| [learning_revision.md](learning_revision.md) | Learning-first revision, API additions, source review and reproduction |
| [contract.md](contract.md) | Request/response, traversal, generation and integration boundary |
| [limitations.md](limitations.md) | Where retrieval adds nothing or adds irrelevant information |
| [viva_cycle4.md](viva_cycle4.md) | English explanation and short live demonstration |
| [contribution_record.md](contribution_record.md) | Work ownership, evidence and pending understanding review |
| [evaluation_cases.json](evaluation_cases.json) | Fixed positive, negative and known-failure queries |
| [evidence/retrieval_evaluation.json](evidence/retrieval_evaluation.json) | Full baseline/graph responses, prompts, paths and corpus fingerprints |
| [evidence/verification.json](evidence/verification.json) | Historical original-lab verification before the learning revision |
| [evidence/browser_checks.json](evidence/browser_checks.json) | Historical original-lab browser checks |
| [evidence/learning_revision/verification.json](evidence/learning_revision/verification.json) | Current revision fingerprints and test evidence |
| [evidence/learning_revision/browser_checks.json](evidence/learning_revision/browser_checks.json) | Current learning scenarios actually exercised |
| [evidence/learning_revision/learning_flow.json](evidence/learning_revision/learning_flow.json) | Three cards, all practice feedback and withheld queries |
| [evidence/learning_revision/learning_desktop.png](evidence/learning_revision/learning_desktop.png) | Current desktop demonstration |
| [evidence/learning_revision/learning_mobile.png](evidence/learning_revision/learning_mobile.png) | Current mobile demonstration |

## Team handover

Yusai Xi can consume `/api/retrieval/learn` and `/api/retrieval/practice` for a future
wrong-answer learning flow, or keep using the unchanged `/api/retrieval/compare`.
Mingjie Yang can rerun `tests/test_retrieval.py` and `tests/test_learning.py`; Weixin Xie and Wenxi Luo can
inspect the complete evaluation JSON and its known failures. Sijian Wang can trace
the code paths in the contract. No teammate review or supervisor approval is
claimed by this handover. General free-text grading, real learning telemetry,
Neo4j integration and broader benchmarking remain separate work.
