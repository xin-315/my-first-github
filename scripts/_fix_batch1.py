import io, sys, os

BASE = r'D:\jc2001-cycle4-master\reports\final_report\_draft'

def patch(fn, pairs):
    p = os.path.join(BASE, fn)
    s = io.open(p, encoding='utf-8').read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            print('FAIL', fn, 'count=', n, '|', old[:70])
            sys.exit(1)
        s = s.replace(old, new)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('OK', fn, len(pairs))

# ---------------- ch01 ----------------
patch('ch01.md', [
    ("including thirteen component tests that fail on the project's Windows development host for environment-specific reasons and two errors that are attributable to host dependencies rather than to application logic",
     "including twelve component tests that fail on the project's Windows development host for environment-specific reasons, one open defect in the authentication path, and two errors that are attributable to host dependencies rather than to application logic"),
    ("## 1.7 Structure of the Report",
     "Three questions organise the evaluation in this report, and each is answerable from evidence the project actually collected rather than from conviction. First, can a small team build option-level misconception diagnosis without a language model on the critical path? Second, can a knowledge graph measurably improve retrieval in this setting? Third, can a learner's own course material be turned into structured study content without an external service? Chapter 7 answers all three in turn, and the answer to each is bounded by a decision recorded in Chapter 4.\n\n## 1.7 Structure of the Report"),
    ("because nothing in the interaction has named the mechanism that generated it.",
     "because nothing in the interaction has named the mechanism that generated it (Sadler, 1989; Hattie and Timperley, 2007)."),
    ("so the learner can compare the option they selected against the option that would have been correct without reconstructing the question from working memory.",
     "so the learner can compare the option they selected against the option that would have been correct without reconstructing the question from working memory (Sweller, 1988)."),
])

# ---------------- ch05 ----------------
patch('ch05.md', [
    ("That decision is the implementation of `AD-2`, and its visible consequence is that the repository contains one point zero megabytes of third-party charting code that no test exercises directly.",
     "That decision is the implementation of `AD-2` (Apache Software Foundation, 2024; hizzgdev, 2024; Khan Academy, 2024), and its visible consequence is that the repository contains one point zero megabytes of third-party charting code that no test exercises directly. The rest of the stack is deliberately unremarkable: Python 3 (Python Software Foundation, 2024) on FastAPI (Ram\u00edrez, 2018) with Pydantic validation models (Colvin et al., 2023), and a graph store used only on the offline evaluation path (Neo4j, Inc., 2024)."),
])

# ---------------- ch06 ----------------
patch('ch06.md', [
    ("The thirteen residual failures are all attributable to the host rather than to the implementation. One asserts POSIX file permissions, which have no equivalent on a Windows account model. Six concern an optional upstream runtime that is not installed in the verification environment. Five exercise the teaching planner against a live provider that the environment does not reach. One asserts a status code that the current handler returns differently for a reason that remains open at the time of writing and is recorded in Table 6.4 rather than explained away. The two errors are collection-time skips from the same optional runtime, not distinct failures.",
     "Twelve of the thirteen residual failures are attributable to the host rather than to the implementation, and the thirteenth is not. One failure asserts POSIX file permissions, which have no equivalent on a Windows account model. Six concern an optional upstream runtime that is not installed in the verification environment. Five exercise the teaching planner against a live provider that the environment does not reach. That accounts for twelve. The thirteenth asserts a status code that the current handler returns differently, and no environment explanation applies to it: it is a product defect, it is recorded as open in Table 6.4 rather than explained away, and the report counts it as one. The two errors are collection-time skips from the same optional runtime, not distinct failures."),
    ("The distribution of the failures is itself an argument. Not one failure falls in the unit or contract bands, which are the bands that test the product's own logic under the product's own control. Every failure sits in a band that depends on something outside the repository \u2014 an operating system convention, an installed runtime, a reachable provider.",
     "The distribution of the failures is itself an argument. Twelve of them sit in bands that depend on something outside the repository \u2014 an operating system convention, an installed runtime, a reachable provider \u2014 and only one implicates the product's own logic."),
    ("The bands differ in cost as much as in scope.",
     "The band structure reflects a judgement about what automated verification can and cannot establish about a tutoring system, a question the intelligent-tutoring literature has treated at length (VanLehn, 2011). The bands differ in cost as much as in scope."),
    ("The systematic evaluation pipeline replays a multiple-choice benchmark through a lexical baseline and through the graph-grounded path",
     "The systematic evaluation pipeline replays a multiple-choice benchmark (Hendrycks et al., 2021) through a lexical baseline and through the graph-grounded path"),
    ("the graph adds something over term matching",
     "the graph adds something over term matching, which is the comparison retrieval-augmented generation was introduced to make (Lewis et al., 2020)"),
])

# ---------------- ch07 ----------------
patch('ch07.md', [
    ("That work more than doubled the domain layer, added thirty-five programming operations and produced the project's only genuinely new capability since Cycle 1.",
     "That work took the domain layer from fourteen services to twenty-four, added thirty-five programming operations and produced the project's only genuinely new capability since Cycle 1."),
    ("The report can close with direct answers to three questions it posed in Chapter 1.",
     "The report can close with direct answers to the three questions posed in Section 1.6."),
    ("The verification limitation deserves equal candour. A suite that reports thirteen failures is not a passing suite, and the fact that all thirteen trace to the host rather than to the product does not make the product more verified than it was.",
     "The verification limitation deserves equal candour. A suite that reports thirteen failures is not a passing suite, and the fact that twelve of them trace to the host rather than to the product does not make the product more verified than it was. The thirteenth is a product defect and is counted as one."),
    ("It is the demonstration that a two-person-equivalent team can, in a ten-week context, build a system whose architectural decisions are recorded with their costs",
     "It is the demonstration that an eleven-member student team can, in a ten-week context, build a system whose architectural decisions are recorded with their costs"),
    ("The system is also, in a way that the team found instructive, a record of what happens when the demonstration constraint is treated as the first design input. Every one of the seven decisions in Chapter 4 is traceable to the requirement that the archive start on a stranger's machine, and every one of the seven limitations in this chapter is the price of one of those decisions.",
     "The system is also, in a way that the team found instructive, a record of what happens when the demonstration constraint is treated as the first design input. Six of the seven decisions in Chapter 4 trace directly to the requirement that the archive start on a stranger's machine; the seventh, the cross-origin policy, was revised after a review showed the original choice had been too permissive, and the revision is itself recorded rather than absorbed. Every one of the seven limitations in this chapter is the price of one of those decisions."),
])

# ---------------- appB ----------------
patch('appB.md', [
    ("| NFR-U2 | Bilingual and dual-theme with accessible contrast | Contrast at least 4.5 to 1 | Reviewed in both locales and both themes | Met |",
     "| NFR-U2 | Bilingual and dual-theme with accessible contrast | Contrast at least 4.5 to 1 | Both locales and both themes reviewed visually; contrast not automatically audited | Partial |"),
    ("| NFR-R2 | Classified failure on invalid input, never an unclassified error | No unclassified server error | None in the adversarial band | Met |",
     "| NFR-R2 | Classified failure on invalid input, never an unclassified error | No unclassified server error | No unclassified server error; some invalid input falls back to a success response | Partial |"),
    ("| Each service testable without the HTTP layer | Service band tests each in isolation | Met |",
     "| Each service testable without the HTTP layer | Unit and contract bands exercise services in isolation | Met |"),
    ("The three should-have requirements were delivered without reduction.",
     "Two of the three should-have requirements were delivered in full and the third was delivered in its evidential rather than its runtime form."),
    ("| Five hundred and ninety-three passing, one hundred and ten seconds, thirteen host-attributable failures | Not met |",
     "| Five hundred and ninety-three passing, one hundred and ten seconds, twelve host-attributable failures and one open defect | Not met |"),
])

# ---------------- refs ----------------
patch('refs.md', [
    ("14. Apache Software Foundation (2024). *Apache ECharts* [Computer software]. echarts.apache.org. Vendored in this repository with its licence and integrity manifest.",
     "14. Apache Software Foundation (2024). *Apache ECharts*, version 5.5.1 [Computer software]. echarts.apache.org. Vendored in this repository with its licence and integrity manifest."),
    ("17. Python Software Foundation (2024). *Python 3* [Computer software]. python.org.",
     "17. Python Software Foundation (2024). *Python 3* [Computer software]. python.org.\n\n18. OpenDataLab (2024). *MinerU: an open-source document parsing engine* [Computer software]. github.com/opendatalab/MinerU. Used by the optional high-fidelity extraction worker; the default path does not require it."),
])

print('BATCH 1 DONE')
