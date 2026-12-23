"""Hash inventory for the controlled repetition study and retrospective reconstruction."""
import argparse
import json
from pathlib import Path

from .m3b_run import ROOT, check_source, sha

PROTOCOL = "d80e66cc1a39402236b4c979e3ce36cb1b1d7870"
SEAL = "d0339a062cc01e84b773402af1b4174dfa7e1898"
FIGURES = ("design transitions evolution primary timing trajectories reversals "
           "invariance welfare synthesis").split()
MANIFEST = ROOT/"manifest.json"


def inventory():
    seal = json.loads((ROOT/"training-lock.json").read_bytes())
    source = check_source()
    paths = [ROOT/name for name in seal["sha256"]]
    paths.extend(ROOT/name for name in [
        "training-lock.json", "primary.json", "primary_blocks.csv", "outcomes.csv.gz",
        "summary.csv", "transitions.csv", "trajectories.csv", "cases.csv", "case_visits.csv.gz",
        "background.csv", "paired_endpoints.csv", "explorer.html"])
    paths.extend(ROOT/"logs"/(name+".log") for name in ("training", "analysis", "audit", "viewer"))
    paths.extend(Path("figures/m3b")/f"{name}.{ext}" for name in FIGURES for ext in ("svg", "pdf"))
    paths.extend(Path("results/m3-retrospective")/name for name in [
        "eligibility.csv", "evolution.csv", "exposure.csv", "snapshots.csv.gz",
        "table_hashes.csv", "transitions.csv"])
    paths.extend(Path(name) for name in (
        "scripts/m3_retrospective_check.cjs", "divide_rule/m3_retrospective.py",
        "divide_rule/m3_retrospective_tables.py", "scripts/check_m3b_viewer.cjs", "scripts/check_m3b_tables.py",
        "divide_rule/m3b_explorer.py", "divide_rule/m3b_explorer.html",
        "divide_rule/m3b_background.py", "divide_rule/m3b_figures.py", "divide_rule/figures.py",
        "docs/m3b_report.md", "docs/m3b_reproduction.md"))
    hashes = {str(p): sha(p.read_bytes()) for p in sorted(paths)}
    if source != seal["source"] or any(hashes[str(ROOT/k)] != v for k,v in seal["sha256"].items()):
        raise ValueError("M3b training archive differs from its seal")
    return dict(protocol=PROTOCOL, tag="m3b-protocol-v1", training=SEAL, source=source,
                budget=json.loads((ROOT/"primary.json").read_bytes())["budget"], sha256=hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true")
    args = parser.parse_args()
    current = inventory()
    if args.create:
        with MANIFEST.open("x") as f:
            f.write(json.dumps(current, indent=2, sort_keys=True)+"\n")
    saved = json.loads(MANIFEST.read_bytes())
    if saved != current:
        changed = [k for k,v in current["sha256"].items() if saved["sha256"].get(k) != v]
        raise ValueError(f"M3b release or metadata mismatch {changed}")
    print(f"M3b numerical lock and {len(current['sha256'])} release hashes verified.")
