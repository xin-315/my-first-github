# When retrieval does not help

Owner: Hao Jiang. Observations from the fixed offline evaluation on 9 November 2026.

## Learning revision boundary

The default page now selects a fixed, authored bilingual learning card and offers
two practice questions. It does not generate a bespoke answer to an arbitrary
query, establish a student's mastery or record a persistent learning history.
Chinese prose is authored directly rather than obtained from browser translation.
The practice score describes only first attempts in the current page session.

The learning selection layer withholds explicit sales-pipeline and software-cache
contexts. The unchanged raw research matcher still demonstrates the false positive
below; the original 12-case metrics are not revised or represented as new learning
metrics. Other ambiguous contexts and unseen paraphrases can still fail. Cards
are withheld if their complete set of citation IDs was not retrieved.

Primary teaching notes and the RISC-V privileged specification were consulted for
concept checks, with links retained in the card. The graph still comes from project
seeds and the lesson is a human-authored adaptation. Reference/citation validation
does not prove every sentence is entailed or independently certify the knowledge.
Practice choices were authored as teaching examples, not independently validated
assessments. No student study, retention result or learning-gain experiment was run.

| Case | Actual behaviour | Why it is not a benefit |
|---|---|---|
| Stellar nucleosynthesis | No alias; no graph evidence; baseline and graph responses are identical | The corpus contains no astronomy knowledge |
| `subject=law`, query `pipeline` | Subject rejected before matching | Computer architecture evidence cannot answer a law question |
| Unseen address-translation paraphrase | No match despite the intended TLB topic | Lexical matching misses relevant wording without configured aliases |
| Sales pipeline | Processor pipeline facts are returned | A shared word does not establish semantic relevance; this is a known false positive |
| Cache and TLB in the same query | Explicit ambiguity state; no evidence | This prototype supports one topic per query |
| Valid empty graph | Explicit empty state | There is no stored evidence to supply |
| Live key absent or provider fails | Both responses use templates with an explicit note | No live-model comparison was obtained |

## Evidence and evaluation boundaries

The 12 evaluation cases contain six successful supported-topic queries, one
relevant query missed, one irrelevant query incorrectly matched and four queries
correctly withheld under this contract. They are small, authored regression cases;
they were not independently sampled and are not a held-out benchmark. Their
classification counts must not be advertised as production precision/recall.

The default baseline is deliberately evidence-free and conservative. The template
generator mechanically includes retrieved facts. A changed answer therefore proves
that context affects the output, not that a model became more accurate or that a
student learned more. Do not compare these counts with the historical
`graphrag（终）/final_systematic_report.csv` accuracy scores; they measure different
things, use different data and were produced by different workflows.

The corpus is an English teaching adaptation of three existing seed topics, not a
verified external reference collection. Source IDs make inspection possible but
do not certify factual truth. Unsupported frequency claims and broad statements
from the older seeds were not copied. Architecture-specific assumptions are made
explicit in each teaching statement. Independent factual review remains useful.

Only citation identifiers are checked in live output. A valid ID can still be
attached to an unsupported statement. No semantic entailment verifier, robust
prompt-injection defence, answer-leakage guarantee or independent response-quality
assessment is claimed.

## Operational boundaries

- This graph fits in memory; it does not exercise Neo4j availability, permissions,
  transaction behaviour, embeddings or multi-hop retrieval over a large corpus.
- The default graph is three small star components. The configurable two-hop
  traversal is verified on a synthetic chain, not a large graph.
- The corpus is loaded at service start. Editing its file requires restarting the
  service; malformed or missing corpus files prevent startup and need correction.
- Live mode can incur two provider requests. Only fake live responses were used
  for this delivery; real network connectivity and model quality remain unmeasured.
- Existing quiz data drift, placeholder reports and demo authentication are outside
  Hao Jiang's retrieval assignment and are not presented as fixed by this work.

## Improvements to consider after review

Require stronger disambiguation for generic terms such as pipeline, add evaluated
synonyms for missed paraphrases, and obtain an independent set of relevance labels.
Only then compare lexical retrieval with a semantic retriever or Neo4j adapter
under the same evidence contract. Any answer-accuracy claim also needs a separate,
controlled model experiment and a held-out question set.
