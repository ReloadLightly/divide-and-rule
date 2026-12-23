"""Rebuild outcome archives, interval estimates and prospective contrasts."""

import argparse
import csv
import gzip
import io
import os
from pathlib import Path
from time import monotonic

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np

from .evaluate import bootstrap_weights, evaluate, wilson
from .learning import probe
from .study import ROOT, design, load_runs
from .verify import verify


def fmt(value):
    return "" if np.isnan(value) else f"{value:.12g}"


def interval(draws, level=.95):
    finite = draws[np.isfinite(draws)]
    if not len(finite):
        return np.nan, np.nan
    return np.quantile(finite, [(1-level)/2, (1+level)/2])


def summarize(key, metric, scores, samples):
    values = scores[np.isfinite(scores)]
    n = len(values)
    mean = values.mean() if n else np.nan
    lo, hi = interval(samples)
    binary = metric in {"own", "active", "robust", "optimal", "discovery",
                        "probe_discovery", "probe_optimal", "probe"} or (
        metric.startswith("fixed_") and metric.count("_") == 2)
    bounds = wilson(values.sum(), n) if binary and n else (np.nan, np.nan)
    return [*key, metric, *map(fmt, (mean, lo, hi)), n, *map(fmt, bounds)]


def contrasts(data):
    """Paired by seed. Both sides of a contrast use the same replicate index."""
    main = ("replication", "required", 50)
    zero = ("replication", "required", 0)
    for label, metric, left, right, level in [
        ("H1", "uniform", main, zero, .975),
        ("H2", "gap", main, None, .975),
        ("H2_profit", "profit_edge", main, None, .95),
        *[("sharing", m, main, zero, .95) for m in ("own", "swapped", "robust", "own_buyers")],
        *[("sensitivity", m, key, ("replication", key[1], 50), .95)
          for key in data if key[0] not in ("parity", "replication")
          for m in ("active", "gap", "uniform", "robust", "own", "swapped")],
    ]:
        mean, draws = data[left][metric]
        if right:
            base, ref = data[right][metric]
            mean, draws = mean-base, draws-ref
        name = lambda key: "_".join(map(str, key)) if key else ""
        yield [label, metric, name(left), name(right), level, fmt(mean),
               *map(fmt, interval(draws, level))]


def run(root=ROOT, output=Path("results")):
    verify(root)
    output.mkdir(exist_ok=True, parents=True)
    weights = bootstrap_weights(300)
    cache = {}
    start = monotonic()
    with (output/"summary.csv").open("w", newline="") as out, \
        (output/"groups.csv.gz").open("wb") as raw, \
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped, \
        io.TextIOWrapper(zipped, newline="") as per_group:
        summary = csv.writer(out, lineterminator="\n")
        group_table = csv.writer(per_group, lineterminator="\n")
        columns = ["study", "regime", "percent"]
        summary.writerow(columns + ["metric", "mean", "lo", "hi", "n", "wilson_lo", "wilson_hi"])
        for study, regime, percent, params in design():
            key = study, regime, percent
            runs = load_runs(*key, root)
            first = params["first_seed"]
            if [r["seed"] for r in runs] != list(range(first, first+300)):
                raise ValueError(f"seed block mismatch {key}")
            probe_choices = None
            if key == ("replication", "required", 50):
                print("Training 300 new suppliers against frozen pairs (2,400,000 episodes)", flush=True)
                probe_choices = [probe(r, 200001+i) for i, r in enumerate(runs)]
                with (output/"probe.csv").open("w", newline="") as f:
                    writer = csv.writer(f, lineterminator="\n")
                    writer.writerow(["buyer_seed", "supplier_seed", "offer_index"])
                    writer.writerows((r["seed"], 200001+i, probe_choices[i]) for i, r in enumerate(runs))
            scores, samples = evaluate(runs, percent, weights, probe_choices)
            for k in scores:
                summary.writerow(summarize(key, k, scores[k], samples[k]))
            if not cache:
                # Fixed-offer scores are recoverable directly from each policy.
                names = [k for k in scores if not k.startswith("fixed_")]
                group_table.writerow(columns + ["seed"] + names)
            for i, r in enumerate(runs):
                group_table.writerow([*key, r["seed"], *[fmt(scores[k][i]) for k in names]])
            cache[key] = {k: (scores[k].mean(), samples[k].copy()) for k in
                          ("active", "gap", "uniform", "robust", "own", "swapped",
                           "own_buyers", "profit_edge")}
            print(f"{monotonic()-start:.1f}s | {study} {regime} {percent}% | "
                  f"own {scores['own'].mean():.3%} swapped {scores['swapped'].mean():.3%}", flush=True)
    with (output/"contrasts.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["test", "metric", "cell", "subtract", "level", "effect", "lo", "hi"])
        writer.writerows(contrasts(cache))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    run(args.root, args.output)
