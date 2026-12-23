"""Paired block inference. Each endpoint supplies a numerator and a denominator."""
import csv
import gzip
import io
import math
from statistics import NormalDist

import numpy as np

from .archive import checkpoint, decode, dev_version, encode, module, records, require, sha, train, write


def menu_scores(policy, panel):
    """Binary joint refusal, accepted payments and exact profit maximization."""
    from divide_rule.game import OFFERS
    profits = []
    for (x, y), state in zip(OFFERS, map(int, policy), strict=True):
        paid = x*(state//2) + y*(state % 2)
        profits.append(1950-paid if paid else 0)
    return dict(panel=sum(profits[j] == 0 for j in panel)/len(panel),
                panelProfit=sum(profits[j] for j in panel)/len(panel),
                uniform=profits.count(0)/15, robust=int(max(profits) == 0),
                worst=max(profits))


def contrast(rows, name, terms):
    """Linear contrasts applied before resampling, on a common population."""
    first = rows[next(iter(terms))]
    rows[name] = {k: sum(rows[arm][k]*weight for arm, weight in terms.items())
                  for k in first}


def summarize(cfg, names, numer, denom):
    """Common resamples. Batch multiplicities and slice endpoints to bound memory."""
    b, draws = cfg["blocks"], cfg["draws"]
    require(numer.shape == denom.shape == (b, len(names)) and b > 1 and
            np.isfinite(numer).all() and np.isfinite(denom).all() and (denom >= 0).all()
            and (numer[denom == 0] == 0).all(), "invalid block statistics")
    rng = np.random.default_rng(cfg["bootstrap"])
    counts = np.empty((draws, b), dtype=np.uint16)
    for start in range(0, draws, 100):
        n = min(100, draws-start)
        idx = rng.integers(0, b, (n, b))
        counts[start:start+n] = np.bincount((idx+np.arange(n)[:, None]*b).ravel(),
                                             minlength=n*b).reshape(n, b)
    for start in range(0, len(names), 96):
        keys = names[start:start+96]
        x = numer[:, start:start+96].copy()
        n = denom[:, start:start+96].copy()
        sample = np.empty((draws, len(keys)))
        for j in range(0, draws, 250):
            w = counts[j:j+250].astype(float)
            total = w@n
            with np.errstate(invalid="ignore"):
                sample[j:j+250] = (w@x)/total
        for i, key in enumerate(keys):
            num, den = x[:, i].sum(), n[:, i].sum()
            primary = key == cfg["primary"]
            alpha = .05/3 if primary else .05
            empty = int(np.isnan(sample[:, i]).sum())
            mean = sd = se = lo = hi = None
            decision = "inconclusive" if primary else "descriptive"
            if den:
                mean = num/den
                sd = float(((x[:, i]-mean*n[:, i])/n[:, i].mean()).std(ddof=1))
                se = sd/math.sqrt(b)
                if not empty:
                    lo, hi = np.quantile(sample[:, i], [alpha/2, 1-alpha/2])
                    if primary and lo != hi and (lo > 0 or hi < 0):
                        decision = "support" if mean*cfg["direction"] > 0 else "opposite"
            yield dict(endpoint=key, numerator=num, denominator=den, mean=mean,
                       lo=lo, hi=hi, coverage=1-alpha, sd=sd, mcse=se,
                       nonempty=int(np.count_nonzero(n[:, i])), empty_draws=empty,
                       decision=decision)


def csv_bytes(rows):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def analyze(cfg, root):
    # No file output before successful consumption and verification of all shards.
    m = module(cfg)
    for b, data in enumerate(records(cfg, root)):
        stats = m.endpoints(data, cfg)
        if b == 0:
            names = sorted(stats)
            require(cfg["primary"] in stats, "missing primary")
            x = np.empty((cfg["blocks"], len(names)))
            n = np.empty_like(x)
        require(sorted(stats) == names, "inconsistent estimands")
        x[b], n[b] = zip(*(stats[k] for k in names))
    summary = list(summarize(cfg, names, x, n))
    primary = next(r for r in summary if r["endpoint"] == cfg["primary"])
    files = {"summary.csv": csv_bytes(summary)}
    for label, arr in [("numerators", x), ("denominators", n)]:
        buf = io.StringIO()
        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(["block", *names])
        for b, row in enumerate(arr):
            writer.writerow([b, *row])
        files[label+".csv.gz"] = gzip.compress(buf.getvalue().encode(), mtime=0)
    for name, data in files.items():
        write(root/name, data)
    report = dict(primary=primary, seal=sha((root/"seal.json").read_bytes()),
                  files={k: sha(v) for k, v in files.items()})
    write(root/"analysis.json", encode(report))
    return primary


def pilot(cfg, work, workers, count):
    train(cfg, work, workers, development=True, count=count)
    rows = []
    for b in range(count):
        line = checkpoint(work, cfg, b, True, dev_version(cfg))
        x, n = module(cfg).endpoints(decode(line, cfg, b, True), cfg)[cfg["primary"]]
        rows.append(dict(block=b, numerator=x, denominator=n, raw_sha256=sha(line)))
    write(work/"pilot.csv", csv_bytes(rows))
    num = np.array([r["numerator"] for r in rows])
    den = np.array([r["denominator"] for r in rows])
    influence = (num-den*num.sum()/den.sum())/den.mean()
    sd = float(influence.std(ddof=1))
    return dict(development=count, sd=sd,
                projected_half_width=NormalDist().inv_cdf(1-.05/6)*sd/math.sqrt(cfg["blocks"]))
