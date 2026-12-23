"""Historical checks use copies. No command writes to the reference files."""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .game import OFFERS
from .study import ROOT, load_runs


def historical(runs, regime, percent):
    """Rebuild the exact JS schema independently with integer counts."""
    n = len(runs)
    totals, chosen = [0]*len(OFFERS), [0]*len(OFFERS)
    own = swapped = robust = active = 0
    for host in runs:
        on = host["on"]
        active += on
        resist = [int(a+b == 0) for a, b in zip(host["a"], host["b"], strict=True)]
        chosen[host["choice"][on]] += 1
        own += resist[host["choice"][on]]
        robust += all(resist)
        swapped += sum(resist[other["choice"][on]] for other in runs if other is not host)
        for k, r in enumerate(resist):
            totals[k] += r
    splits = sum(totals[k] for k, (x, y) in enumerate(OFFERS) if x+y == 1200)
    by_offer = [dict(a=x, b=y, pairsRejecting=totals[k], suppliersChoosing=chosen[k])
                for k, (x, y) in enumerate(OFFERS)]
    return dict(pact=regime, sharePercent=percent, pactActive=active,
                pairsRejectingOwn=own, pairsRejectingAll=robust, byOffer=by_offer,
                rejectionPercent=dict(targeted=100*splits/(2*n), uniform=100*sum(totals)/(15*n),
                                      swapped=100*swapped/(n*(n-1)), own=100*own/n))


def replay():
    with tempfile.TemporaryDirectory() as folder:
        scratch = Path(folder)
        shutil.copytree("reference", scratch/"reference")
        (scratch/"results").mkdir()
        env = {k: v for k, v in os.environ.items() if k not in ("SEEDS", "ROUNDS", "GAIN")}
        data = subprocess.check_output(["node", "reference/divide-and-rule.mjs", "--json"],
                                       cwd=scratch, env=env)
        (scratch/"results/baseline.json").write_bytes(data)
        subprocess.run(["node", "reference/figure.mjs"], cwd=scratch, check=True)
        for file in ("results/baseline.json", "results/rejection.svg"):
            if (scratch/file).read_bytes() != Path(file).read_bytes():
                raise ValueError(f"JS replay diverges at {file}")
            print(f"Exact byte match for {file}")


def verify(root=ROOT):
    expected = json.loads(Path("results/baseline.json").read_text())
    actual = dict(seeds=300, rounds=8000, gain=.08, results=[])
    for regime in ("required", "optional"):
        for percent in range(50, -1, -5):
            runs = load_runs("parity", regime, percent, root)
            row = historical(runs, regime, percent)
            if row != expected["results"][len(actual["results"])]:
                raise ValueError(f"mismatch in {regime} {percent}: {row}")
            actual["results"].append(row)
    if actual != expected:
        raise ValueError("unexpected design")
    print("All 22 Python cells match every historical aggregate.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", action="store_true")
    if parser.parse_args().node:
        replay()
    verify()
