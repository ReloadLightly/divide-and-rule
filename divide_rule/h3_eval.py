"""H3 frozen tournaments, exact menu probes and exposure summaries.

Rows are buyer pairs in their original order. Panel columns are supplier IDs,
including distinct suppliers choosing identical offers. No random draws here.
"""

import numpy as np

from .evaluate import FIELDS, SPLITS, outcomes
from .game import OFFERS

N, M = 8, len(OFFERS)
ARMS = "ABCD"


def _integers(data, shape, limit=None):
    x = np.asarray(data)
    if (x.shape != shape or x.dtype.kind not in "iu" or np.any(x < 0)
            or (limit is not None and np.any(x >= limit))):
        raise ValueError(f"invalid integer array for shape {shape}")
    return x.astype(np.int64, copy=False)


def diversity(counts):
    """Compute row-wise probabilities and diversity. A zero frequency contributes 0."""
    total = counts.sum(axis=1, keepdims=True)
    if np.any(total <= 0):
        raise ValueError("empty exposure window")
    p = counts / total
    entropy = -(p * np.log(p, out=np.zeros_like(p), where=p > 0)).sum(axis=1)
    return p, dict(entropy=entropy, effective=np.exp(entropy), hhi=(p*p).sum(axis=1),
                   top=p.max(axis=1), distinct=(p > 0).sum(axis=1))


def _exposure(arm, choices, scores, extra):
    full = _integers(arm["visits"], (N, M))
    recent = _integers(arm["recent"], (N, M))
    meetings = _integers(arm["encounters"], (N, N))
    if (np.any(recent > full) or np.ptp(full.sum(1)) or np.ptp(recent.sum(1))
            or not np.array_equal(full.sum(1), meetings.sum(1))):
        raise ValueError("inconsistent offer and opponent counts")
    encountered = meetings > 0
    scores["identities"] = encountered.sum(axis=1)
    # Count each encountered ID once, including IDs with duplicate greedy actions.
    one_hot = np.eye(M, dtype=int)[choices]
    windows = {"all": full, "recent": recent, "frozen": encountered @ one_hot,
               "population": one_hot.sum(0, keepdims=True)}
    extra["exposure"] = {}
    for name, counts in windows.items():
        probs, stats = diversity(counts)
        for metric, values in stats.items():
            scores[f"{name}_{metric}"] = np.broadcast_to(values, (N,))
        # Nonlinear measures on pooled counts need not equal means over pairs.
        pooled = counts.sum(axis=0, keepdims=True)
        freq, pooled_stats = diversity(pooled)
        extra["exposure"][name] = {
            "counts": counts.tolist(), "frequencies": probs.tolist(),
            "pooled_counts": pooled[0].tolist(), "pooled_frequencies": freq[0].tolist(),
            "pooled": {k: v.item() for k, v in pooled_stats.items()},
        }


def _arm(name, arm, panel):
    a = _integers(arm["a"], (N, M), 2)
    b = _integers(arm["b"], (N, M), 2)
    choices = _integers(arm["choices"], (N,), M)
    last = _integers(arm["last"], (N,), N)
    if not np.array_equal(np.sort(last), np.arange(N)):
        raise ValueError("last matching must be a permutation")
    rows = np.arange(N)
    table = outcomes([dict(a=x, b=y, on=1) for x, y in zip(a, b)], 50)
    heldout = table[:, panel]
    training = table[:, choices]
    # Method 1 enumerates all 64 matches, preserving supplier multiplicity.
    rr = heldout[:, :, 0]
    # Method 2 uses only the empirical offer distribution and per-offer refusal
    # probabilities, independently computed from frozen binary decisions.
    p = np.bincount(panel, minlength=M) / N
    refuse = (a == 0) & (b == 0)
    dot = p @ refuse.mean(axis=0)
    if rr.mean() != dot or not np.array_equal(rr.mean(1), refuse @ p):
        raise ArithmeticError("held-out tournament and offer-distribution scores disagree")

    # All feasible deals have positive profit when there is a signature.
    # First maximizing offer for payoff reporting. Tied maxima count as optimal.
    best = table[:, :, -1].argmax(1)
    evaluations = {
        "heldout": heldout.mean(1), "training": training.mean(1),
        "final": training[rows, last], "uniform": table.mean(1),
        "targeted": table[:, SPLITS].mean(1), "br": table[rows, best],
    }
    if name in "AC":
        if not np.array_equal(last, rows):
            raise ValueError("fixed assignment changed")
        evaluations["original"] = training[rows, rows]
    scores = {label+suffix: values[:, j] for label, values in evaluations.items()
              for j, suffix in enumerate(FIELDS)}
    # At 50%, both retained offers are below 1,000. RR and AA are strict
    # equilibria for every deal. Only unilateral signatures violate Nash.
    scores.update(
        robust=refuse.all(1).astype(int), split_both=refuse[:, SPLITS].all(1).astype(int),
        holes=(~refuse).sum(1), min_buyers=table[:, :, -2].min(1),
        non_ne=(a != b).mean(1), final_regret=scores["br_profit"]-scores["final_profit"],
        final_miss=((scores["final"] == 1) & ~refuse.all(1)).astype(int),
        final_optimal=(scores["br_profit"] == scores["final_profit"]).astype(int),
    )
    if not np.array_equal(scores["robust"], scores["br"]):
        raise ArithmeticError("best-response and full-menu resistance disagree")
    extra = {
        "heldout": rr.astype(int).tolist(), "heldout_dot": float(dot),
        "training": training[:, :, 0].astype(int).tolist(),
        "menu": (2*a+b).tolist(), "br": best.tolist(),
    }
    _exposure(arm, choices, scores, extra)
    means = {k: float(v.mean()) for k, v in scores.items()}
    if not np.all(np.isfinite(list(means.values()))):
        raise ValueError("nonfinite arm outcome")
    pairs = [dict(arm=name, pair=i, **{k: v[i].item() for k, v in scores.items()})
             for i in rows.tolist()]
    return means, pairs, extra


def evaluate(block):
    """Return arm means (A–D), pair rows and lossless outcome codes for one block."""
    arms = block["arms"]
    panel = _integers(arms["H"]["choices"], (N,), M)
    extra = {"panel": panel.tolist(), "arms": {}}
    means, pairs = [], []
    for name in ARMS:
        summary, entries, extra["arms"][name] = _arm(name, arms[name], panel)
        means.append(summary)
        pairs.extend(entries)
    return means, pairs, extra
