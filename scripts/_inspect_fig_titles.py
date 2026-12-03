import pathlib
import re

targets = [
    "fig1_1_value_proposition",
    "fig1_2_competitor_map",
    "fig2_1_moscow_distribution",
    "fig3_2_state_machine",
    "fig5_1_software_structure",
    "fig5_2_trap_causal_chain",
    "fig5_4_main_console",
    "fig6_1_testing_pyramid",
    "fig6_2_mmlu_delta",
    "fig7_1_roadmap",
]
base = pathlib.Path("reports/figures")
chap = pathlib.Path("reports/final_report")

for t in targets:
    p = base / (t + ".svg")
    if not p.exists():
        cand = sorted(chap.rglob(t + ".svg"))
        if not cand:
            print(f"--- {t}: NOT FOUND")
            continue
        p = cand[0]
    raw = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"Figure\s+\d+\.\d+\s*:", raw)
    print(f"=== {t}  ({p.as_posix()})")
    if m:
        s = max(0, m.start() - 460)
        e = min(len(raw), m.end() + 300)
        print(repr(raw[s:e]))
    else:
        print("  no 'Figure N.M:' literal; head:")
        print(" ", repr(raw[:360]))
    print()
