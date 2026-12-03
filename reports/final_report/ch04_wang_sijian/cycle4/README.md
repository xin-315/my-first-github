# Cycle 4 — Architecture and Data-Flow Review

**Owner:** Sijian Wang (50106045) · **Cycle:** 4 (3–30 November 2026) · **Date:** 23 November 2026  
**Task status:** `IN PROGRESS` · **Understanding checkpoint:** `NEEDS REVIEW` (owner oral explanation and live demonstration pending)

This folder contains the deliverables for my Cycle 4 assignment: *"Review architecture and data-flow changes; update diagrams only when they reflect implemented behaviour."*

## 1. Deliverables

| Required evidence | Location | Status |
| :--- | :--- | :--- |
| Architecture and data-flow review note | [`architecture_dataflow_review.md`](architecture_dataflow_review.md) | Done |
| Updated diagram sources reflecting implemented behaviour only | [`diagrams/cycle4_implemented_dataflow.mmd`](diagrams/cycle4_implemented_dataflow.mmd) (+ `.svg`) and [`diagrams/cycle4_diagnose_and_parser_seq.mmd`](diagrams/cycle4_diagnose_and_parser_seq.mmd) (+ `.svg`) | Done |
| Element-by-element code walkthrough | [`code_walkthrough.md`](code_walkthrough.md) | Done |
| Understanding checkpoint preparation | [`viva_cycle4.md`](viva_cycle4.md) | Done (`NEEDS REVIEW`) |

## 2. Verification rule applied

Every box, interface, and arrow in `diagrams/` was checked directly against the files on `master` (commit `5687727` plus the Cycle 4 bounded GraphRAG and dynamic-quiz slices). Proposed or unimplemented components—such as an HTTP pack-upload endpoint, persistent relational storage, or live Neo4j diagnosis—are **not** drawn as active runtime paths.
