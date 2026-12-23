"""M3 frozen evaluations and additive, within-block offer decompositions.

Columns in the test panel are supplier identities. Repeated choices retain their
multiplicity. All scores use the same deterministic 8 by 15 outcome table.
"""

import hashlib

import numpy as np

from .evaluate import FIELDS, SPLITS, outcomes
from .game import OFFERS
from .m3_design import N, T

ARMS = "ABCD"
M = len(OFFERS)
# Counts and sums, before any normalization. Axes in each arm are offers, fields.
TOTALS = ("presentations", "heldout_rr", "heldout_single", "heldout_both", "heldout_profit",
          "menu_rr", "menu_single", "menu_both", "menu_profit", "qsum_A", "qsum_B")


def check_histories(arms, histories):
    """The common offer tape in A/C and B/D must match each learner's record."""
    if len(histories) != 2*N*T:
        raise ValueError("incomplete tapes")
    for start, names in ((0, "AC"), (N*T, "BD")):
        tape = histories[start:start+N*T]
        digest = hashlib.sha256(tape).hexdigest()
        x = np.frombuffer(tape, dtype=np.uint8).reshape(T, N)
        if x.max() >= M:
            raise ValueError("unknown offer")
        counts = np.stack([np.bincount(row, minlength=M) for row in x.T])
        for name in names:
            arm = arms[name]
            if digest != arm["history_sha256"] or not np.array_equal(counts, arm["visits"]):
                raise ValueError(f"recorded history mismatch in {name}")


def _indices(raw, shape, limit):
    x = np.asarray(raw)
    if x.shape != shape or x.dtype.kind not in "iu" or x.min() < 0 or x.max() >= limit:
        raise ValueError("invalid frozen action")
    return x.astype(np.int64, copy=False)


def _buyer(arm, role):
    actions = _indices(arm[role], (N, M), 2)
    q = np.asarray(arm["q"+role], dtype=float)
    if q.shape != (N, 2*M) or not np.isfinite(q).all():
        raise ValueError("invalid buyer table")
    gap = q[:, 1::2] - q[:, ::2]
    # At ties the already-frozen decision is authoritative.
    if np.any((2*actions-1)*gap < 0):
        raise ValueError("policy disagrees with a strict value preference")
    return actions, gap


def _arm(name, arm, panel):
    a, gap_a = _buyer(arm, "a")
    b, gap_b = _buyer(arm, "b")
    table = outcomes([dict(a=x, b=y, on=1) for x, y in zip(a, b)], 50)
    heldout = table[:, panel]
    rr = heldout[:, :, 0]
    refuse = (a == 0) & (b == 0)
    multiplicity = np.bincount(panel, minlength=M)
    # Enumeration and the empirical offer distribution must agree, even for
    # a panel in which all eight suppliers choose a single offer.
    weighted = refuse @ (multiplicity / N)
    if not np.array_equal(rr.mean(1), weighted):
        raise ArithmeticError("panel scoring mismatch")

    best = table[:, :, -1].argmax(1)
    panels = dict(heldout=heldout.mean(1), uniform=table.mean(1),
                  br=table[np.arange(N), best], targeted=table[:, SPLITS].mean(1))
    scores = {label+suffix: row[:, i] for label, row in panels.items()
              for i, suffix in enumerate(FIELDS)}
    # At equal sharing every joint acceptance is Pareto-inferior for the two
    # buyers. Only a unilateral signature violates pure subgame equilibrium.
    scores.update(robust=refuse.all(1).astype(int), split_both=refuse[:, SPLITS].all(1).astype(int),
                  holes=(~refuse).sum(1), min_buyers=table[:, :, -2].min(1),
                  non_ne=(a != b).mean(1), inferior=((a == 1) & (b == 1)).mean(1),
                  qdiff_A=gap_a.mean(1), qdiff_B=gap_b.mean(1))
    if not np.array_equal(scores["robust"], scores["br"]):
        raise ArithmeticError("menu resistance differs from exact best-response resistance")
    # Every per-offer outcome count and profit sum is an integer here. Check
    # that offer decomposition agrees exactly with the explicit tournaments.
    menu = table[:, :, [0, 1, 2, -1]].sum(0)
    test = menu * multiplicity[:, None]
    if not np.array_equal(test.sum(0), heldout[:, :, [0, 1, 2, -1]].sum((0, 1))):
        raise ArithmeticError("held-out contributions do not add up")
    totals = np.column_stack((N*multiplicity, test, menu, gap_a.sum(0), gap_b.sum(0)))
    extra = dict(heldout=rr.astype(int).tolist(), heldout_dot=float(weighted.mean()),
                 menu=(2*a+b).tolist(), br=best.tolist())
    summary = {metric: float(x.mean()) for metric, x in scores.items()}
    rows = [dict(arm=name, pair=i, **{k: v[i].item() for k, v in scores.items()})
            for i in range(N)]
    return summary, rows, totals, extra


def evaluate(record, histories):
    """Return block means, pair rows, offer totals and tournament results."""
    arms = record["arms"]
    check_histories(arms, histories)
    panel = _indices(arms["H"]["choices"], (N,), M)
    means, pairs, totals = {}, [], {}
    detail = dict(block=record["block"], panel=panel.tolist(), arms={})
    for label in ARMS:
        means[label], rows, totals[label], detail["arms"][label] = _arm(label, arms[label], panel)
        pairs.extend(rows)
    return means, pairs, totals, detail
