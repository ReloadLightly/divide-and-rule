"""Frozen H3 analysis. Only a complete, hashed training release can enter the CLI."""

import argparse
import csv
import gzip
import io
import json
import math
import os
from contextlib import contextmanager
from statistics import NormalDist
from pathlib import Path

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"

import numpy as np

from .allocation import H3
from .h3_eval import ARMS, evaluate
from .h3_run import BLOCKS, MARKETS, ROOT, canonical, iter_blocks


@contextmanager
def zipped_text(path):
    with path.open("wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as z:
        with io.TextIOWrapper(z, encoding="utf-8", newline="") as stream:
            yield stream


def writer(stream, fields):
    out = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    out.writeheader()
    return out


def export(path, rows):
    with path.open("w", newline="") as f:
        writer(f, list(dict.fromkeys(k for row in rows for k in row))).writerows(rows)


def differences(arms):
    """One observation per matched block. Unavailable original scores are never imputed."""
    a, b, c, d = arms
    shared = [key for key in a if key in b and key in c and key in d]
    standard = {k: b[k]-a[k] for k in shared}
    high = {k: d[k]-c[k] for k in shared}
    return {"standard": standard, "high": high,
            "interaction": {k: high[k]-standard[k] for k in shared}}


def bootstrap(values, draws=H3["bootstrap_draws"], seed=H3["bootstrap_seed"], batch=250):
    """Same row draws for every column. Counts avoid expanding block × metric × draw."""
    n, m = values.shape
    if n < 2 or not np.isfinite(values).all():
        raise ValueError("need finite observations for every complete block")
    rng = np.random.default_rng(seed)
    means = np.empty((draws, m))
    for i in range(0, draws, batch):
        count = min(batch, draws-i)
        ids = rng.integers(0, n, size=(count, n))
        indices = ids + n*np.arange(count)[:, None]
        weights = np.bincount(indices.ravel(), minlength=count*n).reshape(count, n)
        means[i:i+count] = (weights @ values) / n
    return np.quantile(means, [.025, .975], axis=0, method="linear", overwrite_input=True)


def summarize(blocks, **options):
    """Each element contains arm means and differences computed within a single block."""
    keys = [(label, k) for label, fields in blocks[0].items() for k in fields]
    values = np.array([[block[label][k] for label, k in keys] for block in blocks], dtype=float)
    lower, upper = bootstrap(values, **options)
    mean, sd = values.mean(axis=0), values.std(axis=0, ddof=1)
    mcse = sd/math.sqrt(len(values))
    error = mcse*NormalDist().inv_cdf(.975)
    return [dict(comparison=name, metric=k, mean=mean[i], lo=lower[i], hi=upper[i],
                 sd=sd[i], mcse=mcse[i], normal_lo=mean[i]-error[i], normal_hi=mean[i]+error[i])
            for i, (name, k) in enumerate(keys)]


def decision(row):
    verdict = "support" if row["lo"] > 0 else "harm" if row["hi"] < 0 else "inconclusive"
    return dict(verdict=verdict, small=bool(abs(row["mean"]) < .05))


def associations(blocks):
    rows = []
    for arm in ARMS:
        for predictor in ("all_effective", "recent_effective", "frozen_effective",
                          "population_effective", "population_distinct"):
            for outcome in ("robust", "heldout", "holes", "br_profit"):
                x, y = (np.array([b[arm][k] for b in blocks]) for k in (predictor, outcome))
                r = None if not x.ptp() or not y.ptp() else np.corrcoef(x, y)[0, 1]
                rows.append(dict(arm=arm, predictor=predictor, outcome=outcome, pearson=r))
    return rows


def analyze(iterator, output, *, expected=BLOCKS, **options):
    output.mkdir(parents=True, exist_ok=True)
    blocks, block_rows, contrast_rows = [], [], []
    menu = heldout = training = 0
    with zipped_text(output/"pairs.csv.gz") as pairs, zipped_text(output/"matches.jsonl.gz") as matches:
        for b, data in enumerate(iterator):
            if data["block"] != b:
                raise ValueError("missing, repeated or unordered block")
            means, per_pair, extra = evaluate(data)
            if b == 0:
                pairs_out = writer(pairs, ["block", *per_pair[0].keys()])
            for row in per_pair:
                pairs_out.writerow(dict(block=b, **row))
            matches.write(canonical(dict(block=b, **extra)).decode())
            diffs = differences(means)
            blocks.append(dict(zip(ARMS, means, strict=True)) | diffs)
            for arm, mean in zip(ARMS, means):
                block_rows.append(dict(block=b, arm=arm, **mean))
                detail = extra["arms"][arm]
                heldout += sum(map(len, detail["heldout"]))
                training += sum(map(len, detail["training"]))
                menu += sum(map(len, detail["menu"]))
            for label, diff in diffs.items():
                contrast_rows.append(dict(block=b, comparison=label, **diff))
    if (len(blocks), heldout, training, menu) != (expected, expected*256, expected*256, expected*480):
        raise ValueError("incomplete evaluation budget")
    budget = dict(blocks=len(blocks), main_markets=expected*(MARKETS//5)*4,
                  holdout_markets=expected*(MARKETS//5), total_markets=expected*MARKETS,
                  heldout_matches=heldout, in_block_matches=training, full_menu=menu)
    rows = summarize(blocks, **options)
    primary = next(r for r in rows if r["comparison"] == "standard" and r["metric"] == "heldout")
    export(output/"blocks.csv", block_rows)
    export(output/"contrasts.csv", contrast_rows)
    export(output/"summary.csv", rows)
    export(output/"associations.csv", associations(blocks))
    record = {"budget": budget, "primary": primary | decision(primary)}
    (output/"primary.json").write_text(json.dumps(record, indent=2, allow_nan=False)+"\n")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(iter_blocks(args.root), args.output or args.root), indent=2))
