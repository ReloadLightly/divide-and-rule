"""Check the public M3 source, analysis, histories and display inventory."""
import argparse
import json
from pathlib import Path

from .m3_run import ROOT, check_source, sha

MANIFEST = ROOT/"manifest.json"
PROTOCOL = "6301bd04cddc51483b6aef0dbc54b9e74b113aa9"
TRAINING = "4406ad4e7894235cbc47600a50bc01d612cec572"
FIGURES = ("feedback", "design", "primary", "effects", "distributions", "vulnerability",
           "contributions", "buyers", "suppliers", "robustness", "economics", "histories")


def build():
    seal = json.loads((ROOT/"training-lock.json").read_bytes())
    paths = [ROOT/name for name in list(seal["sha256"])+[
        "training-lock.json", "primary.json", "summary.csv", "blocks.csv", "contrasts.csv",
        "offers.csv", "offer_summary.csv", "offer_blocks.csv.gz", "matches.jsonl.gz", "pairs.csv.gz",
        "cases.csv", "case_visits.csv.gz", "supplier_visits.csv.gz", "explorer.html"]]
    paths.extend(ROOT/"logs"/(key+".log") for key in ("training","analysis","audit","viewer","dynamics"))
    paths.extend(Path("figures/m3")/f"{name}.{ext}" for name in FIGURES for ext in ("svg","pdf"))
    paths.extend(Path(name) for name in (
        "scripts/check_m3_viewer.cjs", "scripts/h3_offer_audit.py", "divide_rule/m3_engine.js",
        "divide_rule/m3_explorer.html", "divide_rule/m3_explorer.py", "divide_rule/m3_figures.py",
        "divide_rule/figures.py", "divide_rule/m3_report.md.in", "divide_rule/m3_report.py",
        "docs/m3_report.md", "docs/m3_reproduction.md"))
    inventory = {str(p): sha(p.read_bytes()) for p in sorted(paths)}
    source = check_source()
    if source != seal["source"] or any(inventory[str(ROOT/k)] != v for k,v in seal["sha256"].items()):
        raise ValueError("training seal mismatch")
    return dict(protocol=PROTOCOL, tag="m3-protocol-v1", training=TRAINING,
                source=source, sha256=inventory,
                budget=json.loads((ROOT/"primary.json").read_bytes())["budget"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true")
    args = parser.parse_args()
    current = build()
    if args.create:
        with MANIFEST.open("x") as f:
            f.write(json.dumps(current, sort_keys=True, indent=2)+"\n")
    recorded = json.loads(MANIFEST.read_bytes())
    if current != recorded:
        changed = [k for k,v in current["sha256"].items() if recorded["sha256"].get(k) != v]
        raise ValueError(f"M3 release or metadata mismatch {changed}")
    print(f"M3 source lock and {len(current['sha256'])} release hashes verified.")


if __name__ == "__main__":
    main()
