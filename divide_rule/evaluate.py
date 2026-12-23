"""Deterministic counterfactuals and a paired, whole-trio bootstrap."""

from statistics import NormalDist

import numpy as np

from .game import OFFERS, payoffs

FIELDS = ("", "_single", "_both", "_A", "_B", "_buyers", "_profit")
SPLITS = [k for k, pair in enumerate(OFFERS) if sum(pair) == 1200]


def bootstrap_weights(n, repeats=4000, seed=628013):
    """Row counts for n iid draws of entire training groups, with replacement."""
    return np.random.default_rng(seed).multinomial(n, [1/n]*n, size=repeats).astype(float)


def wilson(successes, n, level=.95):
    z = NormalDist().inv_cdf((1+level)/2)
    p = successes/n
    center = p + z*z/(2*n)
    radius = z*((p*(1-p) + z*z/(4*n))/n)**.5
    return max(0., (center-radius)/(1+z*z/n)), min(1., (center+radius)/(1+z*z/n))


def outcomes(runs, percent):
    """Host × offer × metric array, evaluating each policy at its own pact state."""
    table = np.empty((len(runs), len(OFFERS), len(FIELDS)))
    for i, run in enumerate(runs):
        for k, offer in enumerate(OFFERS):
            a, b = run["a"][k], run["b"][k]
            ra, rb, rs = payoffs(offer, a, b, run["on"]*percent/100)
            table[i, k] = (a+b == 0, a+b == 1, a+b == 2, ra, rb, ra+rb, rs)
    return table


def crossplay(runs, table):
    """Rows are buyers, columns suppliers. Keep own suppliers on the diagonal."""
    flags = np.array([r["on"] for r in runs], int)
    decisions = np.array([r["choice"] for r in runs], int)
    offers = decisions.T[flags]
    return table[np.arange(len(runs))[:, None], offers]


def swapped_bootstrap(runs, table, own, weights):
    """Compute the entire off-diagonal statistic without B dense match matrices.

    Factoring by pact state and offer makes the quadratic form inexpensive.
    For each resample, sum host scores by state and offer, weight by the number
    of suppliers choosing each offer, then subtract one diagonal per draw.
    """
    n, m, d = table.shape
    choices = np.array([r["choice"] for r in runs])
    flags = np.array([r["on"] for r in runs])
    totals = -(weights @ own)
    for on in (0, 1):
        idx = flags == on
        if idx.any():
            counts = weights @ np.eye(m)[choices[:, on]]
            hosts = weights[:, idx] @ table[idx].reshape(-1, m*d)
            totals += np.einsum("bo,bod->bd", counts, hosts.reshape(-1, m, d))
    return totals / (n*(n-1))


def evaluate(runs, percent, weights, probe_choices=None):
    """Return per-host scores and bootstrap replicates, keyed by metric name."""
    n = len(runs)
    if n < 2 or weights.shape[1] != n or not np.all(weights.sum(1) == n):
        raise ValueError("need at least two trios and n draws per bootstrap sample")
    idx = np.arange(n)
    table = outcomes(runs, percent)
    matches = crossplay(runs, table)
    own = matches[idx, idx]
    best = table[:, :, -1].argmax(axis=1)
    br = table[idx, best]
    policies = {
        "own": own, "uniform": table.mean(axis=1), "targeted": table[:, SPLITS].mean(axis=1),
        "br": br, "swapped": (matches.sum(axis=1)-own)/(n-1),
    }
    for k, (x, y) in enumerate(OFFERS):
        policies[f"fixed_{x}_{y}"] = table[:, k]
    if probe_choices is not None:
        policies["probe"] = table[idx, probe_choices]
    scores = {name+suffix: data[:, col] for name, data in policies.items()
              for col, suffix in enumerate(FIELDS)}
    on = np.array([r["on"] for r in runs])
    selected = np.array([r["choice"][r["on"]] for r in runs])
    visits = np.array([r["visits_on"] if r["on"] else
                       np.subtract(r["visits"], r["visits_on"]) for r in runs])
    count = visits[idx, selected]
    # For these rates there is no weak threshold on the grid. RR is a NE
    # exactly when neither retained payment would exceed the outside option.
    can_refuse = (100-on[:, None]*percent)*np.max(OFFERS, axis=1) <= 100000
    non_ne = table[:, :, 1] + table[:, :, 0] * ~can_refuse
    scores.update(active=on, robust=br[:, 0], regret=br[:, -1]-own[:, -1],
                  optimal=(br[:, -1] == own[:, -1]).astype(float),
                  holes=(1-table[:, :, 0]).sum(1), unvisited=(visits == 0).sum(1),
                  own_visits=count, other_visits=(visits.sum(1)-count)/(len(OFFERS)-1),
                  own_non_ne=non_ne[idx, selected], non_ne=non_ne.mean(1),
                  min_buyers=table[:, :, -2].min(1))
    # Conditional on the public flag. This excludes the preceding voluntary vote.
    scores["continuation_ne"] = scores["optimal"] * (scores["non_ne"] == 0)
    if probe_choices is not None:
        scores["probe_optimal"] = (scores["probe_profit"] == scores["br_profit"]).astype(float)
    samples = dict(zip(scores, (weights @ np.column_stack(list(scores.values()))/n).T))
    visitor_samples = swapped_bootstrap(runs, table, own, weights)
    for col, suffix in enumerate(FIELDS):
        samples["swapped"+suffix] = visitor_samples[:, col]
    for d in (scores, samples):
        d["gap"] = d["swapped"] - d["own"]
        d["profit_edge"] = d["own_profit"] - d["swapped_profit"]
    # Discovery is conditional on a vulnerability. Undefined hosts carry NaN.
    for name in ["own"] + (["probe"] if probe_choices is not None else []):
        metric = "discovery" if name == "own" else "probe_discovery"
        scores[metric] = np.where(scores["robust"] == 0, 1-scores[name], np.nan)
        denom = weights @ (1-scores["robust"])
        samples[metric] = np.divide(weights @ (1-scores[name]), denom,
                                    out=np.full_like(denom, np.nan, dtype=float), where=denom > 0)
    return scores, samples
