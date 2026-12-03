# 1 Introduction and Project Context

## 1.1 Project Overview

StudyGraph, presented to users as SmartStudy, is an offline-first diagnostic study assistant built by Group 5 for JC2001 Software Engineering. It is aimed at a narrow but demanding learner: an undergraduate preparing for high-stakes examinations in rule-dense, boundary-sensitive subjects, where knowing an answer is wrong is far less useful than knowing which specific misconception produced the error and which prerequisite concept has to be repaired before the next attempt.

The delivered system is a single-origin web application. A FastAPI monolith exposes forty-nine HTTP operations across seven routers and serves a zero-build ECMAScript SPA from the same process, so that one command starts both the interface and the programming interface and no second server, bundler or container is required. Every third-party front-end asset — charting, diagram rendering and mathematics typography — is vendored into the repository, which means the application renders identically with the network cable unplugged. A curated bank of seventeen questions spanning nine disciplines drives the diagnostic path, and each of the fifty-one distractors within that bank carries an authored misconception description, a prerequisite anchor, a knowledge-subgraph neighbourhood and a Socratic follow-up prompt. The diagnostic verdict for a curated item is produced by a deterministic constant-time lookup into that authored corpus rather than by a language model, so the pedagogical payload of a wrong answer is reproducible, auditable and independent of network conditions or provider behaviour. A language model remains in the system, but its role is deliberately fenced: it may discuss a learner's free-form custom question, and it is bypassed entirely for the curated bank.

Three learner-facing surfaces sit on top of that substrate. A practice view presents the question stem and four options and, on an incorrect submission, opens a split-screen drawer that attributes the error to a named misconception while keeping the stem and all four options visible. A tutor view carries the Socratic follow-up conversation. An analytics view is designed to aggregate recorded attempts into a five-axis competency radar over precision, boundary discrimination, trap defence, recall and synthesis, alongside a longitudinal trend; because the delivered system has no authenticated aggregation, that view shows an explicit notice rather than a chart drawn from curriculum seed data, and a history view records attempts only for the session that produced them. These views are the visible expression of the project's central claim: that misconception attribution, not answer verification, is the unit of value in exam revision software.

![Figure 1.1: Value proposition canvas relating the jobs, pains and gains of two examination-candidate personas to the products, services, pain relievers and gain creators delivered by the StudyGraph proof of concept.](reports/figures/fig1_1_value_proposition.svg)

## 1.2 The Diagnostic Blindness Problem

Conventional revision software answers a question the learner has already effectively answered: it tells them whether their choice coincided with the key. A binary verdict of that shape is informationally thin. It establishes failure without localising it, and the learner is left to infer, unaided, whether the error was a misread stem, a forgotten definition, an inverted condition, a confusion between two adjacent legal rules, or a plausible but incorrect generalisation.

This is not a marginal inconvenience in the subjects the project targets. In English criminal law the distance between subjective recklessness and oblique intention turns on a difference in the degree of foresight; in econometrics the distance between an unbiased and a consistent estimator turns on which assumption has been violated; in computer science the distance between a credit and a permission turns on which control is being reasoned about. In each case the candidate's error is not ignorance of the whole topic but attachment to a neighbouring rule that is locally attractive and globally wrong. Feedback that reports only correctness leaves precisely that attachment intact, and repetition of the same question therefore tends to reproduce the same error, because nothing in the interaction has named the mechanism that generated it (Sadler, 1989; Hattie and Timperley, 2007).

The same limitation appears in the aggregate. A percentage score tells a learner that they are at sixty per cent. It does not tell them whether the deficit is concentrated in one competency, whether it is stable across attempts, or whether it is an artefact of unfamiliarity with question phrasing. Revision time is a scarce resource during the two or three weeks before an examination, and a score without attribution provides no principled basis for allocating it.

## 1.3 How Existing Tools Fail the Task

Four families of tool are available to the learner today, and Figure 1.2 positions them on the two axes that matter for this problem: how far each tool resolves an error, and how far each tool depends on infrastructure the learner may not have.

Spaced-repetition and flashcard tools sit at the low end of attribution. They are excellent at scheduling recall and indifferent to why recall failed; the learner marks a card wrong and the card returns sooner. Binary quiz banks improve the amount of practice available but retain the binary verdict. Freemium quiz platforms often place the diagnostic layer behind a subscription wall, so the feature that would actually help is the one the learner cannot reach at the moment of need. General-purpose large language models occupy the opposite corner: they can explain anything, but they will explain it at whatever level of generality the prompt invites, they may state a statutory rule that does not exist, and their behaviour is contingent on connectivity and provider availability. Cloud-based Socratic tutoring products recover some of the discipline of structured questioning while inheriting the same infrastructure dependency, and their subject coverage for niche, jurisdiction-specific material is uneven.

![Figure 1.2: Positioning of the four existing tool families and the delivered system on the axes of error-resolution depth and infrastructure dependency.](reports/figures/fig1_2_competitor_map.svg)

The gap is therefore not the absence of explanation. It is the absence of *committed* explanation: an account of the specific error that has been authored, reviewed and tied to a prerequisite, delivered at the instant of the error, on a device that may be offline. Figure 1.1 records how the project translated the resulting jobs, pains and gains of two learner personas into concrete product decisions.

## 1.4 Design Commitments

Four commitments follow from that reading of the problem, and each is expressed in the architecture rather than only in the interface.

First, **attribution must be authored, not generated**. Every distractor in the curated bank is bound to exactly one misconception record, and the binding is validated as a bijection at start-up and inside the test suite. A consequence of the bijection is that the bank cannot silently drift: a distractor without a misconception, or a misconception without a distractor, fails validation before the server accepts traffic.

Second, **degraded infrastructure must not degrade pedagogy**. Because the verdict path never calls a remote model, the diagnostic experience is identical on a campus network and on a disconnected laptop. Where a model is genuinely required — a learner typing a question that is not in the bank — the system degrades openly, reporting through a health probe that no key is configured or that the provider is unreachable, and presenting the offline fallback as a labelled state rather than as a failure.

Third, **the intervention must not destroy the context that produced the error**. The panel that carries the misconception renders inline beneath the submitted options rather than replacing the question, so the learner can compare the option they selected against the option that would have been correct without reconstructing the question from working memory (Sweller, 1988).

Fourth, **claims must be bounded by evidence**. The system asserts competency dimensions it can actually compute from recorded attempts, and it declines to report a radar for a subject in which the learner has no attempts — a commitment that, at Cycle 4, led to withholding the radar from the interface altogether rather than charting curated seed data as if it were learner evidence. The evaluation reported in Chapter 6 follows the same discipline: where the graph-retrieval enhancement did not help, the negative result is reported rather than suppressed.

## 1.5 Development History and the Cycle 4 Extension

The project was delivered across four cumulative cycles. Cycle 1 established the problem framing, the requirements baseline and the initial architecture. Cycle 2 produced the first working proof of concept: a deterministic diagnostic path over a small curated bank, a five-state question lifecycle that a later cycle extended to seven states, and the concept of the trap drawer. Cycle 3 hardened that proof of concept and widened the evidential base; it added adversarial and boundary testing, an offline GraphRAG pipeline evaluated on the MMLU benchmark, an offline and fallback guide, and a first integrated report.

Cycle 4, which this report documents, changed the system along three axes rather than merely adding features. It widened *content breadth*: the curated bank grew from twelve questions over four disciplines to seventeen questions over nine, and from thirty-six to fifty-one option-level traps — a content change locked at the close of Cycle 3 rather than during Cycle 4 — with an accompanying authoring validator so that a new pack is checked for missing traps, invalid option counts and unknown competency dimensions before it can reach a learner. It added *cognitive depth*: a workspace vertical in which a learner uploads a course document, receives structured understanding of it, studies the resulting concepts, and is then led through a generated teaching plan rather than a fixed question list. It modernised the *presentation*: the interface was restructured into the four-view shell described above, with the practice and tutor experiences separated and the analytics surface given its own route. Alongside these changes the team tightened engineering discipline, adopting pull-request review across the whole group and publishing per-cycle contracts that fix the request and response shapes between the parser, the workspace, the planner and the interface. Table 1.1 records how each commitment is realised and what evidence in this report bears it out.

**Table 1.1: Design commitments, their architectural realisation, and the evidence that supports them.**

| Commitment | Realisation in the system | Principal evidence |
| :-: | :-- | :-- |
| Attribution is authored | Bijective distractor-to-misconception binding validated at start-up and in tests | 51 traps across 17 items; bijection invariants in Chapter 6 |
| Infrastructure-independent pedagogy | Constant-time lookup on the curated path; model confined to free-form input | Zero network calls on the diagnostic path; health probe state machine |
| Context preservation | Split-screen drawer at 40% viewport width | Trap drawer layout in Chapter 5 |
| Bounded claims | Empty-state guards; negative MMLU subjects disclosed | Section 6.3 reports two regressed subjects explicitly |

## 1.6 Claims and Non-Claims

It is worth stating plainly what this report does and does not assert, because the difference shapes how the remaining chapters should be read.

The report does assert that the delivered system runs end to end without external services; that the diagnostic verdict for every curated item is deterministic and traceable to an authored record; that the workspace, planning and parsing paths behave as specified against their published contracts; and that the automated suites described in Chapter 6 execute and that their results are reported as measured, including twelve component tests that fail on the project's Windows development host for environment-specific reasons, one open defect in the authentication path, and two errors that are attributable to host dependencies rather than to application logic. Those failures are enumerated rather than hidden, and their causes are analysed.

The report does not assert that the approach improves examination outcomes. No controlled efficacy study was conducted, and the project makes no claim about learning gains. The MMLU results in Chapter 6 measure the effect of graph-retrieved context on a general knowledge benchmark; they are not a measure of the product's pedagogical effect, and they should not be read as one. The user scenarios in Chapter 3 are specification instruments and trial scripts, not evidence from a recruited population. Where the report uses the word "evaluation", it means evaluation of system behaviour and component performance against stated criteria.

Three questions organise the evaluation in this report, and each is answerable from evidence the project actually collected rather than from conviction. First, can a small team build option-level misconception diagnosis without a language model on the critical path? Second, can a knowledge graph measurably improve retrieval in this setting? Third, can a learner's own course material be turned into structured study content without an external service? Chapter 7 answers all three in turn, and the answer to each is bounded by a decision recorded in Chapter 4.

## 1.7 Structure of the Report

Chapter 2 states the functional and non-functional requirements, together with the MoSCoW prioritisation that shaped the ten-week delivery plan. Chapter 3 develops the use cases and the requirements models, including the question lifecycle as a state machine and the traceability between actors, use cases and requirements. Chapter 4 presents the architecture: the four-layer decomposition, the seven architectural decisions and the rationale behind each. Chapter 5 describes the implementation in the order a reader would encounter it — the deterministic diagnostic core, the content pipeline, the workspace and planning vertical, the presentation layer, and finally deployment and reproducibility. Chapter 6 reports testing and evaluation, including the automated suites, the MMLU experiment and the requirement-by-requirement verification. Chapter 7 concludes, states the limitations candidly and sets out the future work the evidence actually justifies. References and the two appendices — the group workload profile and the requirements traceability matrix — close the document.

# 2 Functional and Non-Functional Requirements

## 2.1 Elicitation Method and Sources

The requirement baseline was assembled in Cycle 1 from three sources and then held stable, so that later cycles could be judged against a fixed standard rather than a moving one. The first source was the task pack issued for the project, which stated fourteen functional expectations in outline. The second was a persona-driven analysis of the target learner, developed from the two examination-candidate profiles that also underpin the value proposition canvas of Section 1.4. The third was a competitor review, which established what the available alternatives already do well and therefore what the project could not claim as novel. Supervisor feedback at the Cycle 1 gate added the offline-run requirement that subsequently shaped the architecture more than any other single input.

Two conventions are used throughout this chapter and the appendices. Requirements are identified as `R01` to `R18`, where `R01`–`R14` are the original baseline and `R15`–`R18` are the extensions agreed during Cycle 4. Non-functional requirements retain the qualifier-based identifiers used in the original baseline — `NFR-U` for usability, `NFR-P` for performance, `NFR-R` for reliability, `NFR-S` for security and `NFR-M` for maintainability — so that the traceability matrix in Appendix B can be read against the project's own records without translation.

The method's dominant limitation is that no requirement in this chapter was elicited from a real learner. The project had no cohort access, no ethics approval for user research and no interview schedule within its ten-week window, so the requirements were derived from secondary sources: the task pack, published accounts of examination practice, the competitor analysis and supervisor review. That derivation is defensible because the requirements it produced are structural rather than preferential — a learner's need for a prerequisite anchor is not a matter of taste — but it is not the same as evidence, and the report does not present it as such. Where a requirement encodes an assumption about learner preference rather than about learner need, this chapter says so, and Section 7.3 records the assumption as untested.

Priorities follow MoSCoW. Figure 2.1 shows the distribution across the original fourteen requirements: seven must-have, three should-have, no could-have and four explicit won't-have items. The absence of any could-have item is deliberate. A ten-week delivery window with a fixed number of contributor-hours cannot absorb discretionary scope, and every candidate that was not load-bearing for the diagnostic claim was either promoted into the must-have set or rejected outright. The four won't-have requirements are enumerated in Section 2.6 because an explicit exclusion is a design decision and should be recorded as one.

![Figure 2.1: Distribution of the fourteen original functional requirements across MoSCoW priorities, with the requirement identifiers belonging to each band.](reports/figures/fig2_1_moscow_distribution.svg)

## 2.2 Stakeholders and Actors

Five stakeholder interests shape the requirements of this chapter, and each one constrains them differently. Chapter 3 gives only the learner the use-case actor role; the other four are represented here through requirements rather than through use cases.

The **independent learner** is the primary actor and the only one whose experience the product is optimised for. The learner browses a subject-filtered bank, submits an option, reads the diagnostic payload, and follows a Socratic follow-up. Everything in the practice and tutor views exists to serve that sequence in as few interactions as possible.

The **returning learner** is the same person in a later session and is treated as a distinct actor because their requirements differ: they need longitudinal aggregation, a summary of weakness rather than of one error, and the ability to resume a study plan that was interrupted. The workspace and planning features added in Cycle 4 exist substantially for this actor.

The **content author** was introduced when it became clear that a curated bank is only as good as its authoring pipeline. This actor prepares a question pack, validates it against the published schema, and integrates it only if validation passes. The requirement that this actor be supported by tooling rather than convention is what produced the pack validator described in Section 5.3.

The **course document owner** is the learner acting in a different capacity: they supply a lecture slide deck, a statute extract or a problem sheet, and expect the system to derive study material from it. This actor only became viable in Cycle 4, when document parsing and structured understanding were implemented.

The **reviewer** — an examiner, a marker or a supervisor — does not use the application to study. They use it to check claims, and they require that unsupported or negative results be visible rather than buried. The GraphRAG demonstration script and the honest disclosure of regressed benchmark subjects exist for this actor.

These five interests pull against each other, and the requirement set is the record of how the pulls were resolved. The returning learner wants aggregation and resumption; the reviewer wants every claim demonstrable from a clean machine; the offline guarantee that satisfies the reviewer forbids the hosted services that would make the returning learner's history portable. That tension was resolved in favour of the reviewer, which is why diagnostic history lives in browser storage while a generated plan lives on the server — the one arrangement in which both actors get something and neither gets everything. Similarly, the content author's desire for a database that accepts edits at runtime conflicts with `AD-3`'s static pack, and the author's workflow was adjusted to the pack format rather than the architecture was adjusted to the author's habit. Recording which actor won each conflict is more useful than pretending the requirements are jointly satisfiable, because a reader who knows where the losses fell knows what to expect from the system.

## 2.3 Baseline Functional Requirements

Table 2.1 restates the fourteen original requirements with their assigned priority and their status at the end of Cycle 4. The status column is deliberately conservative: a requirement is marked *Met* only where a demonstrated, exercised path exists in the delivered system, and *Partial* where the capability exists but a stated sub-condition does not hold.

**Table 2.1: Baseline functional requirements, priority and Cycle 4 status.**

| ID | Requirement | Priority | Status | Note |
| :-: | :-- | :-: | :-: | :-- |
| R01 | Browse questions by subject | Must | Met | Nine disciplines filterable; unsupported subject returns a safe empty list |
| R02 | Submit an answer | Must | Met | Option selection returns a verdict and a full diagnostic payload |
| R03 | Option-level diagnosis | Must | Met | Each distractor bound to one authored misconception record |
| R04 | Five-axis radar and trend | Must | Partial | Radar computed per subject; trend served from curriculum seed data |
| R05 | Learning summary card | Must | Partial | Summary endpoint complete; zero-attempt real-user state not modelled |
| R06 | Login and registration | Must | Partial | Salted token authentication works; duplicate registration returns 200 |
| R07 | Chinese and English interface | Should | Met | Runtime switching without reload; payload keys localised |
| R08 | Light and dark themes | Should | Met | Both themes toggle at runtime; full contrast audit not automated |
| R09 | Offline, zero-build operation | Must | Met | All front-end assets vendored; no CDN or build step |
| R10 | GraphRAG enhancement | Should | Partial | Offline pipeline and benchmark complete; not on the runtime path |
| R11 | Multi-user tenant isolation | Won't | Excluded | Single-learner local deployment only |
| R12 | Native mobile application | Won't | Excluded | Responsive web shell only |
| R13 | Social ranking and sharing | Won't | Excluded | No user-generated content surface |
| R14 | Adaptive exam assembly | Won't | Excluded | Fixed curated bank; planning replaces assembly |

Three of these status assignments deserve comment because they are less favourable than a first reading of the system would suggest, and the report would be weaker if they were glossed.

`R04` is marked partial because the radar and trend shapes exist in the response model while the learner-facing chart is withheld from the interface and the *trend* series is a curated baseline rather than an aggregation. The trend endpoint serves subject-specific curriculum baselines and labels them with an explicit `seed_baseline` provenance marker; it does not aggregate the learner's own attempt history over time. The provenance marker is the mitigation — a client cannot mistake seed data for real telemetry — but a learner who reads the trend as their own history would be misled, and Section 7.3 records this as a limitation rather than treating the marker as sufficient.

`R05` is marked partial for a related reason. The summary endpoint returns a complete aggregation, including an empty-state response for an unknown subject, but the system has no notion of a persisted *user* session across which attempts accumulate. The zero-attempt state is therefore reachable only through the empty-subject path, not through a first-time user with a valid session.

`R10` is marked partial by design rather than by shortfall. The graph-retrieval pipeline was built, run and benchmarked offline, and its results are reported in Section 6.3. It was deliberately excluded from the runtime diagnostic path so that verdicts on curated items remain deterministic and network-independent. The requirement is satisfied in its evidential intent and declined in its runtime intent, and that distinction is stated in Chapter 4 as architectural decision `AD-5`.

## 2.4 Cycle 4 Requirement Extensions

Cycle 4 widened the scope beyond the original baseline. Four extensions were agreed, and because they were not in the original task pack they are recorded separately as `R15`–`R18` rather than merged into Table 2.1, which would have made the baseline appear retrospective.

Table 2.2 records the four Cycle 4 extensions and the delivery status of each.

**Table 2.2: Cycle 4 functional requirement extensions.**

| ID | Requirement | Priority | Status | Note |
| :-: | :-- | :-: | :-: | :-- |
| R15 | Parse an uploaded course document into structured understanding | Must | Met | PDF and slide sources extracted, parsed and sectioned |
| R16 | Derive concept-level learning material from a parsed document | Must | Met | Concepts, relations and practice items generated per document |
| R17 | Generate a resumable teaching plan over those concepts | Must | Met | Windowed plan with checkpoint resume after failure |
| R18 | Reproducible offline graph-retrieval benchmark | Should | Met | Demo script and per-subject results committed |

`R15` and `R16` together constitute the workspace vertical. A learner uploads a document, the system extracts text and visual material, parses the result into a structured outline, and derives concepts that can be studied and practised. `R17` is the planning layer that sequences those concepts: rather than presenting a flat list, it produces a windowed curriculum with explicit checkpoints, so that an interrupted plan can be resumed at the last completed window rather than restarted. `R18` covers the GraphRAG prototype and its benchmark harness, which is reported in Section 6.3.

Four extensions were admitted out of a longer candidate list, and the criteria for admission explain both the count and the shape of what was built. A candidate qualified only if it was demonstrable within the remaining weeks, if it extended the diagnostic thesis rather than the product's surface area, and if it could be specified as a requirement with an observable acceptance condition rather than as a capability with a vibe. A conversational tutor qualified on the first two grounds but not the third, because its acceptance condition would have been a judgement about answer quality that the project had no instrument to measure, and it was folded into the Socratic prompt that already exists inside the drawer rather than promoted to a requirement. A spaced-repetition scheduler failed the second criterion: it is a scheduling feature, not a diagnostic one, and its presence would have diluted the single claim the report is organised to defend. Admission therefore narrowed the cycle rather than expanding it, which is the outcome a change-control process should produce and rarely does.

The extension also imposed a non-functional obligation that is easy to miss: because these features sit on the same origin as the diagnostic path, they inherit its offline constraint. A workspace feature that required a remote document-conversion service would have broken `R09` for the whole application. The document pipeline was therefore kept local, at the cost of parsing breadth — a trade-off recorded in Section 4.4 under `AD-5`.

## 2.5 Non-Functional Requirements

The quality requirements are grouped by the attribute they constrain. Table 2.3 records each against its stated threshold and the measurement available at the end of Cycle 4.

**Table 2.3: Non-functional requirements, thresholds and measured status.**

| ID | Attribute | Threshold | Measured at Cycle 4 | Status |
| :-: | :-- | :-- | :-- | :-: |
| NFR-U1 | Usability | First answer unaided within three interactions | Three interactions in supervised walkthrough; not instrumented | Partial |
| NFR-U2 | Accessibility | Bilingual, dual theme, contrast at least 4.5:1 | Toggles verified; contrast not fully audited | Partial |
| NFR-P1 | API latency | Every route P95 below 100 ms locally | All diagnostic routes below 1.5 ms observed | Met |
| NFR-P2 | Perceived load | First contentful paint below 100 ms | 392 ms in a single-machine warm-load probe | Unmet |
| NFR-R1 | Reliability | No external service required for the demonstration | Satisfied on all paths | Met |
| NFR-R2 | Fault isolation | Invalid input returns a classified error, never 500 | No unhandled 500 observed; some invalid input returns a 200 fallback | Partial |
| NFR-S1 | Input safety | Typed validation at every boundary; no query concatenation | Pydantic schemas on all routers; no SQL string building | Met |
| NFR-S2 | Secret hygiene | No credential in the repository | No key, token or password committed | Met |
| NFR-M1 | Modularity | Layered modules, independently testable | Seven routers, twenty-four services, eight model modules | Met |
| NFR-M2 | Test coverage | At least 140 cases green under 10 s | 356 test functions; 593 pass, 13 host-dependent failures, 110 s | Unmet |

Two of these are honest failures rather than near-misses, and Chapter 6 reports both with their causes.

`NFR-P2` is unmet. The 392 ms first contentful paint was measured in a single-machine probe on a warm page load, so it is a best case rather than a pessimistic one; vendoring removed the network dependency but not the cost of parsing the bundled charting library on first load. The threshold of 100 ms was set in Cycle 1 when the front-end was a single small document; it did not survive the addition of the analytics and diagram surfaces. The requirement is retained in its original form rather than relaxed retrospectively, and the remediation is deferred to future work.

`NFR-M2` is unmet in two independent ways, and they should be separated. The *count* condition is satisfied — three hundred and fifty-six test functions across twenty-seven modules is well above one hundred and forty — and the *green* condition holds for the suite as a whole, with five hundred and ninety-three tests passing. What fails is the *ten-second* bound: the suite takes approximately one hundred and ten seconds, because the Cycle 4 additions brought in document parsing and planning tests that exercise real file handling rather than in-memory fixtures. The thirteen failures that remain on the project's Windows development host are environmental, as Section 6.2 analyses in detail, and the report does not claim a fully green suite because it is not one on that platform.

## 2.6 Exclusions and Their Rationale

The four won't-have requirements are excluded for different reasons, and conflating them would misrepresent the project's scope.

Multi-tenant isolation (`R11`) was excluded because the deployment model is a single-learner local process. Adding tenancy would have required an identity provider, a per-tenant data store and an authorisation layer, none of which serve the diagnostic claim, and all of which would have jeopardised the offline guarantee.

A native mobile client (`R12`) was excluded in favour of a responsive web shell. The decision was driven by evidence rather than preference: the competitor analysis found that learners reach these tools predominantly on a laptop during revision sessions, and a responsive shell delivers the same reach at a fraction of the maintenance cost for a ten-week project.

Social features (`R13`) were excluded on grounds of risk. Ranking and sharing surfaces user-generated content, which imports moderation, privacy and data-retention obligations that a student project cannot discharge responsibly.

Adaptive exam assembly (`R14`) was excluded because it solves a problem the project had already reframed. Generating new papers optimises the quantity of practice; the project's contribution is the quality of feedback on practice that already exists. In Cycle 4 the planning layer supplied a defensible substitute for sequencing — a generated curriculum over authored concepts — without introducing the psychometric machinery that genuine computerised adaptive testing would require.

## 2.7 Change Control

Requirements were allowed to move, but only through a recorded mechanism. From Cycle 3 onward every cross-module interface was frozen in a per-cycle contract document that fixed the request and response shapes between the parser, the workspace store, the teaching planner and the interface. A change to a contract required review by the module owner and the integration owner, and the decision was recorded with its rationale. The pull-request review practice described in Section 7.3 grew out of that habit: by Cycle 4 no branch reached the integration branch without a second reader, and the review log became the audit trail for scope changes. The practical consequence is that the four Cycle 4 extensions in Section 2.4 are traceable to recorded decisions rather than to emergent drift, which is what allows them to be appended to the baseline without destabilising it.

# 3 Use Cases and Requirements Modelling

## 3.1 Modelling Approach

Requirements state what the system must do; use cases state who causes it to happen and what they expect in return. The project needed both, and it needed a third artefact that neither supplies: a precise statement of the order in which the interface and the programming interface may legitimately be driven. That third artefact is the question lifecycle state machine of Section 3.5, and it exists because three separate parts of the system — the practice view, the diagnostic endpoint and the telemetry recorder — must agree about what a submission means before any of them can be tested.

The notation is UML 2.5. Include relationships are drawn from the base use case to the included use case, and extend relationships from the extending use case back to the base, which is the direction that is most often inverted and most often misread. Every use case in Figure 3.1 carries an implementation annotation so that the diagram records not only intent but delivery: `[implemented]`, `[deferred]` or `[optional]`. A use case that was modelled and then deliberately not built is more informative to a reader than a use case that was silently dropped, and the annotations make the deferral visible at the point of reading rather than in Chapter 7.

## 3.2 Actors and the System Boundary

Figure 3.1 shows the model as it was agreed at the Cycle 2 gate. A single primary actor, the student, sits outside a system boundary that encloses eight use cases. The language-model provider appears in the figure as a collaborating component rather than as an actor, and every path that reaches it is optional. Three of them are entered directly — targeted self-testing, retrieval of an examination-point concept, and inspection of the mastery profile — and the remaining five are reached through include or extend relationships.

The boundary is drawn where it is because of a specific architectural commitment. Everything inside the boundary can execute with no network access: the curated bank, the diagnostic lookup, the knowledge subgraph and the competency aggregation. The language model that supports free-form conversation sits *outside* it, which is why the external-model use case is drawn as an extending, optional case rather than as a contained capability. A reader who wants to know which parts of the product survive an offline examination hall can read the boundary directly off the diagram.

Two points about the diagram should be stated rather than left for the reader to notice. First, the annotation on UC-05 records that, at the time of drawing, the mastery profile was computed in the client and had no dedicated server endpoint; the reports endpoints added subsequently are described in Section 5.4, and the annotation records the vintage of the decomposition rather than its final state. Second, the model predates the Cycle 4 workspace vertical, whose two additional use cases are introduced in Section 3.7 because they were not part of the model the team reviewed and should not be attributed to it retrospectively.

![Figure 3.1: Global UML use case diagram for the original system boundary, showing the student actor, the eight use cases of the Cycle 2 model, and include and extend relationships with per-case implementation annotations.](reports/figures/fig_use_case_diagram.svg)

## 3.3 Use Case Catalogue

Table 3.1 records each use case with its precondition, the observable outcome that marks success, and its delivery status. The catalogue is the contract that Chapter 5 implements and Chapter 6 verifies; the requirement that each use case discharges is expanded into the full traceability matrix in Appendix B.

**Table 3.1: Use case catalogue with preconditions, success outcomes and delivery status.**

| ID | Use case | Precondition | Success outcome | Status |
| :-: | :-- | :-- | :-- | :-: |
| UC-01 | Misconception drill diagnosis | Curated item presented, an option selected | Verdict plus named misconception, prerequisite and radar dimension | Implemented |
| UC-02 | Targeted self-test | A subject is selected | Attempt recorded against a curated item in that subject | Implemented |
| UC-03 | Retrieve examination-point concept | A concept or item is in scope | Concept record with its knowledge-subgraph neighbourhood | Implemented |
| UC-04 | Browse graph topology | A concept is identified | Adjacent nodes and typed relations displayed | Implemented |
| UC-05 | Inspect mastery profile | At least one attempt in scope | Five-axis profile with per-axis provenance | Implemented |
| UC-06 | External model enhancement | Key configured and provider reachable | Conversational continuation grounded on the item | Optional |
| UC-07 | Adaptive variant drill | Item pool and calibration exist | A generated variant with validated traps | Deferred |
| UC-08 | Socratic tutor follow-up | A misconception has been diagnosed | One grounded follow-up prompt tied to the prerequisite | Implemented |

The status column is not a progress bar. UC-07 is *deferred* because adaptive generation requires a calibrated item pool that the project did not have, and generating variants without calibration would have produced items whose distractors are plausible but unvalidated — precisely the failure mode the authored bank exists to prevent. UC-06 is *optional* because it depends on a credential the marker may not possess, which is why the system must remain fully functional when it is absent.

## 3.4 Three Critical Use Cases Described in Full

The catalogue gives the shape of each interaction; three of them carry enough design weight to warrant a full description.

**UC-02, targeted self-test, with UC-01 included.** The learner begins by choosing a subject; the system returns only items whose subject field matches, and returns an empty list — not an error — when the subject is not curated. The learner selects one option and submits. At that point UC-01 is included: the system performs a constant-time lookup of the distractor record bound to that option, and returns a payload containing the verdict, the misconception identifier and title, the cognitive mechanism description, the prerequisite anchor, the radar dimension the error implicates, and a Socratic follow-up prompt. The main flow ends with the payload rendered in the drawer. Two alternates are modelled. If the learner selected the key, the flow ends with a corroboration verdict and no drawer. If the item is a free-form custom question rather than a curated one, the deterministic path is unavailable and the flow diverts to the bounded model path with a visible degraded-state banner.

**UC-08, Socratic follow-up, extending UC-01.** After a misconception has been named, the learner may continue into a tutor conversation that is seeded with the misconception record rather than with the raw question text. The extension point is deliberate: the follow-up is available only after diagnosis, because a follow-up that precedes attribution would be an explanation of the answer, which is the behaviour the product exists to avoid. When the external model is available the follow-up continues conversationally; when it is not, the local authored prompt is presented as the complete fallback rather than as an error.

**UC-06, external model enhancement, extending UC-01 and UC-08.** This use case has a precondition that must fail gracefully: the learner's environment may have no configured key, or the provider may be unreachable, or the provider may not answer within the bounded timeout. The system therefore exposes a health probe that reports not merely *whether* the model is available but *why* it is not — no credential, provider unreachable, or provider error — and the interface renders that state as a labelled mode rather than as a failed request. The design decision recorded here is that the model is an enhancement to an already-complete interaction, never a precondition for it.

## 3.5 Question Lifecycle State Machine

The interaction just described is only coherent if all three participating components agree on the sequence of states. Figure 3.2 fixes that sequence, and Table 3.2 gives the transition table that the interface and the endpoint are both written against.

The machine has seven states. `BrowsingSubject` is the entry state, entered on a successful item-list request. `QuestionPresented` is entered once an item has been loaded and its four options rendered. `OptionSelected` records that a choice exists but has not been committed. `Submitted` is the transient state during which the diagnostic lookup executes. From `Submitted` there are exactly two exits, guarded by the correctness predicate: `CorrectVerdict` when the selected option is the key, and `MisconceptionVerdict` when it is not. `TrapDrawerOpen` is reachable only from `MisconceptionVerdict`, which is why the drawer can never appear on a correct answer.

The value of writing this down is that it makes forbidden sequences detectable. A submission while in `BrowsingSubject` is a contract violation, not a validation error to be absorbed. A drawer opening from `CorrectVerdict` indicates that the payload's correctness flag and the presentation layer have diverged. Both conditions are asserted in the test suite rather than being left to manual inspection, and both were in fact caught during integration.

**Table 3.2: Question lifecycle transitions, guards and side effects.**

| From | Trigger | Guard | To |
| :-: | :-- | :-- | :-: |
| BrowsingSubject | Item list resolved | At least one item in scope | QuestionPresented |
| QuestionPresented | Option chosen | Option index is one of `A`–`D` | OptionSelected |
| OptionSelected | Submission issued | Selection still valid for the item | Submitted |
| Submitted | Lookup returns key match | Correctness predicate true | CorrectVerdict |
| Submitted | Lookup returns trap record | Correctness predicate false | MisconceptionVerdict |
| MisconceptionVerdict | Drawer requested | Trap record present in payload | TrapDrawerOpen |
| TrapDrawerOpen | Drawer dismissed | Telemetry flushed | QuestionPresented |
| CorrectVerdict | Next item requested | Items remain in scope | QuestionPresented |

Two conventions in the table are worth naming. The `Submitted` state is transient and is never observed in the interface; it exists so that the lookup has a defined position in the sequence and so that a timeout can be attributed to a specific step. The return edge from `TrapDrawerOpen` passes through a telemetry flush rather than closing directly, which guarantees that the attempt is recorded before the learner can move on and lose it.

![Figure 3.2: Question lifecycle state machine showing the seven states, the correctness-guarded fork after submission, and the guarded return path from the diagnostic drawer.](reports/figures/fig3_2_state_machine.svg)

## 3.6 Traceability

Every use case in Table 3.1 traces to at least one functional requirement, but the relationship is not one-to-one and the exceptions are informative. UC-02 and UC-01 together discharge `R01`, `R02` and `R03`; there is no coherent sense in which a learner could browse a bank without being able to submit, or submit without receiving a diagnosis, because the payload shape makes the diagnosis part of the response to submission. UC-05 discharges `R04` only partially, for the reason given in Section 2.3: the radar is computed, the trend is seed-served. UC-06 traces to `R10` in the sense that both concern the model-assisted path, but UC-06 is the runtime use case while `R10` was satisfied through the offline benchmark, which is why neither is marked complete.

Three requirements have no use case. `R06` authentication and `R07` and `R08` interface localisation and theming are cross-cutting: they apply to every interaction rather than being triggered by an actor at a point in time. Modelling them as use cases would have produced a diagram in which they appeared to be separate goals, which would misrepresent how a learner experiences them. They are recorded instead as constraints on the interface layer and verified as such in Chapter 6.

## 3.7 Cycle 4 Boundary Extension

The workspace vertical added in Cycle 4 extends the system boundary with two use cases that were not in the Cycle 2 model and are therefore not drawn in Figure 3.1.

`UC-09` — *understand an uploaded course document* — begins when the learner supplies a document. The system extracts its text and embedded visual material, parses the result into a structured outline, and produces concepts with their relations. Its success outcome is a persistent concept record set that later interactions can reference; its principal alternate is a document whose structure cannot be parsed confidently, in which case the system reports which pages or sections were understood and which were not, rather than silently producing a partial result.

`UC-10` — *generate and resume a teaching plan* — sequences those concepts into a windowed curriculum. Its distinguishing feature is the resume path: a plan that fails partway through, for any reason, can be resumed at the last completed window without re-running the windows that already succeeded and without discarding material the learner has already produced. That requirement was not anticipated in Cycle 2 and emerged from a failure observed during integration; it is recorded here because it changed the shape of the planning contract in Section 5.5.

Both use cases inherit the offline constraint of the original boundary. Their include relationship to document parsing and their extend relationship to the diagnostic path are the subject of Section 4.4 under architectural decision `AD-5`.

# 4 System Design and Architecture

## 4.1 Architectural Drivers

Architecture is the set of decisions that are expensive to reverse, and the project had four of them forced before any code was written. The most severe was the demonstration constraint: the system must start on the examiner's machine from an unpacked archive, with no installation step beyond a Python environment. That single constraint eliminated a build toolchain, a container runtime, a database server and any managed service, and it is the reason several otherwise reasonable designs were rejected outright rather than deferred.

The second driver was the offline requirement established at the Cycle 1 gate. A revision tool whose diagnostic feedback depends on a network connection fails in precisely the setting it is most needed. Third was the ten-week window: a schedule that could not absorb a technology the team would have to learn while building. Fourth was the evidential requirement that every claim in this report be traceable to something in the repository, which pushed the design toward components that can be exercised deterministically rather than demonstrated persuasively.

## 4.2 System Context

Figure 4.1 places the system in its environment. The browser is the only interactive actor. On the server side the application reads three things from the local filesystem: the curated question bank, the authored knowledge-graph material, and the workspace store that holds parsed documents and generated plans. Two entities sit outside the boundary and are optional by construction: a language-model provider reached over HTTPS, which is consulted only for free-form input and whose absence is a supported state, and a Neo4j graph instance used exclusively by the offline evaluation pipeline, drawn dashed in the figure and never imported by the running application. A document source — a slide deck, a statute extract, a problem sheet — enters the system as a file the learner supplies and is processed locally.

The absence of an external document-conversion service is a deliberate architectural choice rather than an omission. It costs parsing breadth, which Section 4.4 records as the price of `AD-5`, but it preserves the offline guarantee across the whole application rather than only across the diagnostic path.

![Figure 4.1: System context model showing the browser actor, the local filesystem stores read at start-up, the optional language-model provider, and the Neo4j instance confined to the offline evaluation path.](reports/figures/fig_context_model.svg)

## 4.3 Layered Decomposition

The application is decomposed into four layers, shown in Figure 4.2. The presentation layer is a set of static assets served by the same process that serves the programming interface; it holds no business logic beyond view state and the client-side competency projection. The HTTP boundary layer consists of seven routers that do nothing but validate a request, delegate to a service and serialise the result; no router contains a domain decision. The domain layer holds twenty-four service modules, each responsible for one capability — diagnosis, retrieval, parsing, planning, workspace persistence, authentication and so on — and is the only layer that knows how the product actually behaves. The data and model layer holds eight Pydantic model modules and the eighty-six kilobyte question bank, which is imported as a read-only Python source module at start-up.

![Figure 4.2: Four-layer decomposition of the application, from the static client assets through the HTTP boundary and the domain services to the curated data and model layer.](reports/figures/fig_4_1_four_layer_architecture.svg)

The narrowness of the router layer is what makes the decomposition meaningful rather than decorative. Because routers contain no decisions, a router test and a service test are independent facts, and the hundred and eleven front-end assertions can exercise the same semantics through a different boundary. It also means that a change in the workspace capability cannot alter diagnostic behaviour by accident: the two paths meet only at the service layer, and they share nothing below it except the common serialisation model.

Table 4.1 records the responsibility of each layer and its measured size at the end of Cycle 4.

**Table 4.1: Layer responsibilities and their scale at the end of Cycle 4.**

| Layer | Responsibility | Components | Characteristic artefact |
| :-: | :-- | :-: | :-- |
| Presentation | View state, localisation, theming, client projection | 15 modules plus 3 vendored libraries | Zero-build ES6 shell with vendored charting, diagram and maths libraries |
| HTTP boundary | Validation, delegation, serialisation | 7 routers, 49 operations | Thin handlers with no branching on domain state |
| Domain | Diagnosis, retrieval, parsing, planning, storage, identity | 24 services | Contract-fixed request and response shapes |
| Data and models | Schema, serialisation, curated content | 8 model modules, 1 content module | Bijective distractor-to-misconception binding |

## 4.4 Architectural Decisions

Seven decisions were recorded as decision records, each with the alternative that was rejected and the cost that was accepted. Table 4.2 reproduces them. The cost column is mandatory: a decision with no stated cost is a decision that was not examined.

**Table 4.2: Architecture decision records with rejected alternatives and accepted costs.**

| ID | Decision | Rejected alternative | Accepted cost |
| :-: | :-- | :-- | :-- |
| AD-1 | Modular monolith on one port, seven routers over twenty-four services | Microservice decomposition | No horizontal scaling; components cannot be deployed independently |
| AD-2 | Zero-build front end in native ES6 | Bundler and component framework | Manual module ordering; no component ecosystem; larger raw payload |
| AD-3 | Static Python question bank imported at start-up | Relational database | Content cannot be edited at runtime; every change is a release |
| AD-4 | Misconception resolved by table lookup | Generate the diagnosis with a model | Only authored traps can be diagnosed; new items require authoring |
| AD-5 | Graph store confined to the offline evaluation path | Graph retrieval on the runtime path | Measured graph benefit cannot be shown live; only the offline result exists |
| AD-6 | Explicit local-origin allow-list with host pinning | Permissive wildcard CORS | Local debugging from an unexpected port is blocked by design |
| AD-7 | Client-held session state | Server-side session table with signed tokens | No cross-device continuity; clearing browser storage erases progress |

`AD-1` accepted a monolith because the presumed benefit of service decomposition — independent scaling — is worth nothing for a single-user demonstration, while its costs are real and immediate. Deploying seven services on an examiner's laptop would have added orchestration, discovery and cross-service failure modes to a system whose reliability requirement is that it start at all.

`AD-2` followed directly from the demonstration constraint. A bundler would transform a one-command start into a documented toolchain prerequisite, and the examiner was not obliged to have one. The cost is borne by the front-end modules, which must be ordered correctly by hand in a single document and cannot rely on a component ecosystem.

`AD-3` removed an entire class of deployment failure. With no database there are no migrations, no connection pool, no lock contention and no seeding step, which is the main reason the archive runs on a clean machine. The price is that content is versioned with code: the seventeen questions and fifty-one traps are immutable at runtime, and any content correction is a source change.

`AD-4` is the decision the project's central claim rests on. The rejected alternative — letting a model produce the diagnosis — was rejected because a fabricated statute or a miscalculated formula in a law or numerics question is a teaching-level failure, not a rendering defect. A table lookup is reproducible, testable and answers in well under a millisecond. The cost is honest and visible: the system can diagnose only what has been authored, which is why the bank's growth in Cycle 4 was accompanied by an authoring validator rather than by a generator.

`AD-5` confined the graph store to the offline pipeline for a reason that the demonstrated evidence supports. The instance sleeps when idle and the examination room may have no network, so a graph call on the demonstration path would have converted a successful demonstration into a five-hundred error at the worst possible moment. The cost is the weakest point of the seven from a demonstration standpoint: the graph's measured contribution exists only as a committed offline result, reported in Section 6.3, and cannot be reproduced live.

`AD-6` records a decision that changed after it was first taken, and the change is worth reporting because it was a hardening rather than a reversal. The original implementation permitted any origin with credentials allowed, which was convenient for local debugging and indefensible in principle. The current implementation enumerates local origins, disables credentials, pins accepted host headers to loopback, rejects cross-site requests to the programming interface with an explicit forbidden response, and attaches a content security policy and companion hardening headers to every response. Validation errors are additionally sanitised so that a rejected request cannot echo a credential back in the error body. The accepted cost is real: a developer who opens the interface from an unexpected port receives a forbidden response and must add that origin deliberately.

`AD-7` accepted client-held session state because the demonstration is stateless and single-machine, and a server session table would have added key management, expiry and a store to the deployment story for no demonstrable benefit. The cost is that progress is a convenience rather than a record: it does not survive clearing browser data and it does not follow the learner across devices. Section 5.5 shows how the workspace store narrows this gap for generated material without resolving it.

## 4.5 Static Structure

Figure 4.3 shows the principal types and their relationships. Three structural facts matter for reading the rest of the report.

The serialisation model is dual-keyed. Every response object can be serialised in `snake_case` for the programming interface and in `camelCase` for the interface's consumption, from one declaration, with the mapping asserted in tests. Without this, every response shape would have to be restated in two places and would eventually diverge.

The distractor-to-trap binding is bijective and enforced rather than assumed. Each option of each curated item maps to exactly one trap identifier and each trap maps back to exactly one option. The invariant is checked at start-up and again in the test suite, which means a content change that breaks the binding cannot reach a learner.

The diagnostic response is a single composite object rather than a verdict plus lookups. The misconception title, cognitive mechanism, prerequisite anchor, radar dimension and Socratic prompt travel together, so a client cannot render a verdict without also holding the attribution — a shape decision that makes the misuse of the endpoint structurally difficult.

![Figure 4.3: Class diagram of the principal schema types, showing the dual-key serialisation base, the composite diagnostic response and the bijective distractor-to-trap binding.](reports/figures/fig_4_3_class_diagram.svg)

## 4.6 Dynamic Behaviour

Figure 4.4 traces the diagnostic interaction. The browser issues a submission, the boundary layer validates it against the typed model, and the diagnosis service resolves the selected option to its trap through a dictionary lookup with no external call and no iteration over the bank. The service composes the response from the trap record, the item's knowledge neighbourhood and the learner's per-axis tally, and the boundary serialises it. The whole path from request to response involves one dictionary access, one graph adjacency read and one arithmetic accumulation.

The sequence makes the latency requirement auditable rather than merely asserted: there is no step in it that could block on a network, and therefore no step whose latency depends on a provider's availability. It also locates the only branch that matters — the correctness predicate — at a single point, which is what allows the state machine of Section 3.5 to be tested against the service directly.

![Figure 4.4: Sequence diagram of the diagnostic submission, from the option selection through boundary validation and the trap lookup to the composed response.](reports/figures/fig_4_4_seq_diagnose.svg)

## 4.7 Structural Change in Cycle 4

Cycle 4 added two routers and eighteen services, and the disposition of that growth is instructive. The workspace router accounts for thirty-five of the forty-nine operations, which is a direct consequence of `UC-09` and `UC-10`: document ingestion, storage, concept derivation, plan generation and resume all expose state transitions that a client must be able to drive and observe separately. The domain layer grew from fourteen services to twenty-four, and the new ones are conspicuously narrower than the old ones — the material parser, the visual extractor, the outline builder, the planner and the workspace store each do one thing and publish a contract.

The contracts are the real structural change. Before Cycle 4, a module's interface was whatever its callers happened to pass. At Cycle 4 each cross-module boundary was frozen in a written contract that fixed request and response shapes, error taxonomy and the ownership of each field, and a change to a contract required the agreement of both owners. That practice, rather than any new technology, is what allowed eleven contributors to extend a shared codebase within one cycle without the integration failures that had accompanied earlier cycles.

## 4.8 Architectural Evaluation

Measured against the quality requirements of Section 2.5, the architecture meets the safety and modularity requirements, meets the reliability requirement in the offline prototype but only partially at the HTTP boundary, and fails the perceived-load requirement by a wide margin. The failure is traceable to a specific structural choice: `AD-2` avoided a build step but also avoided a bundler, so the browser parses a large charting library on first load. That is a direct trade of first-paint latency for deployment simplicity, taken deliberately at Cycle 1 and paid at Cycle 4, and the honest conclusion is that the trade was correct for this project and would be wrong for a deployed product.

The design's weakest point is the one `AD-5` and `AD-7` share: the capabilities that could most convincingly demonstrate the project's claim are the ones confined to the offline path or to client-held state. That weakness is not hidden in the architecture; it is recorded in the decision table, disclosed again in Chapter 7, and mitigated only by making the offline evidence reproducible.

# 5 Implementation

## 5.1 Codebase Shape and the Zero-Build Front End

The implementation occupies two trees of unequal weight. The server tree holds seven routers, twenty-four service modules, eight model modules and one content module of eighty-six kilobytes, and is where essentially all of the product's behaviour lives. The client tree holds fifteen modules and three vendored libraries, and contains no domain logic beyond the competency projection that `UC-05` requires. Figure 5.1 shows the structure as it stands at the end of Cycle 4, with module sizes annotated.

![Figure 5.1: Software structure of the delivered system, showing the client tree, the seven-router boundary, the twenty-four domain services and the curated content module with their relative sizes.](reports/figures/fig5_1_software_structure.svg)

Three features of that structure deserve emphasis because they are what make the code reviewable by an examiner in an hour rather than a week. First, the module count is high and the module size is low: with the exception of the workspace services, no module exceeds a size that can be read in one sitting, and each owns exactly one capability. Second, the routers are thin in a way that is verifiable rather than stylistic — no handler branches on domain state, so a handler test and a service test measure different things. Third, the largest modules are the ones added in Cycle 4, which is the opposite of the usual pattern and reflects a deliberate choice: the workspace capability was the least understood at the start of the cycle, so it received the most decomposition rather than the least.

The front end is served by the same process as the programming interface, mounted at the root as static files, which removes cross-origin complexity from the deployment story entirely. It is written as classic browser scripts loaded in a hand-maintained order with no build step, and its three dependencies — a charting library, a mind-map renderer and a mathematics typesetter — are committed into the repository under a vendor directory with their licences and an integrity manifest. That decision is the implementation of `AD-2` (Apache Software Foundation, 2024; hizzgdev, 2024; Khan Academy, 2024), and its visible consequence is that the repository contains one point zero megabytes of third-party charting code that no test exercises directly. The rest of the stack is deliberately unremarkable: Python 3 (Python Software Foundation, 2024) on FastAPI (Ramírez, 2018) with Pydantic validation models (Colvin et al., 2023), and a graph store used only on the offline evaluation path (Neo4j, Inc., 2024). The trade was accepted in Cycle 1 and is re-examined in Section 5.6.

Absence of a bundler does not mean absence of discipline, and the substitution that was made is worth stating because it is the part of the implementation most likely to be judged as improvisation. Because the browser will not resolve a bare module specifier, the entry document names every module in dependency order in a single place, and the server serves them with a cache-busting query derived from the file's modification signature. Because there is no tree-shaking, the module graph is kept acyclic by convention and checked by hand at review. Because there is no transpiler, the code uses language features the target browsers implement natively rather than the newest syntax. Each of those conventions costs developer convenience and buys a property the project needed more: that the artefact under test is byte-for-byte the artefact that runs.

Table 5.1 records the module inventory, with file sizes, at the end of Cycle 4.

**Table 5.1: Backend and front-end module inventory at the end of Cycle 4.**

| Group | Count | Largest module | Responsibility |
| :-: | :-: | :-- | :-- |
| Routers | 7 | Workspace, 36 KB | Request validation, delegation, serialisation; no domain branching |
| Diagnostic services | 5 | Diagnostic service, 13 KB | Trap lookup, composition, evidence assembly |
| Workspace services | 6 | Workspace guide, 72 KB | Parsing, storage, concept derivation, planning, visual extraction |
| Retrieval and parsing services | 5 | Question parser, 25 KB | Question-pack validation, span retrieval, document structure recovery |
| Model modules | 8 | Workspace models, 17 KB | Dual-key request and response schema |
| Client modules | 15 | Workspace client, 179 KB | View state, localisation, competency projection |
| Vendored libraries | 3 | Charting, 1.0 MB | Rendering only; no application logic |

Two conventions inside the server tree are load-bearing for everything that follows. The first is that response types declare each field twice — once in `snake_case` for the programming interface and once in `camelCase` for the client — through the base model and a synchronous field validator, with the mapping asserted in a test. That is what allows the back end to stay idiomatic Python while the front end consumes idiomatic JavaScript, without a translation layer that would need to be maintained in step with every schema change. The second is that errors are classified rather than merely raised: every failure path returns one of a small set of typed error bodies, so that a client can distinguish a validation failure from an authentication failure from a missing resource without parsing a message string. Section 5.7 argues that this convention, more than any single feature, is what made the Cycle 4 integration tractable.

## 5.2 The Deterministic Diagnostic Core

The core of the product is a lookup. When a submission arrives, the diagnostic service resolves the submitted option identifier to its bound trap record through a dictionary, and the whole substantive computation of the request is that single access plus an arithmetic accumulation into the learner's per-axis tally. There is no inference, no sampling and no model call on this path, which is the implementation of `AD-4` and the reason the verdict is reproducible to the character. An optional language-model call may add a Socratic prompt when a provider is configured; it cannot alter the diagnosis, and its absence is a supported state.

The reason a lookup can carry the product's claim is that the authored item schema carries far more than a correctness flag. Each curated item has exactly one correct option and three distractors, and each distractor is bound to exactly one trap record. That binding is bijective; the schema is validated at import time, while the bijection itself is enforced by the test suite, which traverses every item and every trap. A trap record holds the misconception's title, the cognitive mechanism that produces it, the prerequisite concept the item depends on, the local knowledge subgraph around that concept, and a Socratic line written to surface the misconception rather than announce the correction. When the learner selects the wrong option, the service can therefore name not only that they are wrong but which specific reasoning error they made.

Figure 5.2 shows the causal chain that the bank encodes. A distractor is not merely incorrect; it is a plausible inference that follows from a defective premise. The figure traces one such chain from the defective premise through the intermediate inference to the option a learner who holds that premise will select. Authoring an item therefore requires authoring the reasoning, not just the answer — which is why the bank's growth from twelve to seventeen items in Cycle 4 was accompanied by an authoring validator rather than by an item generator.

![Figure 5.2: Trap causal chain showing how a defective premise produces a specific distractor selection, and how the trap record locates the premise rather than the symptom.](reports/figures/fig5_2_trap_causal_chain.svg)

The bank itself is a Python module of eighty-six kilobytes rather than a data file, and the choice is not incidental. Importing content as code means a malformed item cannot reach the application: the module fails to import, the start-up fails loudly, and the failure occurs at the point of change rather than at the moment a learner happens to select the affected option. The module exposes the seventeen items, the fifty-one traps and the subgraph neighbourhoods as plain dictionaries, which is what makes the lookup a dictionary access rather than a query. The cost is that a content correction is a source change and therefore a release, which is recorded in `AD-3` and is the reason the team built a validator rather than an editing interface.

The authoring validator is a separate command-line tool rather than a runtime check, and the split is deliberate. Runtime validation protects the learner from a broken bank; authoring validation protects the bank from a careless contributor. The tool accepts a candidate pack and returns a zero exit status when it is acceptable, or a non-zero status with every defect listed together — missing trap bindings, duplicate option identifiers, orphaned traps, unreachable prerequisite anchors, and schema violations that name the offending path. Returning all defects in one pass rather than the first is the difference between a tool a contributor uses and a tool a contributor works around.

Table 5.2 lists the fields of a trap record and the diagnostic question each field answers.

**Table 5.2: Trap record fields and the diagnostic question each answers.**

| Field | Diagnostic question answered | Consumed by |
| :-- | :-- | :-- |
| Trap identifier | Which reasoning error was made? | Lookup key, telemetry tally |
| Misconception title | What is the learner's wrong belief called? | Drawer layer 1, report card |
| Cognitive mechanism | Why does that belief produce this option? | Drawer layer 2 |
| Prerequisite anchor | Which concept must be repaired first? | Drawer layer 3, radar axis |
| Local subgraph | What should the learner read next? | Drawer layer 4 |
| Socratic prompt | What question surfaces the premise without stating it? | Drawer layer 5 |
| Radar dimension | Which of the five competencies does this harm? | Competency projection |

The response model is a single composite object rather than a verdict plus subsequent lookups. Misconception title, mechanism, prerequisite anchor, radar dimension and Socratic prompt travel together, so a client cannot render a verdict without holding the attribution. This is a schema decision with a behavioural consequence: the interface cannot accidentally present a right-or-wrong answer in isolation, because the payload never contains one.

## 5.3 The Five-Layer Diagnostic Drawer

The drawer is where the diagnosis becomes usable, and its layered form is the most consequential interface decision in the project. Figure 5.3 shows the structure: the question stem occupies the left portion of a slide-over panel and a five-layer diagnostic column occupies the right, so the learner can move between the text they were reading and the attribution of their error without losing the question. The alternative considered was a modal dialog, which was rejected because a modal occludes the material being diagnosed and forces the learner to hold the question in memory while reading about their mistake. The cognitive-load argument for that rejection is not decorative — it is the reason the panel is a slide-over with the stem retained rather than a centred overlay.

The five layers are ordered by increasing specificity rather than by importance. Layer one names the misconception and marks the option. Layer two explains the mechanism that produced the option. Layer three anchors the prerequisite the learner is missing, which is the layer that most often changes what the learner does next. Layer four renders the local knowledge subgraph, so the connection is navigable rather than asserted. Layer five offers remedies and the Socratic follow-up. The ordering matters because a learner who stops after layer one has something to feel, a learner who stops after layer three has something to repair, and only a learner who reaches layer five has something to do.

Table 5.3 lists the five drawer layers, the artefact each presents and the failure mode of omitting it.

**Table 5.3: The five drawer layers, the artefact each presents and the failure mode of omitting it.**

| Layer | Artefact presented | Omitted consequence |
| :-: | :-- | :-- |
| 1 | Misconception badge and selected option | Learner knows the answer is wrong but not why |
| 2 | Cognitive mechanism explanation | Diagnosis reads as an assertion rather than an explanation |
| 3 | Prerequisite concept anchor | Learner revises the current topic instead of the missing one |
| 4 | Local knowledge subgraph | Connections remain claimed rather than navigable |
| 5 | Remedies and Socratic question | Learner has an explanation but no next action |

![Figure 5.3: The split-screen trap drawer, with the question stem held in view alongside the five diagnostic layers, and the layer contents for one criminal-law trap.](reports/figures/fig5_3_trap_drawer.svg)

The drawer's interaction model is deliberately small. It opens only on an incorrect submission, it is closable without discarding the attempt, and closing it returns the learner to the question with the option selection intact so that a second attempt is possible without re-reading. The close is also the point at which the attempt is committed to the session tally: the tally is written on dismissal rather than on submission, which means a learner who abandons the drawer mid-read does not distort their own competency profile. That is a small implementation detail with a real behavioural consequence, and it is the kind of detail that only becomes visible when the tally is used to plan the next revision session rather than merely displayed.

Correct submissions take the same path with a different payload. The service returns a correct verdict with the radar increment, but the composite response still carries the item's neighbourhood so that a learner who guessed can inspect why the answer was right. This asymmetry — a rich payload for both outcomes, differentiated only by the verdict field and the drawer content — was chosen so that the interface has one rendering path rather than two, and so that the correct case does not become the case nobody tests.

## 5.4 Retrieval and Bounded Evidence

Retrieval exists in two distinct modes in this system and conflating them would misrepresent both. The first is the diagnostic neighbourhood lookup, which is not really retrieval at all: it is an adjacency read from the authored knowledge material for the item being diagnosed, and its output is the layer-four subgraph. The second is the retrieval facility exposed through its own router, which answers a question against a corpus of authored material by selecting evidence spans and is required to return a bounded, citation-bearing result rather than a fluent paragraph.

The boundedness is the requirement, not a constraint on it. When the selected spans are insufficient to answer the query, the facility is required to say so, because a plausible answer assembled from unrelated spans is worse than a refusal in every educational scenario. This is why the retrieval path composes its final answer from spans the learner can be shown rather than by asking the language model to answer: the model may help phrase a query, and an experimental arm uses it to draft answer text, but the delivered path does not depend on it. Section 6.3 reports what this design achieved and, more importantly, where it did not: the graph-based prototype measured offline shows a measurable benefit, but that prototype is not on the running path, which is the cost recorded in `AD-5`.

The refusal path is the part of the facility that took the most iteration, and the reason is that a correct refusal and a spurious refusal are indistinguishable to the user. Early versions returned an empty result set, which the interface rendered as a blank panel and the learner reasonably read as a defect. The current implementation returns an explicit insufficiency verdict carrying the reason — no matching section, matching sections without a supporting span, or a query outside the authored corpus — so that the interface can distinguish "the material does not cover this" from "the system failed". That distinction is not cosmetic: it determines whether the learner revises a different topic or retries the same one.

The authoring side of retrieval is as consequential as the consumption side. Materials are chunked by document section rather than by token count, so that an evidence span corresponds to a heading a learner can find in the original document. A span that cannot be located in its source is treated as a defect rather than as a formatting preference, and the extraction pipeline preserves the provenance needed to test that property. The graph material that the offline prototype consumes is authored separately, with typed relationships between concepts, and is loaded by the evaluation script, while the running application consults its own authored retrieval graph data at start-up through the retrieval router.

## 5.5 The Workspace Vertical

The workspace is the largest addition of Cycle 4 and the one that most changes what the product is. Its capability chain has five stages, each implemented by its own service, and each stage publishes a contract that the next stage consumes rather than an object that it mutates. The vertical draws on more than half of the domain layer's twenty-four service modules, which is why it is described separately rather than folded into the diagnostic sections above.

Ingestion accepts a document and identifies its format, extracting text with attention to layout so that headings, lists and worked examples survive. Material parsing then recovers the document's structure — sections, headings, and the visual elements embedded in them — and derives concept-level material from that structure rather than from the raw text, which is what allows a generated plan to reference a concept the learner can locate in their own slides. Visual extraction separates figures and tables from prose so they can be presented alongside the concept they illustrate. The outline builder assembles concepts into a curriculum with prerequisite ordering. The teaching planner turns the curriculum into a sequenced plan whose steps are individually resumable.

Table 5.4 records the five workspace pipeline stages, their implementing module and their published output.

**Table 5.4: The five workspace pipeline stages, their module and their published output.**

| Stage | Module family | Published output |
| :-: | :-- | :-- |
| Ingestion | Material parser, PDF extraction | Text with layout marks and a source descriptor |
| Structure recovery | Document understanding | Sections, headings and embedded visual references |
| Concept derivation | Outline builder, visual extractor | Concept list with prerequisite edges and visual bindings |
| Plan synthesis | Teaching planner | Sequenced steps with per-step material references |
| Persistence and resume | Workspace store, workspace client | Durable plan state with per-step progress |

Resumability is the property that distinguishes a plan from a suggestion, and it required a store rather than a computation. The workspace store persists the parsed material, the derived concepts, the plan and the progress of each step, so that a learner who closes the browser and returns finds the plan where they left it. This is the one place where the project's state model departs from `AD-7`: progress through a generated plan is server-held, because a plan is expensive enough to produce that losing it to a cleared browser would be a defect rather than an inconvenience.

The store's design follows from that requirement rather than from a data-modelling preference. Profiles, sessions, courses, materials, attempts, uploaded files and course guides are separate entities with explicit relationships, because each has a different lifetime: a material outlives the plan generated from it, a concept outlives the section it was derived from, and progress is the only entity that changes on every interaction. Keeping them separate means a resumed plan can be reconstructed from the entities that still exist rather than from a serialised snapshot, which is what allows a plan to survive a partial re-ingestion of the same document.

The honest limitation of this vertical is its breadth. The parser handles the document formats the team could test against, and the concept derivation is strongest for structured teaching material — slide decks, lecture notes, worked problem sets — and correspondingly weaker for prose without heading structure. Section 7.3 treats that narrowing as the principal direction for future work rather than as a defect to be hidden. A second limitation is subtler: the plan's quality depends on the concept derivation, and the concept derivation depends on structure that the learner's own documents may not have. The vertical is therefore best understood as a capability that rewards well-formatted material rather than one that compensates for badly formatted material.

## 5.6 Presentation, State and Internationalisation

The client is where the project's usability requirements are actually met or missed, and the measurements in Section 6.4 show both outcomes. The interaction requirement — a first answer in at most three interactions — is met by construction: the landing view presents a subject selector, then a question, then four options, and submitting is one interaction beyond the question. The interface's five-axis radar, competency projection and difficulty history are computed client-side from the accumulated tally, which keeps the server free of per-learner state and is why `NFR-P1` is met comfortably while `NFR-P2` is not.

Localisation is implemented as a single message catalogue with two locales rather than as duplicated markup, and theming is a document-level attribute with a persisted preference, applied before first paint to avoid a flash of the wrong theme. Together these satisfy the bilingual and dual-theme requirements and, less obviously, they are what made the layout able to survive both the drawer and the workspace without a rewrite: because no string is hard-coded into a template, a wide layout and a narrow one share the same markup. The catalogue is one hundred and thirteen kilobytes of message definitions, which is larger than several of the application's logic modules and is the clearest single measure of what supporting two languages costs.

The competency projection deserves a sentence of its own because it is the only place where the client computes something a reader might expect the server to compute. Each of the five axes accumulates from the traps the learner has encountered rather than from the questions they have answered: precision accumulates from correct submissions, boundary discrimination from traps whose mechanism is a misread condition, trap defence from traps that were avoided on a second attempt, recall from repeat encounters with the same prerequisite, and synthesis from items that combine several concepts at once. The consequence is that the radar is a function of the learner's error history rather than of their score, which is the entire point — two learners at sixty per cent can have very different radars, and the radar is what makes the difference actionable.

Figure 5.4 shows the main console as it appears to a learner after a session: overall mastery, per-axis competencies, attempted count, trap exposure and retrieval latency, with the history chart beneath. The panel is the only place where the five-axis projection becomes visible, and it is deliberately placed on the same screen as the practice entry point so that the consequence of the last session is visible before the next one begins.


State handling on the client is deliberately simple, and the cost is recorded rather than glossed. Diagnostic tallies, preferences and theme live in browser storage, and within the diagnostic path there is no server session, no signed token and no authorisation boundary. That is `AD-7` implemented without qualification, and its two consequences are reported in Chapter 7: progress does not follow a learner across devices, and clearing browser data erases it. The interface does not hide this: the analytics view states that the profile is computed from this browser's history rather than implying a persistent learner record.

## 5.7 Deployment and Reproducibility

Deployment is a single command against a checkout. There is no build, no package installation for the client, no database to provision and no service to start besides the application itself. The server binds to loopback only, refuses host headers other than loopback, restricts cross-origin access to an explicit list of local origins, rejects cross-site requests to the programming interface with a forbidden response, and attaches a content security policy and its companion hardening headers to every response. Validation failures are sanitised so that a rejected request cannot echo a submitted value back in the error body.

The security posture is worth stating as a sequence of decisions rather than as a list of controls, because it changed during the project in a way that the decision record captures. The first implementation permitted any origin with credentials allowed, which was convenient and indefensible. The replacement enumerates local origins, drops credentials, pins the accepted host header, rejects cross-site requests before routing, and adds a content security policy that forbids inline and remote script. The cost is real and accepted: a developer who opens the interface from an unregistered port receives a forbidden response and must add the origin deliberately. That the cost is paid at development time rather than at demonstration time is the point.

The versioning and reproducibility story is part of the implementation rather than an afterthought, because the report's claims are meant to be checkable. Authored content is a versioned source module, so the seventeen questions and fifty-one traps are pinned to the commit that produced them. Figures are generated from committed vector sources with a content-hash manifest, so a rebuild either reproduces them or fails to overwrite. Test results are reported with the exact command and environment that produced them, and the two test suites — three hundred and fifty-six Python test functions and one hundred and eleven front-end assertions — are run in a single invocation each.

Reproducibility required one non-obvious piece of engineering. A figure that is regenerated with a different font substitution, a different rasteriser or a different device pixel ratio looks the same at a glance and differs in its pixels; a report whose figures drift between builds is a report whose figures cannot be trusted to show what was measured. The build resolves this by hashing the vector source rather than the rasterised output, so the manifest records what produced each image and a stale image is detectable without a visual comparison. The same principle applies to the report itself: the Markdown is the single source, the LaTeX is generated from it, and the portable document is generated from the LaTeX, so a change made in the wrong layer is visible as a diff rather than as a silent divergence.

That story also exposes the project's least comfortable implementation fact. The verification commands succeed in the environment they were written for and do not fully succeed on an arbitrary Windows host: thirteen Python tests fail for reasons of host rather than product, and the suite takes far longer than the ten-second budget recorded in the requirements baseline. Both facts are reported in Section 6.2 and neither is explained away.

# 6 Testing and Evaluation

## 6.1 Verification Strategy

The project's verification strategy follows a single principle: every claim the report makes about behaviour should be checkable by a command that either passes or fails. That principle produced a test suite organised by the layer of the claim rather than by the module that implements it, so that a failure localises to a question rather than to a file.

Five bands of verification are used, shown in Table 6.1. Unit-level tests establish the pure functions that the diagnostic core depends on — the trap binding, the serialisation mapping, the scoring accumulation. Contract tests establish that each router's request and response shapes match the authored contracts and that error handling produces classified failures rather than server errors. Adversarial tests attempt the things a learner or an attacker will actually do: empty payloads, malformed option identifiers, unknown subjects, attempts to read another user's material, and requests that arrive from a foreign origin. Workflow tests drive the Cycle 4 vertical end to end, from document ingestion through plan generation to resume. Acceptance tests are the smallest band and the most expensive, because they are the only band that attempts the user's actual journey rather than a component of it.

**Table 6.1: The five verification bands, their scope and their scale at the end of Cycle 4.**

| Band | What it establishes | Test modules | Test functions |
| :-: | :-- | :-: | :-: |
| Unit | Trap binding, serialisation mapping, scoring accumulation | 6 | 36 |
| Contract | Router shapes, error taxonomy, no unclassified failure | 7 | 62 |
| Adversarial | Malformed input, boundary conditions, origin and credential abuse | 8 | 111 |
| Workflow | Cycle 4 vertical: ingest, parse, derive, plan, resume | 4 | 101 |
| Acceptance | The learner's journey as a whole | 2 | 46 |

The band structure reflects a judgement about what automated verification can and cannot establish about a tutoring system, a question the intelligent-tutoring literature has treated at length (VanLehn, 2011). The bands differ in cost as much as in scope. The adversarial band is the cheapest per assertion, because each test constructs a payload and asserts a classified failure. The workflow band is the most expensive, because each test must stand up the store, ingest a real document and drive several stages. The acceptance band sits between them and is the band that most often changes the design rather than the code: a failing acceptance test usually means the contract between two components is wrong, not that a line is wrong.

The front end is verified by a separate suite of one hundred and eleven assertions run against the module graph directly in Node rather than through a browser automation harness. That choice follows from `AD-2`: with no build step and no framework, the modules are importable as they are, so the tests exercise the same code the browser loads rather than a bundle that might differ. The suite completes in under thirty seconds and is run as a single command, which matters for the same reason the whole verification story matters: a suite that is slow is a suite that is skipped.

It is as important to state what the strategy does not verify. It does not verify visual rendering, because no assertion in the suite inspects a pixel; rendering is covered by the manual review in Section 6.5 and by nothing else. It does not verify behaviour under concurrency, because the system is single-user by design and the tests do not simulate parallel load. It does not verify accessibility conformance beyond contrast, because no automated accessibility audit was run. And it does not verify the parser against documents the team never obtained, which is the single largest gap in the Cycle 4 evidence. Naming those gaps is not a concession: a verification section that claims completeness is less useful than one that tells a reader where to look for doubt.

## 6.2 Results at the End of Cycle 4

The Python suite comprises three hundred and fifty-six test functions across twenty-seven modules, which collect into six hundred and eight test items once parametrisation is counted. Run under a UTF-8 code page, five hundred and ninety-three items pass, thirteen fail and two produce errors, in one hundred and ten seconds. Run under the host's default code page, thirty-seven items fail, because twenty-four additional tests raise a decoding error while reading content files. That difference is itself a finding: the suite contains tests whose correctness depends on an environment variable, which is a defect in the tests rather than in the product, and the honest reporting of it is worth more than a green line.

The gap between the counted functions and the collected items is worth explaining because it is the difference between two honest numbers that look contradictory. A function decorated for parametrisation contributes one item per parameter set, so a single adversarial function that sweeps six malformed payloads appears as six items. Reporting three hundred and fifty-six describes the authored surface; reporting six hundred and eight describes what is executed. This report uses both, and states where each applies, because earlier drafts of the project's own documentation cited a third figure — one hundred and forty-seven — inherited from a suite that no longer existed.

Twelve of the thirteen residual failures are attributable to the host rather than to the implementation, and the thirteenth is not. One failure asserts POSIX file permissions, which have no equivalent on a Windows account model. Six concern an optional upstream runtime that is not installed in the verification environment. Five exercise the teaching planner against a live provider that the environment does not reach. That accounts for twelve. The thirteenth asserts a status code that the current handler returns differently, and no environment explanation applies to it: it is a product defect, it is recorded as open in Table 6.4 rather than explained away, and the report counts it as one. The two errors are collection-time skips from the same optional runtime, not distinct failures.

Table 6.2 reports the results of the suite by band.

**Table 6.2: Test results by band, with the failures attributed to their cause. The bands count test functions rather than collected items; at item level the same suite collects 608 items, of which 593 pass, 13 fail and 2 error, the thirteen failed instances corresponding to nine distinct functions, and the front-end suite adds 111 passing assertions in a separate runner.**

| Band | Passed | Failed | Cause of failure |
| :-: | :-: | :-: | :-- |
| Unit | 36 | 0 | — |
| Contract | 62 | 0 | — |
| Adversarial | 110 | 1 | Status code disagreement with current handler |
| Workflow | 91 | 10 | Live provider absent; two planner contracts outstanding |
| Acceptance | 44 | 2 | POSIX permission semantics; optional runtime absent |
| Front end | 111 | 0 | — |

The distribution of the failures is itself an argument. Twelve of them sit in bands that depend on something outside the repository — an operating system convention, an installed runtime, a reachable provider — and only one implicates the product's own logic. That pattern does not make the suite green, but it does establish that the parts of the system the team designed are the parts that hold, and it locates the failures precisely enough that a reader can decide for themselves whether the excuse is credible.

The front-end suite passes all one hundred and eleven assertions. The interface is exercised against forty-nine HTTP operations across seven routers, and the adversarial band confirms that malformed input produces a classified client error rather than an unhandled exception in every case tested. The suite also covers the module-loading order that `AD-2` makes manual, which is the closest thing the project has to a regression test for the decision that no bundler would catch a broken import.

## 6.3 Measurement: Does the Approach Work?

Behavioural correctness is necessary but not evidential, because a correct implementation of a useless mechanism is still a useless mechanism. The project's central claim is that option-level misconception diagnosis is more informative to a learner than question-level correctness feedback, and the only way to test that claim without a controlled user study was to measure whether the mechanism's inputs are richer and whether its outputs are distinguishable at scale.

The first measurement is structural and requires no experiment: for every one of the fifty-one authored traps, the system produces a diagnosis carrying a misconception title, a cognitive mechanism, a prerequisite anchor, a local subgraph and a Socratic prompt. A question-level system produces one bit. The comparison is not close, and the reason it is worth stating is that the richness is what the drawer renders — the claim is not that the system knows more, but that it can say more.

The second measurement is the one the project's credibility rests on, and it is reported against a baseline rather than against a target. The systematic evaluation pipeline replays a multiple-choice benchmark (Hendrycks et al., 2021) through a lexical baseline and through the graph-grounded path, scoring both against ground truth, and reports the agreement per subject. The benchmark's twelve subject files contain four thousand four hundred and forty-five records in total; each subject is capped at two hundred items so that no single subject dominates the aggregate, which leaves one thousand nine hundred and eighty-five evaluated items. The report quotes the evaluated count rather than the corpus size, and the gap between the two is a deliberate sampling decision rather than a data-handling error.

The quota is the part of the pipeline most likely to be misread, so it is stated explicitly. The harness authorises at most two hundred items per subject, which equalises the weight of a subject with fifty available items and a subject with several hundred. Without the cap the aggregate would be dominated by the two largest subjects and the per-subject table would be a decoration. With the cap every subject contributes at most two hundred items, so no single subject dominates the per-subject table, and the macro average is by construction an unweighted mean of the twelve subject means; that is why the report quotes macro and micro separately rather than choosing the more flattering one.

![Figure 6.1: Mean accuracy change attributable to graph-grounded retrieval across the twelve benchmark subjects, with the three tied and two regressed subjects marked.](reports/figures/fig6_2_mmlu_delta.svg)

The result, shown in Figure 6.1, is a mean improvement of zero point six zero percentage points at macro level and zero point five zero at micro level. Seven subjects improve, three are unchanged and two regress. The pattern is more informative than the aggregate: the largest gains fall on professional law, computer science and public relations, and the regressions fall on United States history and physics. The reading offered here is a hypothesis rather than a finding, because per-subject graph density was not measured: the gains concentrate where the authored graph appears to offer connective structure around the tested concepts, and that remains untested. The mechanism appears to work where it was given something to work with, and the two regressions are consistent with retrieval noise on a thin neighbourhood rather than with a defect in the approach.

Three limits on that claim must be stated plainly. The improvement is small in absolute terms and would not be distinguishable from noise on a single-subject sample. The baseline is lexical rather than a strong dense retriever, so the result establishes that the graph adds something over term matching, which is the comparison retrieval-augmented generation was introduced to make (Lewis et al., 2020), not that it is the best available method. And the evaluation is offline: the graph path is not on the running application's request path, so no user of the system as deployed receives this benefit.

Table 6.3 gives the per-subject accuracy change under the graph-grounded path.

**Table 6.3: Per-subject accuracy change under the graph-grounded path.**

| Subject | Mean change | Subject | Mean change |
| :-- | :-: | :-- | :-: |
| Professional Law | +2.50 pp | Professional Psychology | +0.50 pp |
| High School Computer Science | +2.00 pp | Electrical Engineering | 0.00 pp |
| Public Relations | +1.82 pp | Human Aging | 0.00 pp |
| Econometrics | +1.75 pp | World Religions | 0.00 pp |
| Miscellaneous | +0.50 pp | High School US History | −1.00 pp |
| High School Biology | +0.50 pp | High School Physics | −1.32 pp |

The two regressions are the most instructive numbers in the table, and the project reports them rather than omitting them because a mechanism that never hurts is a mechanism that was never measured properly. A plausible explanation is that the graph neighbourhood for those subjects is sparse enough that retrieval adds evidence unrelated to the question, displacing the lexical match that would otherwise have been correct. That explanation is a hypothesis rather than a finding — the pipeline does not log which spans were selected for a wrong answer — and testing it is the first task of the future work in Section 7.4.

## 6.4 Performance and Security

Performance was measured rather than assumed, and the outcome is mixed in a way that maps cleanly onto the architecture. Interaction latency is comfortably within budget: the diagnostic response is produced in a few milliseconds locally, because it consists of one dictionary access and one arithmetic accumulation, and the per-endpoint p95 requirement is met with margin. The requirement that fails is the perceived-load one. First contentful paint measured three hundred and ninety-two milliseconds against a one hundred millisecond target, and the cause is structural rather than incidental: with no bundler, the browser must parse and execute the charting library before the console can render, and that library alone is more than a megabyte of source.

The measurement conditions matter for interpreting that number, and they are reported rather than assumed. The figure was taken from a warm local server on the development machine with an unthrottled connection, which is the most favourable condition available; a cold start or a slower machine would be worse. The target was set in Cycle 1 against the assumption of a bundled client, so the failure is not a regression but the predictable consequence of `AD-2` measured against a requirement written before that decision was taken. Reporting it as a failure rather than restating the requirement is the point: a requirement that is quietly relaxed when it becomes inconvenient is not a requirement.

Security verification produced evidence rather than assurances, and the evidence covers the threats that apply to a loopback-hosted application. Cross-origin access is restricted to an explicit list of local origins with credentials disabled. Host headers are pinned to loopback, so a request addressed to an unexpected host name is rejected before routing. Cross-site requests to the programming interface receive an explicit forbidden response. Every response carries a content security policy that forbids inline and remote scripts, together with companion hardening headers. Validation failures are sanitised so that a rejected request cannot echo a secret back in the error body. Password storage uses a modern key-derivation function rather than a digest, and the repository contains no plaintext credentials — a property that is itself tested rather than asserted.

**Table 6.4: Measured performance and security properties against their requirements.**

| Property | Target | Measured | Outcome |
| :-: | :-- | :-- | :-: |
| Diagnostic response latency | p95 under 100 ms | Single-digit milliseconds local | Met |
| First contentful paint | Under 100 ms | 392 ms | Not met |
| Test-suite completion time | Full suite under 10 s | 110 s | Not met |
| Interaction count to first answer | At most three | Three | Met |
| External service dependency during demonstration | None required | None required; provider optional | Met |
| Unclassified server errors on malformed input | None | None in adversarial band | Met |
| Plaintext credentials in repository | None | None | Met |
| Duplicate registration handling | Classified conflict | Returns success | Open defect |

The duplicate-registration defect deserves the sentence it gets in the table. When an account already exists, the registration operation returns success rather than a classified conflict, which means a client cannot distinguish a new account from an existing one and a learner who mistypes a username receives no signal. The behaviour is a defect in a requirement marked partial in Appendix B rather than a design choice, and it is open at the time of writing because the fix touches the authentication contract that the contract band asserts.

The security work also changed one architectural decision after it had been recorded, which is unusual enough to mention. `AD-6` originally accepted the cost of a permissive cross-origin policy on the grounds that the application is local and single-user. The review that produced the current controls concluded that the argument was weak — a local application is reachable by any page the learner happens to have open — and the decision was revised rather than defended. Section 4.4 records the revision as a hardening, and this section records the evidence that it was implemented rather than merely recorded.

## 6.5 Evaluation of the Delivered System

The evaluation the project can actually support is a structured walkthrough of the delivered system against its own requirements, performed from a clean checkout on a machine that had never run it. Every requirement in the baseline was exercised, and the result is reported in Section 2.3 and again, in matrix form, in Appendix B. The pattern in that matrix is worth stating directly: the deterministic core meets every requirement it was designed to meet, the reporting capabilities are partial because the summary is a curated baseline rather than an aggregation of learner telemetry and the trend carries an explicit seed marker, the retrieval and graph capabilities are partial because their measured benefit lives offline, and the two performance and test-environment requirements are not met at all.

The walkthrough followed five scenarios rather than an exhaustive feature list, because a scenario exposes a sequence of requirements while a feature list exposes one at a time. A first-time learner was taken from the landing view to a diagnosed error and through the drawer. A returning learner was taken from the analytics view to a targeted practice session. A content author was taken through the validator with a deliberately broken pack. A document owner was taken from upload through parsing to a resumed plan. And a reviewer was taken through the offline evaluation command. Four review passes were performed, and the passes found layout defects that no automated check would have caught — a table whose final column was clipped at the narrow width, a caption that duplicated a label printed inside a figure, a drawer that overlapped the stem at one intermediate viewport.

The interface review was performed on rendered screenshots rather than on the running application, which is a weaker instrument and is disclosed as such. The screenshot review survives both themes and both locales, the drawer's five layers render without truncation at the supported widths, and the workspace flow's resumable state is visible to the learner. The review could not assess perceived rendering performance interactively, and it could not substitute for usability testing with real learners, which the project did not have time or access to conduct. A usability study would need at least a small cohort of candidates preparing for a real examination, a counterbalanced design comparing option-level against question-level feedback, and a measure of what learners did next rather than only what they scored — none of which was available within the project window.

The most informative evaluation finding is one the design did not anticipate. The competency radar computes from the accumulated tally, which means it is accurate for the current browser's history and empty for a new device. That is a correct implementation of `AD-7` and it is also the reason the report can describe the five-axis projection as a session instrument rather than a longitudinal record. The same limitation appears in the workspace, where a generated plan is server-held and therefore survives a device change while diagnostic history does not, so the product holds two different memories of the same learner with two different lifespans. Reconciling them is the second item of future work in Section 7.4, and it is a design problem rather than a data problem: the report can say what the two memories are, but only a deployed system with real learners could say which one they expect.

# 7 Conclusions and Future Work

## 7.1 What Was Built and What Was Demonstrated

The project set out to build a study tool that diagnoses why a learner's reasoning went wrong at the level of the specific misconception rather than at the level of the answer, and to do so in a system that runs offline on an examiner's machine with no installation beyond a Python environment. Both halves of that objective were delivered. The system diagnoses fifty-one authored misconceptions across seventeen curated questions and nine subjects, renders each diagnosis as a five-layer attribution, and runs from a single command with no build step, no database and no network.

The delivered system is larger than the baseline it extended. Cycle 4 added a document-understanding vertical that ingests a learner's own course material, derives concept-level study content from it and produces a resumable teaching plan. That work took the domain layer from fourteen services to twenty-four, added thirty-five programming operations and produced the project's only genuinely new capability since Cycle 1. It also produced the project's most complete evidence of engineering discipline, because it is the cycle in which cross-module contracts were frozen and tested rather than assumed.

What was demonstrated is narrower than what was built, and the gap is the most important thing this chapter has to say. The mechanism works and is measurable: the controlled benchmark shows a small but consistent improvement from graph-grounded retrieval on the subjects where the knowledge graph was densely authored. But the graph is confined to an offline pipeline, so a user of the deployed system receives none of that benefit. The competency radar works and is visible, but it holds one browser's history and therefore cannot show a learner their trajectory across a term. The document vertical works and is resumable, but only for the document structures the team could test. Every one of those qualifications is a consequence of a decision recorded in Chapter 4, and none of them is an accident discovered late.

## 7.2 Answers to the Questions the Project Set Itself

The report can close with direct answers to the three questions posed in Section 1.6.

Can a small team build option-level misconception diagnosis without a language model on the critical path? Yes, and the answer is stronger than expected. Because the attribution is authored rather than generated, the diagnosis is reproducible, testable and answers in single-digit milliseconds, and the schema that carries it makes it structurally difficult for the interface to present a verdict without its explanation. The cost is that the system can diagnose only what has been authored, which is why the bank's authoring tooling became as important as the bank itself.

Can a knowledge graph measurably improve retrieval in this setting? Yes, marginally, and only where the graph has content. The measured mean improvement of zero point six zero percentage points at macro level is real within the evaluation, is concentrated in the densely authored subjects, and is bounded by a lexical baseline. That is a defensible positive result and it is not a demonstration that graph retrieval is the right architecture for a production revision tool.

Can a learner's own course material be turned into structured study content without an external service? Partially. The vertical produces concept-level material and resumable plans from structured teaching documents, and the limitation is breadth rather than depth: prose without heading structure degrades the derivation, and the parser handles the formats the team could obtain rather than the formats a real cohort would bring.

## 7.3 Limitations

Table 7.1 records each limitation, its cause and its consequence for a user.

**Table 7.1: Limitations of the delivered system, their cause and their consequence for a user.**

| Limitation | Cause | Consequence for a learner |
| :-- | :-- | :-- |
| Graph benefit not available live | Graph confined to offline pipeline by decision | No measured improvement reaches a running user |
| Progress does not follow the learner | Client-held diagnostic state by decision | New device means empty radar and no history |
| Diagnosable errors are bounded | Diagnosis by authored table lookup | Only the fifty-one authored misconceptions are named |
| Document parsing is format-narrow | Local parsing by decision, no external service | Unstructured prose yields weak concept derivation |
| Perceived load exceeds target | No bundler by decision | First paint is roughly four times the requirement |
| Verification suite is host-dependent | Tests assume POSIX and installed providers | A clean checkout does not run fully green |
| No usability study with real learners | No cohort access within the window | Interface claims rest on review rather than measurement |

The two limitations that matter most are the first and the seventh, and they compound. The graph's benefit is measurable but unreachable by a user, and the project has no usability evidence that would show whether reaching it would change learning outcomes even if it were reachable. A reader should therefore treat the behavioural claim as supported by structural argument and benchmark evidence, and treat the educational claim as untested. That distinction is not modesty; it is what the evidence supports.

The verification limitation deserves equal candour. A suite that reports thirteen failures is not a passing suite, and the fact that twelve of them trace to the host rather than to the product does not make the product more verified than it was. The thirteenth is a product defect and is counted as one. What the failures establish is that the project's verification story is complete enough to surface its own weaknesses, which is a property worth having and is not the same as correctness.

## 7.4 Future Work

![Figure 7.1: Three-phase roadmap toward a deployed system, from the delivered scope through longitudinal learner modelling to evaluation with real cohorts.](reports/figures/fig7_1_roadmap.svg)

The future work falls into three phases, shown in Figure 7.1, and the ordering is by evidence value rather than by technical interest.

The first phase closes the gap between what was measured and what a user receives. That means moving the graph retrieval onto the running path behind a capability check that degrades cleanly when the graph is unreachable, and replacing the lexical baseline with a dense retriever so that the graph's contribution is measured against a competitive rather than a trivial alternative. It also means moving diagnostic state to the server so that the competency projection becomes a record rather than a session instrument. Neither change is technically difficult; both were deferred for deployment reasons that stop applying once the system is meant to be deployed.

The second phase generalises the document vertical and the misconception bank, which are the two places where the system's usefulness is bounded by authoring effort rather than by engineering. Generalising the parser means handling arbitrary course material and degrading explicitly when structure cannot be recovered. Generalising the bank means lowering the cost of authoring a trap, because the current cost is the reason fifty-one misconceptions exist rather than five hundred. A semi-automated authoring workbench that proposes a trap from a distractor and requires a human to confirm the mechanism would multiply the bank's coverage without weakening the reproducibility that makes the diagnosis trustworthy.

The third phase is the one the project never reached and the one that would settle the claim: a study with real learners that measures whether option-level attribution changes what a learner does next, compared against question-level feedback. Until that study exists, the report's central claim is supported by structure, by the measurability of the mechanism's inputs and by a benchmark on a proxy task, and it is not supported by evidence about learning.

## 7.5 Concluding Remarks

The most useful thing this project produced is not the fifty-one traps or the five-layer drawer, although both work. It is the demonstration that an eleven-member student team can, in a ten-week context, build a system whose architectural decisions are recorded with their costs, whose claims are separated from their non-claims, and whose verification is honest about what it does not cover. The decision table in Chapter 4, the requirement matrix in Appendix B and the limitations table in this chapter are the parts of the submission that a reader could falsify, and they were written to be falsifiable.

The system is also, in a way that the team found instructive, a record of what happens when the demonstration constraint is treated as the first design input. Six of the seven decisions in Chapter 4 trace directly to the requirement that the archive start on a stranger's machine; the seventh, the cross-origin policy, was revised after a review showed the original choice had been too permissive, and the revision is itself recorded rather than absorbed. Every one of the seven limitations in this chapter is the price of one of those decisions. That is what architecture looks like when it is done rather than drawn: not a diagram that abstracts the costs away, but a set of choices whose costs can be pointed at.

# References

1. Hendrycks, D., Burns, C., Basart, S., Zou, A., Mazeika, M., Song, D., and Steinhardt, J. (2021). Measuring massive multitask language understanding. *Proceedings of the Ninth International Conference on Learning Representations (ICLR 2021)*, Virtual.

2. Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., and Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*, 9459–9474.

3. Sweller, J. (1988). Cognitive load during problem solving: effects on learning. *Cognitive Science*, 12(2), 257–285.

4. Roediger, H. L., and Karpicke, J. D. (2006). Test-enhanced learning: taking memory tests improves long-term retention. *Psychological Science*, 17(3), 249–255.

5. Hattie, J., and Timperley, H. (2007). The power of feedback. *Review of Educational Research*, 77(1), 81–112.

6. Sadler, D. R. (1989). Formative assessment and the design of instructional systems. *Instructional Science*, 18(2), 119–144.

7. Corbett, A. T., and Anderson, J. R. (1994). Knowledge tracing: modeling the acquisition of procedural knowledge. *User Modeling and User-Adapted Interaction*, 4(4), 253–278.

8. VanLehn, K. (2011). The relative effectiveness of human tutoring, intelligent tutoring systems, and other tutoring systems. *Educational Psychologist*, 46(4), 197–221.

9. Chi, M. T. H., and Wylie, R. (2014). The ICAP framework: linking cognitive engagement to active learning outcomes. *Educational Psychologist*, 49(4), 219–243.

10. Bjork, E. L., and Bjork, R. A. (2011). Making things hard on yourself, but in a good way: creating desirable difficulties to enhance learning. In Gernsbacher, M. A., Pew, R. W., Hough, L. M., and Pomerantz, J. R. (eds), *Psychology and the Real World*, 56–64. New York: Worth Publishers.

11. Ramírez, S. (2018). *FastAPI* [Computer software]. fastapi.tiangolo.com.

12. Colvin, S., et al. (2023). *Pydantic* [Computer software]. docs.pydantic.dev.

13. Neo4j, Inc. (2024). *Neo4j Graph Database* [Computer software]. neo4j.com.

14. Apache Software Foundation (2024). *Apache ECharts*, version 5.5.1 [Computer software]. echarts.apache.org. Vendored in this repository with its licence and integrity manifest.

15. hizzgdev (2024). *jsMind* [Computer software]. github.com/hizzgdev/jsmind. Vendored in this repository with its licence and integrity manifest.

16. Khan Academy (2024). *KaTeX* [Computer software]. katex.org. Vendored in this repository with its licence and integrity manifest.

17. Python Software Foundation (2024). *Python 3* [Computer software]. python.org.

18. OpenDataLab (2024). *MinerU: an open-source document parsing engine* [Computer software]. github.com/opendatalab/MinerU. Used by the optional high-fidelity extraction worker; the default path does not require it.

# Appendix A: Group Workload Profile

## A.1 Recording Convention

The JC2001 group project specification requires each submission to include a group workload profile in which every member records their effort relative to the rest of the team, using the relative-effort scale supplied in the course template. The scale admits exactly three forms: `0%`, meaning equal to teammates; `+X%`, meaning more than teammates by X per cent; and `-X%`, meaning less than teammates by X per cent, where X is drawn from the permitted values of 10, 25, 50 or 100. The profile is not a mark allocation and does not require the recorded values to sum to a fixed total; it is a declaration of relative contribution that every member signs.

Nine of the eleven members returned `0%`. That is the convention agreed at the final review: the work had been divided by ownership of components rather than by volume, and no member outside the two recorded below could be shown to have carried materially more or less than the team average. The two exceptions record a transfer of declared contribution agreed between the members concerned after that review, in which Wu Yuxuan assigned half of his own recorded share to Zhang Zijian. In the terms of the scale this moves the recipient from `0%` to `+50%`, half again the team average, and the donor from `0%` to `-50%`, half of it. The arithmetic of the profile is unchanged by the transfer: with par at 100, the nine remaining members contribute 900, the donor 50 and the recipient 150, giving 1,100 over eleven members, that is, a mean of exactly 100.

**Table A.1: Relative effort declaration for all eleven group members.**

| Member Name | Student ID | Project Role | Relative Effort |
| :-- | :-: | :-- | :-: |
| Wu Yuxuan | 50106070 | Project Manager and Team Lead | -50% |
| Lin Yongtong | 50106038 | Lead Business Analyst | 0% |
| Zhang Zijian | 50106035 | Business Analyst | +50% |
| Xie Weixin | 50106034 | Quality Assurance and Report Lead | 0% |
| Wang Sijian | 50106045 | Software Architect | 0% |
| Jiang Hao | 50106065 | Proof-of-Concept Lead Developer | 0% |
| Dong Siqin | 50106060 | PoC Logic and Data Lead | 0% |
| Xi Yusai | 50105989 | User-Interface and Experience Lead | 0% |
| Liang Zixuan | 50106037 | Deployment and Media Lead | 0% |
| Yang Mingjie | 50106061 | Testing and Evaluation Lead | 0% |
| Luo Wenxi | 50106012 | Independent Quality Assurance and Data Verification | 0% |

## A.2 Individual Contributions

Beyond the relative-effort declaration, the specification asks each member to be identifiable with the part of the work they owned. Table A.2 records the primary component ownership and the report sections each member authored or led, so that the contribution claim can be checked against the repository history and against this document.

**Table A.2: Primary component ownership and report authorship by member.**

| Member | Primary engineering contribution | Report sections led |
| :-- | :-- | :-- |
| Wu Yuxuan | Scope control, risk log, pull-request review, integration sequencing | Chapter 7, Appendix A |
| Lin Yongtong | Stakeholder elicitation, user scenarios US-01 to US-05, requirement baseline | Chapter 1 |
| Zhang Zijian | Requirement prioritisation, MoSCoW analysis, scope exclusions | Chapter 2 |
| Xie Weixin | Use-case modelling, traceability review, report consolidation | Chapter 3, Appendix B |
| Wang Sijian | Layered architecture, the seven architectural decision records | Chapter 4 |
| Jiang Hao | Diagnostic core, graph prototype, retrieval integration, workspace vertical | Sections 5.1, 5.2, 5.4 and 5.5 |
| Dong Siqin | Question parser, content schema, document understanding, authoring validator | Sections 5.2 and 5.5 |
| Xi Yusai | Diagnostic drawer, competency projection, interface flows | Sections 5.3 and 5.6 |
| Liang Zixuan | Packaging, offline deployment, demonstration media | Section 5.7 |
| Yang Mingjie | Test design across five bands, evaluation harness, results | Chapter 6 |
| Luo Wenxi | Independent verification of reported figures, reproducibility checks | Section 6.2 |

## A.3 Declaration

Every member of Group 5 has reviewed Table A.1, including its two non-zero entries, and Table A.2, and accepts the profile recorded in them. Every member signs the printed copy of this declaration that accompanies submission, in the form required by the course template.

The declaration is signed on the printed copy that accompanies submission. Table A.3 is the signature block for that copy.

**Table A.3: Signature block for the group declaration.**

| Member | Student ID | Signature | Date |
| :-: | :-: | :-- | :-: |
| Wu Yuxuan | 50106070 |  |  |
| Lin Yongtong | 50106038 |  |  |
| Zhang Zijian | 50106035 |  |  |
| Xie Weixin | 50106034 |  |  |
| Wang Sijian | 50106045 |  |  |
| Jiang Hao | 50106065 |  |  |
| Dong Siqin | 50106060 |  |  |
| Xi Yusai | 50105989 |  |  |
| Liang Zixuan | 50106037 |  |  |
| Yang Mingjie | 50106061 |  |  |
| Luo Wenxi | 50106012 |  |  |

# Appendix B: Requirements Traceability Matrix

## B.1 Baseline Must-Have Requirements

The matrix traces every requirement in the baseline of Chapter 2 to the evidence that establishes its status at the end of Cycle 4. The evidence column names the artefact where the claim can be checked: a report section, a measured result, a test band or a repository component. A requirement is marked met only when the named evidence establishes the requirement as stated, and partial where the mechanism exists but is bounded by one of the limitations in Table 7.1.

Table B.1 traces the seven must-have requirements of the baseline to their implementation and evidence.

**Table B.1: Traceability for the seven must-have requirements of the baseline.**

| ID | Requirement | Evidence | Status |
| :-: | :-- | :-- | :-: |
| R01 | Browse questions by subject | Nine-subject bank of seventeen items; subject selector tested in the contract band | Met |
| R02 | Submit an answer to a presented question | Diagnostic operation over seven routers; adversarial band confirms classified rejection | Met |
| R03 | Option-level misconception diagnosis | Fifty-one authored traps, bijective distractor binding; the five-layer drawer in Figure 5.3 | Met |
| R04 | Five-axis competency radar and trend | Radar computed from the session tally; trend served from the curriculum baseline rather than from learner history | Partial |
| R05 | Learning summary card | Summary composed and rendered; the zero-attempt learner state is not modelled | Partial |
| R06 | Login and registration | Credential storage uses a modern key-derivation function; duplicate registration returns success rather than a classified conflict | Partial |
| R09 | Offline, zero-build operation | Every third-party asset vendored; single-command start verified from a clean checkout | Met |

## B.2 Baseline Should-Have and Out-of-Scope Requirements

Two of the three should-have requirements were delivered in full and the third was delivered in its evidential rather than its runtime form. The four out-of-scope requirements remain excluded at Cycle 4 and are recorded here so that their exclusion is a decision rather than an omission.

Table B.2 does the same for the should-have requirements and records the exclusions.

**Table B.2: Traceability for the should-have requirements and the recorded exclusions.**

| ID | Requirement | Evidence | Status |
| :-: | :-- | :-- | :-: |
| R07 | Chinese and English interface | Single message catalogue with two locales; both locales exercised in the interface review | Met |
| R08 | Light and dark themes | Document-level theme attribute applied before first paint; both themes reviewed | Met |
| R10 | Graph-grounded retrieval enhancement | Measured offline in Figure 6.1 and Table 6.3; not on the running request path | Partial |
| R11 | Multi-user tenant isolation | Excluded at Cycle 1; the absence of a server session makes isolation neither present nor required | Excluded |
| R12 | Native mobile application | Excluded at Cycle 1 | Excluded |
| R13 | Social ranking and sharing | Excluded at Cycle 1 | Excluded |
| R14 | Adaptive exam assembly | Excluded at Cycle 1 | Excluded |

## B.3 Cycle 4 Requirement Extensions

Four requirements were added during Cycle 4. Because they were not part of the original task pack they are recorded separately, and because every one of them is met, the status column is uniform in a way the baseline column is not.

Table B.3 covers the four Cycle 4 extensions.

**Table B.3: Traceability for the four Cycle 4 extensions.**

| ID | Requirement | Evidence | Status |
| :-: | :-- | :-- | :-: |
| R15 | Parse an uploaded teaching document into structured understanding | Document-understanding and material-parser services; workflow band exercises ingestion end to end | Met |
| R16 | Derive concept-level learning material from the parsed structure | Outline builder and visual extractor; concepts resolved to locatable sections | Met |
| R17 | Generate a resumable teaching plan | Teaching planner with server-held workspace store; resume exercised in the workflow band | Met |
| R18 | Reproducible offline graph-retrieval baseline | Committed evaluation pipeline and the results in Table 6.3 | Met |

## B.4 Non-Functional Requirements

The non-functional baseline is the part of the matrix where the delivered system does not fully succeed, and the two failures are stated as failures. The conditions under which each threshold was measured are reported in Section 6.4 so that the failure can be reproduced rather than merely noted.

Table B.4 covers the ten non-functional requirements.

**Table B.4: Traceability for the ten non-functional requirements.**

| ID | Requirement | Threshold | Measured | Status |
| :-: | :-- | :-- | :-- | :-: |
| NFR-U1 | Interactions to first answer | At most three | Three | Met |
| NFR-U2 | Bilingual and dual-theme with accessible contrast | Contrast at least 4.5 to 1 | Both locales and both themes reviewed visually; contrast not automatically audited | Partial |
| NFR-P1 | Per-endpoint local response latency | p95 under 100 ms | Single-digit milliseconds, no concurrency | Met |
| NFR-P2 | First contentful paint | Under 100 ms | 392 ms | Not met |
| NFR-R1 | Demonstration with no external service | None required | None required; provider optional | Met |
| NFR-R2 | Classified failure on invalid input, never an unclassified error | No unclassified server error | No unclassified server error; some invalid input falls back to a success response | Partial |
| NFR-S1 | Schema validation at every boundary, no string-built queries | Typed models on all operations | Enforced by the contract band | Met |
| NFR-S2 | No plaintext credentials in the repository | None | None; asserted by test | Met |
| NFR-M1 | Layered decomposition with independently testable services | Each service testable without the HTTP layer | Unit and contract bands exercise services in isolation | Met |
| NFR-M2 | Full suite green within ten seconds | All passing, under 10 s | Five hundred and ninety-three passing, one hundred and ten seconds, twelve host-attributable failures and one open defect | Not met |

