"""Exact within-market analysis. Run as a module to regenerate the CSV."""

import csv
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from .game import BUDGET, OFFERS, payoffs

ACTIONS = tuple(product((0, 1), repeat=2))
RATES = tuple(F(i, 20) for i in range(11))


def matrix(offer, share):
    """Map joint choices to exact (A, B, S) payoffs."""
    rate = F(str(share))
    return {ab: payoffs(offer, *ab, rate) for ab in ACTIONS}


def gains(table, player):
    """Gain from action 1 over 0 against each pure action of the other."""
    return tuple(
        table[(1, j) if player == 0 else (j, 1)][player]
        - table[(0, j) if player == 0 else (j, 0)][player]
        for j in (0, 1)
    )


def is_equilibrium(table, probabilities):
    """Each action played with positive probability must be a best response."""
    if any(not 0 <= p <= 1 for p in probabilities):
        raise ValueError("invalid probability")
    for i, p in enumerate(probabilities):
        q = probabilities[1 - i]
        d0, d1 = gains(table, i)
        gain = (1 - q) * d0 + q * d1
        if (p > 0 and gain < 0) or (p < 1 and gain > 0):
            return False
    return True


def agreement_matrix(off, on):
    """Continuation values, conditional on the public agreement flag."""
    return {ab: on if ab == (1, 1) else off for ab in ACTIONS}


def supplier_profit(offer, probabilities):
    """Expected profit under conditionally independent decisions, including pure ones."""
    x, y = offer
    p, q = probabilities
    return BUDGET * (p + q - p * q) - x * p - y * q


def supplier_br(responses):
    """All maximizing offer indices against one response profile per offer."""
    profits = [supplier_profit(k, pq) for k, pq in zip(OFFERS, responses, strict=True)]
    best = max(profits)
    return tuple(i for i, v in enumerate(profits) if v == best)


def name(ab):
    return "".join("RA"[i] for i in ab)


def analyze(offer, share):
    """Solve a menu acceptance subgame via deviation payoffs and indifference."""
    table = matrix(offer, share)
    row = {"share": share, "x": offer[0], "y": offer[1]}
    for ab, values in table.items():
        for role, value in zip("ABS", values):
            row[f"{name(ab)}_{role}"] = value

    best = max(map(sum, table.values()))
    row["social_optimum"] = "|".join(name(ab) for ab, v in table.items() if sum(v) == best)
    row["pure_NE"] = "|".join(name(ab) for ab in ACTIONS if is_equilibrium(table, ab))
    cutoffs = []
    losses = []
    for i, role in enumerate("AB"):
        dr, da = gains(table, i)
        row[f"{role}_gain_vs_R"] = dr
        row[f"{role}_gain_vs_A"] = da
        row[f"{role}_accept_dominance"] = (
            "strict" if dr > 0 else "weak" if dr == 0 else "none"
        )
        cutoffs.append(F(-dr, da - dr))
        losses.append((-dr, da))
    # Each player's indifference equation solves for the OTHER player's mixing.
    p, q = reversed(cutoffs)
    if min(p, q) < 0:
        row.update(mixing="none", p_A="", p_B="", risk="undefined")
    elif min(p, q) == 0:
        # One is indifferent against certain rejection. Include the RR endpoint.
        row.update(mixing="segment_from_RR", p_A=p, p_B=q, risk="undefined")
    else:
        rr, aa = (a * b for a, b in zip(*losses))
        row.update(mixing="interior", p_A=p, p_B=q,
                   risk="RR" if rr > aa else "AA" if rr < aa else "tie")
    return row


def study():
    """Include both exact cut points as supplemental, untrained rows."""
    for s in sorted(set(RATES) | {F(1, 11), F(1, 6)}):
        rows = [analyze(k, s) for k in OFFERS]
        # Two illustrative selections. Reject where possible minimizes the
        # supplier's profit pointwise over pure acceptance equilibria.
        refuse = [(0, 0) if "RR" in r["pure_NE"] else (1, 1) for r in rows]
        br_refuse = supplier_br(refuse)
        br_sign = supplier_br([(1, 1)] * len(rows))
        floor = supplier_profit(OFFERS[br_refuse[0]], refuse[br_refuse[0]])
        for i, row in enumerate(rows):
            row["BR_RR_when_possible"] = int(i in br_refuse)
            row["BR_all_AA"] = int(i in br_sign)
            row["supportable_AA"] = int(row["AA_S"] >= floor)
            row["supportable_RR"] = int(floor == 0)
            yield row


def export(path):
    rows = list(study())
    with Path(path).open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    export("results/game_theory.csv")
