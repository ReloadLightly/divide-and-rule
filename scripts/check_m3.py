"""Audit the published M3 experiment directly from policy and offer archives.

Run from the repository root. No project imports, retraining, tuning or
resampling of individual matches. All design constants are independent.
"""
import argparse
import csv
import gzip
import json
import math
from collections import Counter
from hashlib import sha256
from itertools import product
from pathlib import Path
from statistics import fmean

import numpy as np


MENU = [(x, y) for x, y in product([100, 650, 800, 1100], repeat=2) if x+y <= 1950]
SPLITS = [MENU.index(xy) for xy in ((100, 1100), (1100, 100))]
OUTCOMES = ("", "_single", "_both", "_A", "_B", "_buyers", "_profit")
TERMS = {"A": (1, 0, 0, 0), "B": (0, 1, 0, 0), "C": (0, 0, 1, 0), "D": (0, 0, 0, 1),
         "live": (-1, 1, 0, 0), "replay": (0, 0, -1, 1), "fixed": (1, 0, -1, 0),
         "rotating": (0, 1, 0, -1), "feedback": (-1, 1, 1, -1)}
COUNTS = ("presentations", "heldout_rr", "heldout_single", "heldout_both", "heldout_profit",
          "menu_rr", "menu_single", "menu_both", "menu_profit", "qsum_A", "qsum_B")
# Key: (numerator, within-block denominator). The common panel has 64 matches.
OFFER = {"rr": ("menu_rr", 8), "single": ("menu_single", 8), "both": ("menu_both", 8),
         "profit": ("menu_profit", 8), "qdiff_A": ("qsum_A", 8), "qdiff_B": ("qsum_B", 8),
         "heldout_contribution": ("heldout_rr", 64), "uniform_contribution": ("menu_rr", 120),
         "heldout_profit_contribution": ("heldout_profit", 64),
         "uniform_profit_contribution": ("menu_profit", 120)}


def require(condition, where):
    if not condition:
        raise ValueError(f"M3 audit failed at {where}")


def compare(row, values, where):
    for key, value in values.items():
        observed = float(row[key])
        tolerance = 1e-8 if key.startswith("qsum") else 1e-10
        require(math.isfinite(observed) and math.isclose(observed, value, abs_tol=tolerance,
                                                       rel_tol=1e-11), (where, key, observed, value))


def rows(path):
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", newline="") as f:
        yield from csv.DictReader(f)


def digest(data):
    return sha256(data).hexdigest()


def archive(root, expected=800, source=None):
    allocations = None
    if source is None:
        lock = Path("configs/m3-lock.json")
        for path, checksum in json.loads(lock.read_text()).items():
            require(digest(Path(path).read_bytes()) == checksum, path)
        source = digest(lock.read_bytes())
        with Path("configs/m3-allocations.csv").open() as f:
            next(f)
            allocations = dict(csv.reader(f))
        require(len(allocations) == expected, "allocation coverage")
    seal = json.loads((root/"training-lock.json").read_text())
    require(seal["blocks"] == expected and seal["markets"] == 320_000*expected and
            seal["source"] == source and len(seal["checkpoint_sha256"]) == expected, "seal")
    policies = "policies.jsonl.gz"
    shards = [f"histories/{b:04}.bin.gz" for b in range(0, expected, 100)]
    require(set(seal["sha256"]) == {policies, *shards}, "archive coverage")
    for name, checksum in seal["sha256"].items():
        require(digest((root/name).read_bytes()) == checksum, name)
    with gzip.open(root/policies, "rb") as f:
        for shard, name in enumerate(shards):
            with gzip.open(root/name, "rb") as g:
                for index in range(min(100, expected-100*shard)):
                    block = shard*100+index
                    line, history = next(f), g.read(128_000)
                    require(digest(line+history) == seal["checkpoint_sha256"][block],
                            ("checkpoint", block))
                    data = json.loads(line)
                    require(data["source"] == source and data["block"] == block, ("policy", block))
                    if allocations is not None:
                        require(data["allocation_sha256"] == allocations[str(block)], ("seeds", block))
                    yield data, history
                require(not g.read(1), name)
        require(not f.read(1), policies)


def check_policies(arms, history):
    require(len(history) == 128_000 and set(arms) == set("ABCDH"), "block coverage")
    for offset, labels in ((0, "AC"), (64_000, "BD")):
        tape = history[offset:offset+64_000]
        require(max(tape) < 15, "invalid offer")
        visits = [[row.count(k) for k in range(15)] for row in (tape[i::8] for i in range(8))]
        for label in labels:
            require(arms[label]["history_sha256"] == digest(tape), ("chronology", label))
            require(arms[label]["visits"] == visits, ("exposure", label))
    for label, arm in arms.items():
        live = label in "ABH"
        require(arm["decisions"] == [[8000]*8]*(3 if live else 2), ("budget", label))
        require(len(arm["visits"]) == 8 and all(len(v) == 15 and sum(v) == 8000 and min(v) >= 0
                                               for v in arm["visits"]), "visits")
        if live:
            for j, k, q in zip(range(8), arm["choices"], arm["qs"], strict=True):
                require(k in range(15) and len(q) == 15 and all(0 <= x <= 1950 for x in q)
                        and q[k] == max(q), (label, "supplier", j))
        else:
            require("choices" not in arm and "qs" not in arm, "unexpected replay supplier")
        for role in ("a", "b"):
            for i, actions, q in zip(range(8), arm[role], arm["q"+role], strict=True):
                require(len(q) == 30 and all(0 <= x <= 1000 for x in q), ("values", label, role, i))
                for k, action in zip(range(15), actions, strict=True):
                    require(action in (0, 1) and q[2*k+action] >= q[2*k+1-action],
                            ("greediness", label, role, i, k))


def ledger(arm, i, panel, counts):
    """Score a buyer pair using only decisions and the equal-sharing identity."""
    menu, actions, gaps = [], [], []
    for k, (x, y) in enumerate(MENU):
        a, b = arm["a"][i][k], arm["b"][i][k]
        actions.append(2*a+b)
        paid = x*a + y*b
        buyers = paid or 2000
        profit = 1950-paid if paid else 0
        menu.append((not paid, a != b, a == b == 1, buyers/2, buyers/2, buyers, profit))
        gaps.append([arm[role][i][2*k+1]-arm[role][i][2*k] for role in ("qa", "qb")])
        counts[k, 5:] += [*menu[-1][:3], profit, *gaps[-1]]
    for k in panel:
        counts[k, :5] += [1, *menu[k][:3], menu[k][-1]]
    best = max(range(15), key=lambda k: menu[k][-1])
    score = {}
    for name, indices in (("uniform", range(15)), ("targeted", SPLITS),
                          ("br", [best]), ("heldout", panel)):
        cols = zip(*(menu[j] for j in indices))
        score.update({name+s: fmean(col) for s, col in zip(OUTCOMES, cols, strict=True)})
    rr = [int(row[0]) for row in menu]
    heldout = [rr[k] for k in panel]
    require(sum(n*rr[k] for k, n in Counter(panel).items()) == sum(heldout), "panel")
    score.update(robust=all(rr), split_both=all(rr[k] for k in SPLITS), holes=15-sum(rr),
                 min_buyers=min(row[5] for row in menu), non_ne=score["uniform_single"],
                 inferior=score["uniform_both"], qdiff_A=fmean(x for x, y in gaps),
                 qdiff_B=fmean(y for x, y in gaps))
    return score, actions, heldout, best


def reconstruct(data, history, matches, pairs, details):
    arms = data["arms"]
    block = data["block"]
    check_policies(arms, history)
    panel = arms["H"]["choices"]
    require(matches["block"] == block and matches["panel"] == panel, ("panel", block))
    totals = np.zeros((4, 15, len(COUNTS)))
    scores = []
    for label, counts in zip("ABCD", totals, strict=True):
        results = matches["arms"][label]
        values = []
        for i in range(8):
            value, menu, heldout, best = ledger(arms[label], i, panel, counts)
            require(menu == results["menu"][i] and heldout == results["heldout"][i]
                    and best == results["br"][i], ("tournament", block, label, i))
            row = next(pairs)
            require(row["arm"] == label, "pair arm")
            compare(row, dict(block=block, pair=i, **value), (block, label, i))
            values.append(value)
        scores.append({k: fmean(row[k] for row in values) for k in values[0]})
        require(scores[-1]["heldout"] == results["heldout_dot"], "panel frequencies")
        for k, (x, y) in enumerate(MENU):
            row = next(details)
            require(row["arm"] == label, "offer arm")
            metrics = dict(zip(COUNTS, counts[k]))
            compare(row, dict(block=block, offer=k, x=x, y=y, **metrics), (block, label, k))
    return scores, totals


def direct_bootstrap(sample, draws=20_000):
    """Index entire matched blocks with replacement. Never expand match rows."""
    rng = np.random.default_rng(31_000_000)
    n, m = sample.shape
    means = np.empty((draws, m))
    for j in range(0, draws, 25):
        batch = means[j:j+25]
        ids = rng.choice(n, size=(len(batch), n), replace=True)
        batch[:] = sample[ids].mean(axis=1)
    return np.percentile(means, [2.5, 97.5], axis=0, method="linear")


def estimates(root, series, primary, draws):
    selected = [(label, "", k) for label in TERMS
                for k in ("heldout", "uniform", "robust", "br_profit", "heldout_profit")]
    selected.extend(("feedback", str(k), m) for k in range(15)
                    for m in ("both", "heldout_contribution"))
    bounds = direct_bootstrap(np.column_stack([series[k] for k in selected]), draws)
    limits = dict(zip(selected, bounds.T))
    seen = set()
    for file in ("summary.csv", "offer_summary.csv"):
        for row in rows(root/file):
            key = row["comparison"], row.get("offer", ""), row["metric"]
            require(key not in seen, ("duplicate", key))
            seen.add(key)
            x = series[key]
            mean, sd = fmean(x), x.std(ddof=1)
            se = sd/math.sqrt(len(x))
            error = 1.959963984540054*se
            check = dict(mean=mean, sd=sd, mcse=se, normal_lo=mean-error, normal_hi=mean+error)
            if key in limits:
                check["lo"], check["hi"] = limits[key]
            compare(row, check, key)
            if key == ("feedback", "", "heldout"):
                compare(primary, check, "primary")
                lo, hi = limits[key]
                verdict = "support" if hi < 0 else "opposite" if lo > 0 else "inconclusive"
                require(primary["comparison"] == "feedback" and primary["metric"] == "heldout"
                        and primary["verdict"] == verdict, "primary decision")
                report = f"Feedback {mean*100:.5f} pp, 95% CI [{lo*100:.5f}, {hi*100:.5f}] pp, {verdict}"
    require(seen == series.keys(), "missing summary")
    print(report)
    print(f"Verified {len(x)} complete blocks, {len(series)} series and {len(selected)} direct-index intervals.")


def audit_tables(root, records, expected=800, draws=20_000):
    record = json.loads((root/"primary.json").read_text())
    n = expected*64_000
    require(record["budget"] == dict(blocks=expected, live_markets=2*n, replay_markets=2*n,
            holdout_markets=n, total_markets=5*n, heldout_matches=256*expected, full_menu=480*expected),
            "budget")
    blocks, contrasts, pairs, details, offers = (rows(root/path) for path in (
        "blocks.csv", "contrasts.csv", "pairs.csv.gz", "offer_blocks.csv.gz", "offers.csv"))
    series, raw = {}, np.empty((expected, 4, 15, len(COUNTS)))
    with gzip.open(root/"matches.jsonl.gz", "rt") as matches:
        for b, (data, history), line in zip(range(expected), records, matches, strict=True):
            require(data["block"] == b, "block order")
            scores, raw[b] = reconstruct(data, history, json.loads(line), pairs, details)
            for label, weights in TERMS.items():
                values = {key: math.fsum(w*r[key] for w, r in zip(weights, scores))
                          for key in scores[0]}
                row = next(blocks if label in "ABCD" else contrasts)
                require(row.get("arm", row.get("comparison")) == label, "block label")
                compare(row, dict(block=b, **values), (b, label))
                for key, value in values.items():
                    series.setdefault((label, "", key), []).append(value)
    series = {key: np.array(col) for key, col in series.items()}
    for label, weights in TERMS.items():
        counts = sum(w*raw[:, j] for j, w in enumerate(weights))
        counts[:, :, 0] = raw[:, 0, :, 0]
        for k, (x, y) in enumerate(MENU):
            row = next(offers)
            require(row["comparison"] == label, "offer contrast label")
            totals = dict(zip(COUNTS, counts[:, k].sum(axis=0)))
            compare(row, dict(offer=k, x=x, y=y, **totals), (label, k))
            for field, (metric, denominator) in OFFER.items():
                v = counts[:, k, COUNTS.index(metric)]/denominator
                compare(row, {field: fmean(v)}, (label, k))
                series[label, str(k), field] = v
        for field in ("heldout", "uniform", "heldout_profit", "uniform_profit"):
            summed = sum(series[label, str(k), field+"_contribution"] for k in range(15))
            require(np.allclose(series[label, "", field], summed, rtol=0, atol=1e-10), (label, field))
    for stream in (blocks, contrasts, pairs, details, offers):
        require(next(stream, None) is None, "unexpected records")
    estimates(root, series, record["primary"], draws)


def audit(root, expected=800, draws=20_000, source=None):
    audit_tables(root, archive(root, expected, source), expected, draws)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("results/m3"))
    audit(parser.parse_args().root)
