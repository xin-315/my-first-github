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
