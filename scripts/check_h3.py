"""Independent post-analysis audit. Read only an already evaluated H3 release.

Run from the repository root with Python 3.10 and NumPy. No project imports.
The design constants here deliberately do not come from the production code.
"""

import argparse
import csv
import gzip
import json
import math
from collections import Counter
from pathlib import Path
from statistics import fmean
from itertools import product

import numpy as np

MENU = [xy for xy in product((100, 650, 800, 1100), repeat=2) if sum(xy) <= 1950]
SPLITS = [MENU.index(xy) for xy in ((1100, 100), (100, 1100))]
FIELDS = ("", "_single", "_both", "_A", "_B", "_buyers", "_profit")
LABELS = ("A", "B", "C", "D", "standard", "high", "interaction")
# Recompute percentile intervals on the shared draws for these outcomes.
INTERVALS = ("heldout", "robust", "uniform", "br_profit", "training_profit",
             "heldout_profit", "final_profit", "population_effective")


def require(condition, where):
    if not condition:
        raise ValueError(f"H3 audit mismatch at {where}")


def compare(row, expected, where):
    for k, v in expected.items():
        x = float(row[k])
        require(math.isfinite(x) and math.isclose(x, v, rel_tol=1e-11, abs_tol=1e-11),
                (where, k, x, v))


def diversity(counts, name):
    probabilities = [n / sum(counts) for n in counts if n]
    h = math.fsum(-p*math.log(p) for p in probabilities)
    return {name+"_"+k: v for k, v in (
        ("entropy", h), ("effective", math.exp(h)), ("distinct", len(probabilities)),
        ("top", max(probabilities)), ("hhi", math.fsum(p*p for p in probabilities)))}


def pair_scores(arm, i, panel, fixed):
    menu = []
    for (x, y), a, b in zip(MENU, arm["a"][i], arm["b"][i], strict=True):
        require(a in (0, 1) and b in (0, 1), "action")
        # At equal sharing the two buyers split the total paid to signers.
        paid = x*a + y*b
        total = paid or 2000
        menu.append((paid == 0, a != b, a == b == 1, total/2, total/2, total,
                     1950-paid if paid else 0))
    k = max(range(15), key=lambda j: menu[j][-1])
    choices = arm["choices"]
    last = choices[arm["last"][i]]
    probes = {"heldout": panel, "training": choices, "final": [last],
              "uniform": range(15), "targeted": SPLITS, "br": [k]}
    if fixed:
        probes["original"] = [choices[i]]
    scores = {}
    for name, indices in probes.items():
        # Enumerate each supplier identity, including repeated actions.
        columns = zip(*(menu[j] for j in indices))
        scores.update({name+field: fmean(col) for field, col in zip(FIELDS, columns, strict=True)})
    exposed = [choices[j] for j, rounds in enumerate(arm["encounters"][i]) if rounds]
    scores.update(holes=sum(not v[0] for v in menu), robust=all(v[0] for v in menu),
                  split_both=all(menu[j][0] for j in SPLITS), identities=len(exposed),
                  min_buyers=min(v[5] for v in menu), non_ne=fmean(v[1] for v in menu),
                  final_miss=menu[last][0] and menu[k][-1] > 0,
                  final_regret=menu[k][-1]-menu[last][-1],
                  final_optimal=menu[k][-1] == menu[last][-1])
    for name, counts in (("all", arm["visits"][i]), ("recent", arm["recent"][i]),
                         ("frozen", list(Counter(exposed).values())),
                         ("population", list(Counter(choices).values()))):
        scores.update(diversity(counts, name))
    return scores


def reconstruct(block):
    arms = block["arms"]
    panel = arms["H"]["choices"]
    for label in "ABCDH":
        arm = arms[label]
        require(arm["decisions"] == [[8000]*8]*3, "agent clocks")
        require(len(arm["choices"]) == 8 and all(k in range(15) for k in arm["choices"]),
                "supplier offers")
        for i in range(8):
            expected = [1000]*8 if label in "BD" else [8000*int(j == i) for j in range(8)]
            require(arm["encounters"][i] == expected and sum(arm["visits"][i]) == 8000
                    and sum(arm["recent"][i]) == 800, "training counts")
    values = {}
    for label in "ABCD":
        arm = arms[label]
        pairs = [pair_scores(arm, i, panel, label in "AC") for i in range(8)]
        values[label] = {k: fmean(p[k] for p in pairs) for k in pairs[0]}
        freq = Counter(panel)
        n = sum(nk * sum(arm["a"][i][k] == arm["b"][i][k] == 0 for i in range(8))
                for k, nk in freq.items())
        require(n/64 == values[label]["heldout"], "panel frequencies")
    for metric in values["B"]:
        std = values["B"][metric] - values["A"][metric]
        high = values["D"][metric] - values["C"][metric]
        for label, contrast in zip(LABELS[4:], (std, high, high-std)):
            values.setdefault(label, {})[metric] = contrast
    return values


def table(path, keys):
    result = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = tuple(row[k] for k in keys)
            require(key not in result, (path, "duplicate", key))
            result[key] = row
    return result


def direct_bootstrap(values):
    """Resample the raw 800 block observations. No weights or matrix multiplication."""
    rng = np.random.default_rng(8_000_000)
    draws = np.empty((20_000, values.shape[1]))
    for start in range(0, len(draws), 32):
        indices = rng.integers(800, size=(32, 800))
        draws[start:start+32] = values[indices].mean(axis=1)
    return np.percentile(draws, (2.5, 97.5), axis=0, method="linear")


def audit(root):
    record = json.loads((root/"primary.json").read_text())
    require(record["budget"] == dict(blocks=800, main_markets=204_800_000,
            holdout_markets=51_200_000, total_markets=256_000_000,
            heldout_matches=204_800, in_block_matches=204_800, full_menu=384_000), "budget")
    blocks = table(root/"blocks.csv", ("block", "arm"))
    contrasts = table(root/"contrasts.csv", ("block", "comparison"))
    summary = table(root/"summary.csv", ("comparison", "metric"))
    require((len(blocks), len(contrasts)) == (3200, 2400), "block coverage")
    series = {}
    with gzip.open(root/"policies.jsonl.gz", "rt") as stream:
        for b, line in zip(range(800), stream, strict=True):
            data = json.loads(line)
            require(data["block"] == b, "block order")
            for label, scores in reconstruct(data).items():
                row = (blocks if label in "ABCD" else contrasts)[str(b), label]
                compare(row, scores, (b, label))
                for metric, value in scores.items():
                    series.setdefault((label, metric), []).append(value)
    require(series.keys() == summary.keys(), "summary coverage")
    selected = list(product(LABELS, INTERVALS))
    limits = direct_bootstrap(np.column_stack([series[k] for k in selected]))
    bounds = dict(zip(selected, limits.T))
    for key, observations in series.items():
        x = np.array(observations)
        avg, sd = x.mean(), x.std(ddof=1)
        se = sd / math.sqrt(800)
        half = 1.959963984540054 * se
        stats = dict(mean=avg, sd=sd, mcse=se, normal_lo=avg-half, normal_hi=avg+half)
        if key in bounds:
            stats["lo"], stats["hi"] = bounds[key]
        compare(summary[key], stats, key)
        if key == ("standard", "heldout"):
            compare(record["primary"], stats, "primary.json")
            lo, hi = bounds[key]
            verdict = "support" if lo > 0 else "harm" if hi < 0 else "inconclusive"
            require(record["primary"]["verdict"] == verdict and
                    record["primary"]["small"] == bool(abs(avg) < .05), "decision")
            print(f"Primary {100*avg:.4f} pp, 95% CI [{100*lo:.4f}, {100*hi:.4f}] pp, {verdict}")
    print(f"Verified 800 paired blocks, {len(series)} summary series and "
          f"{len(selected)} direct-index bootstrap intervals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("results/h3"))
    audit(parser.parse_args().root)
