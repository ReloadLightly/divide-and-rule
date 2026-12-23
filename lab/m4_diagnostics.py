"""Post-analysis accounting. Decompose held-out gains by the intervened row."""
from collections import Counter
import csv
import gzip
from pathlib import Path
import json
import numpy as np

from .reference import check

COMPARISONS = ["active-blind", "active-once", "early-base", "early-late", "earlyR-lateR"]
COLUMNS = ["panel", "same_offer", "other_offers", "AA_to_RR", "RR_to_AA"]
FIELDS = ["comparison", "metric", "mean", "lo", "hi"]


def decompose(r):
    panel = [p["choice"] for p in r["panel"]]
    weights = Counter(panel)
    rows = []
    # The protocol's 16 asymmetric slots are independent pairs, not 16
    # independent panel draws. Keep the entire block as the sampling unit.
    for contrast in COMPARISONS:
        first, second = contrast.split("-")
        aggregate = [0]*5
        for case in r["data"][:16]:
            k, arms = case["k"], case["a"]
            a, b = arms[first], arms[second]
            for arm in ("early", "late"):
                # No nonfocal row can know what happened in the initial trial.
                left, right = arms[arm]["policy"], arms[arm+"R"]["policy"]
                check(left[:k]+left[k+1:] == right[:k]+right[k+1:], "cross-row leakage")
            delta = [(p == "0")-(q == "0") for p, q in zip(a["policy"], b["policy"], strict=True)]
            direct = sum(delta[j] for j in panel)
            own = weights[k]*delta[k]
            elsewhere = sum(w*delta[j] for j, w in weights.items() if j != k)
            check(direct == own+elsewhere, "offer arithmetic")
            # Exclude mixed/tied endpoints from reversal counts only.
            statuses = [r["path"][-1][1] for r in (b, a)]
            for j, v in enumerate([direct, own, elsewhere, statuses == [3, 0], statuses == [0, 3]]):
                aggregate[j] += v
        rows.append([v/(128 if j < 3 else 16) for j, v in enumerate(aggregate)])
    check(rows[-1][2] == rows[-2][2], "alternative-offer identity")
    return rows


def diagnostics(root=Path("results/lab/m4")):
    data = []
    for file in sorted((root/"raw").glob("*.jsonl.gz")):
        with gzip.open(file) as f:
            for row in map(json.loads, f):
                check(row["block"] == len(data), "block order")
                data.append(decompose(row))
    arr = np.array(data)
    check(arr.shape == (1000, len(COMPARISONS), len(COLUMNS)), "diagnostic sample")
    means = arr.mean(axis=0)
    with (root/"summary.csv").open() as f:
        reported = {r["endpoint"]: r for r in csv.DictReader(f)}
    draws = np.empty((20000, *means.shape))
    rng = np.random.default_rng(390000000)
    for i in range(0, 20000, 50):
        draws[i:i+50] = arr[rng.integers(1000, size=(50, 1000))].mean(axis=1)
    lo, hi = np.quantile(draws, [.025, .975], axis=0)
    lines = []
    for i, contrast in enumerate(COMPARISONS):
        for j, name in enumerate(COLUMNS):
            result = [means[i, j], lo[i, j], hi[i, j]]
            if j == 0:
                saved = reported["mixed/"+contrast+"/panel"]
                check(np.allclose(result, [float(saved[k]) for k in ("mean", "lo", "hi")]),
                      "panel reconstruction")
            lines.append([contrast, name, *result])
    with (root/"accounting.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(lines)


if __name__ == "__main__":
    diagnostics()
