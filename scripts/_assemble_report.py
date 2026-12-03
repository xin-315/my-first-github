"""Assemble per-chapter markdown drafts into the single report source file.

Usage:  python scripts/_assemble_report.py

Reads  reports/final_report/_draft/{ch01..ch07,refs,appA,appB}.md
Writes reports/final_report/StudyGraph_Final_Report_JC2001_Group5.md

Also prints a writing-time ledger (words per chapter vs budget, figure/table
counts, heading audit, and the JC2001 stale-fact blacklist scan).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

FINAL = Path(__file__).resolve().parent.parent / "reports" / "final_report"
DRAFT = FINAL / "_draft"
OUT = FINAL / "StudyGraph_Final_Report_JC2001_Group5.md"

ORDER = [
    ("ch01", "1 Introduction and Project Context", 2050),
    ("ch02", "2 Functional and Non-Functional Requirements", 2300),
    ("ch03", "3 Use Cases and Requirements Modelling", 2080),
    ("ch04", "4 System Design and Architecture", 2200),
    ("ch05", "5 Implementation", 4140),
    ("ch06", "6 Testing and Evaluation", 2780),
    ("ch07", "7 Conclusions and Future Work", 1300),
    ("refs", "References", None),
    ("appA", "Appendix A: Group Workload Profile", None),
    ("appB", "Appendix B: Requirements Traceability Matrix", None),
]

# Facts that were superseded by measured evidence. Any hit is a hard defect.
BLACKLIST = [
    r"4,445",
    r"n\s*=\s*4445",
    r"\b147\b",
    r"\b80 functions\b",
    r"\b36 traps\b",
    r"\b36 option",
    r"\b36 distractor",
    r"\b12-question",
    r"12 questions",
    r"\bten members\b",
    r"\b10 members\b",
    r"all ten\b",
    r"10 of 10",
    r"9 endpoints",
    r"\bBSc \(CS\)",
    r"BSc \(AI\)",
    r"mixed programmes",
    r"server\.py",
    r"questions\.json",
]

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\u2019-]*")


def words(text: str) -> int:
    """Count prose words, excluding fenced code, tables and image lines."""
    total = 0
    in_code = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if s.startswith("|") or s.startswith("!["):
            continue
        total += len(WORD_RE.findall(s))
    return total


def main() -> int:
    if not DRAFT.is_dir():
        print(f"missing draft dir: {DRAFT}", file=sys.stderr)
        return 1

    parts: list[str] = []
    missing: list[str] = []
    ledger: list[str] = []
    grand = 0

    for key, label, budget in ORDER:
        p = DRAFT / f"{key}.md"
        if not p.exists():
            missing.append(f"{key}.md  ({label})")
            continue
        text = p.read_text(encoding="utf-8").strip("\n")
        parts.append(text + "\n")
        w = words(text)
        grand += w
        if budget:
            pct = 100.0 * w / budget
            flag = "" if 0.85 <= pct <= 1.20 else "  <-- off budget"
            ledger.append(f"  {key}  {w:6d} / {budget:6d} words  ({pct:5.1f}%){flag}")
        else:
            ledger.append(f"  {key}  {w:6d} words  (no budget)")

    body = "\n".join(parts)
    OUT.write_text(body + "\n", encoding="utf-8")

    n_fig = len(re.findall(r"^!\[", body, flags=re.M))
    n_tab = len(re.findall(r"^\|\s*:-", body, flags=re.M))
    n_h1 = len(re.findall(r"^# ", body, flags=re.M))
    n_h2 = len(re.findall(r"^## ", body, flags=re.M))
    n_h3 = len(re.findall(r"^### ", body, flags=re.M))

    print("=" * 68)
    print("ASSEMBLED", OUT.name)
    print("=" * 68)
    for line in ledger:
        print(line)
    print(f"  {'TOTAL':4s} {grand:6d} words")
    print(
        f"\n  figures {n_fig} | tables {n_tab} | H1 {n_h1} | H2 {n_h2} | H3 {n_h3}"
    )

    # caption / label completeness
    bad_fig = [
        m.group(0)
        for m in re.finditer(r"^!\[([^\]]*)\]", body, flags=re.M)
        if not re.match(r"^Figure\s+\d+\.\d+\s*:", m.group(1))
    ]
    if bad_fig:
        print(f"\n  [X] {len(bad_fig)} image alt(s) missing 'Figure N.M: ' caption prefix")
        for item in bad_fig[:8]:
            print("      ", item)
    bad_tab = 0
    lines = body.splitlines()
    for idx, line in enumerate(lines):
        if re.match(r"^\|\s*:-", line):
            prev = ""
            back = idx - 1
            while back >= 0:
                cand = lines[back].strip()
                if cand and not cand.startswith("|"):
                    prev = cand
                    break
                back -= 1
            if not re.match(r"^\*\*Table\s+[0-9A-Za-z]+\.\d+\s*:", prev):
                bad_tab += 1
    if bad_tab:
        print(f"\n  [X] {bad_tab} table(s) missing '**Table N.M: ...**' caption line above")

    hits: list[str] = []
    for pat in BLACKLIST:
        for m in re.finditer(pat, body, flags=re.M):
            start = body.rfind("\n", 0, m.start()) + 1
            end = body.find("\n", m.end())
            hits.append(f"      {pat!r}: {body[start:end].strip()[:110]}")
    if hits:
        print(f"\n  [X] stale-fact blacklist: {len(hits)} hit(s)")
        for h in hits[:20]:
            print(h)
    else:
        print("\n  [ok] stale-fact blacklist clean")

    if missing:
        print("\n  [i] not yet drafted:", ", ".join(m.split()[0] for m in missing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
