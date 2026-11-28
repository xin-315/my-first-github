# Retrieval interface and data-flow contract

Owner: Hao Jiang. Contract version: 1.1 (learning additions). Date: 9 November 2026.

## Learning interface additions

The research endpoints below retain their original contracts and evaluation.
The browser now defaults to a separate authored teaching-card workflow.

- `GET /api/retrieval/lessons?language=zh|en`: list three lesson IDs, titles,
  example queries and learning goals. Default language: `zh`.
- `POST /api/retrieval/learn`: accept the retrieval request fields plus `language`.
  Only `generation_mode=template` is accepted; this path never calls a model.
  Returns `content_mode=authored_learning_card`, query, raw retrieval, optional
  localised lesson, `used_fact_ids` and `unused_fact_ids`. A ready lesson includes
  its goal/scope, takeaway, vocabulary, ordered steps, worked example, misconception,
  citations, reviewed reference links and two practice questions. Correct option
  IDs and per-option feedback are withheld until answer checking.
- `POST /api/retrieval/practice`: accept `lesson_id`, `question_id`, `option_id`
  and optional `language`. Returns `is_correct`, selected-option feedback,
  zero-based `review_step` and supporting citations. The route is stateless;
  unknown IDs, unknown languages and extra fields return HTTP 422.

Learning `status` is `ready` only when every cited fact is in the returned
retrieval. Otherwise it propagates the non-matched retrieval status or reports
`out_of_scope`, `unavailable`, or `insufficient_evidence`. It never fills missing
support from unrelated nodes. Explicit sales/plumbing/software pipeline and
browser/Redis cache contexts have conservative lexical guards. These guards do
not change research retrieval, do not implement semantic classification and do
not guarantee that every remaining question is relevant to its selected card.

`backend/app/data/retrieval_lessons.json` stores separate authored bilingual
teaching content and practice, with explicit graph citations. Loader validation
rejects unknown/cross-topic citation IDs, duplicate lesson/question/option IDs,
missing correct options and nonexistent review steps. It checks references,
not semantic entailment. Practice answers are not added to `retrieval_graph.json`.

The browser counts first attempts and completed questions in memory. It does not
persist accounts, assign mastery labels, or affect the existing main quiz scores.
Language/topic changes or refresh reset this local session. Failed answer-check
requests do not count as attempts. Requests invalidated by query edits cannot
restore stale learning or comparison results.

## Corpus and provenance

`backend/app/data/retrieval_graph.json` stores three authored teaching subgraphs:
`pipeline`, `cache` and `tlb`. Each contains one concept, two prerequisites and one
misconception. Nine directed relations connect their nodes. Each fact has an
English statement, a stable ID, a source reference and a scope note. References
point to existing `cs_1`, `cs_2` and `cs_3` seed entries; statements are explicitly
labelled teaching paraphrases rather than verbatim database exports.

Options, answer keys and full quiz explanations are not ingestion fields. The
corpus includes prerequisite facts that can support reasoning about quiz answers;
this is not a guarantee that factual context cannot help solve an assessment.
Duplicate node/edge IDs and dangling relations are rejected on loading. A missing
or malformed checked-in corpus is a startup/configuration error, not an invented
fallback graph. An explicitly empty, valid graph returns `empty_corpus`.

## HTTP surface

### GET /api/retrieval/corpus

Returns corpus ID/version, content SHA-256, scope, subject, topic names, node/edge
counts, default generator and whether a backend model key is configured. It never
returns the key. Configuration presence does not imply successful connectivity.

### POST /api/retrieval/compare

```json
{
  "query": "Does a TLB miss always mean a page fault?",
  "subject": "cs",
  "max_hops": 1,
  "top_k": 4,
  "generation_mode": "template"
}
```

| Field | Contract |
|---|---|
| `query` | Required string; 1–1000 characters; whitespace-only input is rejected |
| `subject` | Optional, at most 40 characters; absent means this corpus; unsupported values supply no evidence |
| `max_hops` | Strict integer 0–2; default 1 |
| `top_k` | Strict integer 1–8; default 4 |
| `generation_mode` | `template` (default) or explicit `live` |

Unknown input fields and malformed types/limits return HTTP 422. Unlike some
older models, this new contract uses snake_case only and forbids extra fields.
Subject aliases include `cs`, `computer_science`, `computer-science`,
`computer science` and the configured Chinese computer-architecture labels.

HTTP 200 contains:

- `query`: the validated question.
- `retrieval`: status, corpus ID/hash, seed IDs, evidence, directed relations and
  an explanatory message.
- `baseline` and `graph_rag`: text, exact user prompt, citation IDs and generator.
- Requested/used generation modes, generation note and a scope limitation.

Each evidence item contains `node`, `seed_id`, `matched_terms`, `distance`,
`path_nodes` and `path_edges`. `matched_terms` describes the originating seed's
match; it does not mean every neighbour contains those terms.

| Retrieval status | Meaning |
|---|---|
| `matched` | One topic's aliases matched; graph evidence returned |
| `no_match` | No configured alias matched |
| `unsupported_subject` | Subject is outside the computer-architecture corpus |
| `empty_corpus` | The validated graph has zero nodes |
| `ambiguous_query` | More than one topic matched; ask separate questions |

All non-matched states have empty evidence/relations. There is no first-topic
fallback. HTTP 200 `matched` indicates lexical retrieval, not verified relevance.

## Retrieval algorithm

1. Normalise Unicode with NFKC, case-fold and collapse whitespace.
2. Match English aliases with word boundaries; use substring matching for the
   configured Chinese aliases. Chinese strings in fixtures are query test data.
3. Reject multi-topic matches. Rank same-topic matches by count, then stable ID.
4. Starting at the winning seed, run breadth-first search with a visited set,
   sorted neighbours, the hop bound and the result cap.
5. Return the path to every selected fact and only the edges used by those paths.

Discovery treats adjacency as undirected, allowing prerequisite-to-concept edges
to be explored from a concept. Stored relation directions and labels are retained
in responses/prompts; reverse discovery does not assert a reversed dependency.

The default corpus has star-shaped components, so one hop already reaches all
facts for a topic. The two-hop bound is exercised with a synthetic chain test;
increasing it does not retrieve extra facts from the default graph.

## Response generation and baseline

The same response policy and query are used in both arms. The baseline prompt has
an empty `graph_evidence` array. The graph prompt includes retrieved statements,
source references, paths and stored relation types/directions.

Default generation is a conservative deterministic template. Without evidence it
asks the learner to identify assumptions. With evidence it quotes the supplied
teaching statements and their node citations, then asks a reflective question.
This demonstrates the retrieval-to-response mechanism, not an LLM answer contest.

Explicit live mode launches two independent asynchronous Qwen calls in parallel.
They share the configured model, system message, temperature 0 and token budget.
Each uses the configured `LLM_TIMEOUT` (default 4 seconds). There are no retries
or streaming in this slice. Citation identifiers must resolve to supplied facts;
the graph arm must cite at least one supplied fact. Identifier validation cannot
prove semantic faithfulness or prevent every unsupported model statement.

If either call times out, fails, has a malformed response or invalid citations,
both arms revert to the templates and disclose the category. This avoids presenting
one live response against a different fallback generator. Missing keys or empty
evidence skip live calls entirely. Provider bodies and credentials are not returned.
The legacy browser model settings do not configure this server-side model path.

## Implemented flow

```mermaid
flowchart LR
    UI[Browser lab or CLI] --> REQ[RetrievalRequest validation]
    REQ --> RET[RetrievalService.retrieve]
    CORPUS[Checked-in graph JSON] --> RET
    RET --> PATH[Alias seed and bounded BFS paths]
    PATH --> PAIR[Same question and policy; two evidence contexts]
    PAIR --> LOCAL[Default: deterministic templates]
    PAIR --> LIVE[Explicit live: two asynchronous Qwen calls]
    LIVE --> FAIL[If either arm fails: both templates]
    LOCAL --> OUT[Comparison, citations and provenance]
    LIVE --> OUT
    FAIL --> OUT
```

`backend/app/main.py` registers the new router before the static mount. The router
delegates to `RetrievalService`; the CLI calls the same service directly. The lab
uses only the two new endpoints. Existing diagnosis, auth and report contracts are
not modified, and no background scheduler or Neo4j connection is introduced.
