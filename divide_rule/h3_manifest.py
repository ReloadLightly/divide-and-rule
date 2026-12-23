"""Verify the public H3 release. Writing a manifest requires the published seal SHA."""

import argparse
import json
from pathlib import Path

from .h3_run import ROOT, check_source, sha

PROTOCOL = "a24486dac72cb1faeaa81d4723a7ab9538cdcf82"
SEAL = "4ed09b81b93734d07908746477da11ccad8fb8cb"
MANIFEST = ROOT / "manifest.json"


def inventory():
    files = [
        "policies.jsonl.gz", "training-lock.json", "logs/training.log",
        "logs/analysis.log", "logs/audit.log",
        "primary.json", "blocks.csv", "contrasts.csv", "summary.csv",
        "associations.csv", "pairs.csv.gz", "matches.jsonl.gz", "explorer.html"
    ]
    paths = [ROOT/f for f in files]
    paths += [Path("figures/h3")/f"{name}.{ext}" for ext in ("svg", "pdf") for name in (
        "rotation", "design", "heldout", "differences", "interaction", "robustness",
        "exposure", "profit", "diversity", "frequency", "learning", "strategies")]
    paths += [Path(f) for f in ["scripts/check_h3.py", "divide_rule/h3_explorer.html",
                                 "divide_rule/h3_explorer.py", "divide_rule/h3_schedule.js",
                                 "divide_rule/h3_figures.py", "divide_rule/figures.py"]]
    return {str(path): sha(path.read_bytes()) for path in sorted(paths)}


def build(seal):
    if seal != SEAL:
        raise ValueError("expected the training release commit " + SEAL)
    return dict(protocol_commit=PROTOCOL, tag="h3-protocol-v1", training_commit=seal,
                protocol_lock_sha256=check_source(),
                budget=json.loads((ROOT/"primary.json").read_text())["budget"],
                sha256=inventory())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", metavar="SEAL_COMMIT")
    args = parser.parse_args()
    if args.create:
        data = build(args.create)
        with MANIFEST.open("x") as f:
            f.write(json.dumps(data, sort_keys=True, indent=2)+"\n")
    recorded = json.loads(MANIFEST.read_text())
    current = build(recorded["training_commit"])
    if current != recorded:
        changed = [k for k, v in current["sha256"].items() if recorded["sha256"].get(k) != v]
        raise ValueError(f"manifest or artifact mismatch: {changed}")
    print(f"H3 protocol lock and {len(current['sha256'])} SHA-256 checks verified.")


if __name__ == "__main__":
    main()
