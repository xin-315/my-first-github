# Cycle 4 retrieval slice: implementation plan

Owner: Hao Jiang (50106065)

Recorded before implementation: 9 November 2026

Implementation status: implemented and verified locally (plan recorded before code)

Individual understanding status: NEEDS REVIEW (owner walkthrough pending)

## Problem and bounded scope

The existing FastAPI diagnosis matches a known question and distractor. It does not
retrieve graph evidence for a free-text question. The independent Neo4j experiments
need external services and do not provide a small, reproducible retrieval contract.

Implement a separate retrieval prototype for three computer architecture topics:
the classic in-order ALU pipeline, set-associative cache mapping, and TLB misses
versus page faults. Use a checked-in English graph of 12 nodes and 9 edges, with
explicit provenance to the existing cs_1, cs_2 and cs_3 seed subgraphs. These are
authored teaching facts, not an independent MMLU benchmark or an automatically
exported Neo4j database. Do not ingest question options or answer letters.

## Expected behaviour

1. Match explicit English/Chinese aliases, with English word boundaries.
2. Expand matched concept nodes through bounded graph traversal and return the
   matched terms, graph paths and source references for each evidence item.
3. Compare the same question with and without retrieved evidence. The default
   generator is a deterministic teaching template; a separate, explicit live mode
   uses the same Qwen configuration and prompt policy for both arms.
4. Keep evidence empty for unknown topics, unsupported subjects or an empty graph.
   Do not substitute the first topic. Disclose template or live generation and any
   fallback. A failed live pair falls back to templates for both arms.
5. Expose a small FastAPI contract, command-line demo and English browser lab.
   Existing quiz, diagnosis and report workflows retain their contracts.

## Affected files

- New backend graph fixture, retrieval models, service and router.
- `backend/app/main.py`: register the new router before the static mount.
- New `frontend/retrieval.html`, script and stylesheet; add one lab entry link.
- New CLI/evaluation script and focused retrieval tests.
- This personal Cycle 4 folder: contract, evaluation cases/results, reproducibility
  instructions, limitations, contribution record and an English walkthrough.
- Personal task pack and the main README: link verified deliverables accurately.

## Testable acceptance criteria

- AC1: Each supported topic retrieves its expected concept and connected facts.
- AC2: At least one returned fact has no lexical match and is reached by a real
  graph edge; hop limits and result limits are enforced deterministically.
- AC3: Every citation resolves to returned evidence with a source and path. No
  question answer key is ingested or exposed by the retrieval contract.
- AC4: No-match/empty/unsupported cases supply no graph facts; malformed requests
  return validation errors rather than an invented topic response.
- AC5: The default comparison makes no network calls, repeats byte-for-byte, and
  distinguishes evidence-conditioned output from the no-retrieval baseline.
- AC6: Explicit live mode is tested with fake responses, including missing keys,
  timeouts and invalid responses. No paid model experiment is implied by mocks.
- AC7: A fixed evaluation set records both successful retrieval and non-helpful
  cases. Metrics are retrieval/contract checks, not learning or LLM accuracy gains.
- AC8: The CLI, API and browser lab work; regressions are checked against the
  existing suite and any pre-existing failures are recorded.

## Initial verification evidence

Before editing application code, `python3 -m pytest tests/ -q` on Python 3.9.6
returned **231 passed, 1 failed**. The failure is the existing test
`TestOfflineAndFaultTolerance.test_diagnose_simulated_internal_catastrophic_exception`:
its string patch path resolves the package's exported `quiz_service` singleton
instead of the module on Python 3.9. A minimal `patch.object(QuizService, ...)`
test portability correction may be needed; this is not a retrieval regression.

## Alternatives and limits

Neo4j and embeddings were considered. An in-memory adjacency graph keeps this
small slice inspectable and runnable with the existing dependencies. It exercises
graph retrieval, but does not establish Neo4j integration, semantic retrieval,
corpus-wide coverage, factual correctness of all source material or improved
model accuracy. Alias collisions and unseen paraphrases must be demonstrated as
limitations. A human owner must review and explain the deliverables before the
understanding status can become UNDERSTOOD.
