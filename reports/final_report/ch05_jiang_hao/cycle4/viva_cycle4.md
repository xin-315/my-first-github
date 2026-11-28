# Owner walkthrough and demonstration

Owner: Hao Jiang. Understanding status: NEEDS REVIEW until a human walkthrough.

## A short explanation

My Cycle 4 slice answers a narrow engineering question: can we retrieve connected
teaching facts for a free-text query, trace their sources, and demonstrate how they
change a response? The corpus contains three computer architecture topics. I use
explicit aliases to find an entry node, then breadth-first search over graph edges
to retrieve prerequisites and misconceptions. Each returned fact includes its
source, seed match and traversal path.

The comparison holds the question and response policy constant. The baseline gets
no evidence; the other arm gets retrieved facts and relations. The default uses
deterministic templates so it runs without a model key or database. Explicit live
mode instead asks the same Qwen model twice. If either call fails, both arms fall
back and the result discloses that a live comparison was not completed.

## Three-minute demonstration

1. Open `/retrieval.html` and choose TLB. Explain the visible learning goal,
   fixed-card boundary, direct takeaway and worked example. No key is required.
2. Choose the disk-read answer. Show its specific misconception feedback, follow
   the review link to step 2, retry and complete the second question. Explain why
   the session's first-attempt score is not evidence of lasting mastery.
3. Open sources. Identify `tlb.core` as the matched node and show the three used
   facts versus the unused supplementary `tlb.restart` neighbour.
4. Open developer experiment details. Trace `tlb.core → tlb.restart` through the
   stored reverse-direction edge. Run offline comparison and inspect the different
   `graph_evidence` arrays. State explicitly that this is a template experiment.
5. Enter an astronomy query, then `Our sales pipeline needs more leads.`. Explain
   why the learning page withholds cards, while the raw research matcher still has
   the known sales-pipeline alias collision. Do not claim a semantic retriever.
6. Run `python3 -m pytest tests/ -q --disable-warnings`, then reproduce the original
   fixed retrieval evaluation. Explain the retained false positive/negative.

The authored learning cards and practice were added after owner feedback that the
original response comparison did not explain a useful student learning task. They
are a separate presentation/practice layer supported by retrieved graph facts,
not measured improvements in LLM generation or learning outcomes.

## Questions to be able to answer

**Is this just keyword search?**

Keywords select the entry node. Neighbouring facts are selected by stored graph
edges, even when their text has no matching query word. The `TLB` test retrieves
the instruction-restart fact through `tlb.e2`. Setting `max_hops=0` excludes it.

**Why not use Neo4j first?**

A local adjacency representation makes the bounded retrieval contract easy to
inspect and reproduce. It is a prototype of that path, not evidence that the
FastAPI application is connected to Neo4j. A database adapter is separate work.

**What does the baseline comparison prove?**

In template mode it proves that supplied graph evidence changes the response and
that the citations and graph paths are auditable. It does not prove improved LLM
accuracy. The live branch is implemented and tested with fake provider responses,
but no real paid-model experiment was run for this delivery.

**What happens when retrieval is unhelpful?**

No match, an unsupported subject or several matched topics yields no evidence.
However, an alias collision can still supply irrelevant facts, as the sales
example shows. A missing synonym can also cause a false negative.

**What do the tests not prove?**

They do not establish scientific correctness of every authored fact, the truth of
live model statements, semantic retrieval quality, learning gains or production
scalability. Browser checks exercise rendering and failure states, not user study
outcomes.

**Why does live failure replace both responses?**

Comparing a live response in one arm with a template in the other would change the
generator as well as the evidence. Replacing both makes the failure mode explicit
and avoids claiming a controlled live comparison.

**What should be checked before marking UNDERSTOOD?**

The owner should independently reproduce a query, trace one graph edge to its
source, explain the baseline and limitations, and demonstrate a small change such
as changing the hop limit. A reviewer must record the actual walkthrough; this
document does not attest that it has happened.
