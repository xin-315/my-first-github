import pathlib
import re

base = pathlib.Path("reports/figures")
for name in [
    "fig1_1_value_proposition",
    "fig5_1_software_structure",
    "fig6_1_testing_pyramid",
    "fig6_2_mmlu_delta",
]:
    p = base / (name + ".svg")
    raw = p.read_text(encoding="utf-8", errors="replace")
    texts = re.findall(r"<text[^>]*>(.*?)</text>", raw, flags=re.S)
    print(f"########## {name}: {len(texts)} <text> nodes")
    for i, t in enumerate(texts):
        clean = re.sub(r"<[^>]+>", "", t)
        clean = re.sub(r"\s+", " ", clean).strip()
        if clean:
            print(f"  [{i:02d}] {clean}")
    print()
