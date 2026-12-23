"""Independent tabular control. Keep RNG calls in reference order, even at ε=0."""

import random
from functools import lru_cache

from .game import OFFERS, payoffs

M = len(OFFERS)
MASK = 0xffffffff


def mulberry32(seed):
    state = (seed + 3102797) & MASK

    def draw():
        nonlocal state
        state = (state + 0x6d2b79f5) & MASK
        z = ((state ^ (state >> 15)) * (state | 1)) & MASK
        z ^= (z + (z ^ (z >> 7)) * (z | 61)) & MASK
        return (z ^ (z >> 14)) / 4294967296

    return draw


def binary(q, i, eps, draw):
    if draw() < eps or q[i] == q[i+1]:
        return int(draw() < .5)
    return int(q[i+1] > q[i])


def supplier(q, eps, draw):
    if draw() < eps:
        return int(draw() * M)
    best, ties = 0, 1
    for k in range(1, M):
        if q[k] > q[best]:
            best, ties = k, 1
        elif q[k] == q[best]:
            ties += 1
            if draw() < 1 / ties:
                best = k
    return best


def update(q, action, target, gain):
    q[action] += gain * (target - q[action])


@lru_cache(maxsize=32)
def outcomes(share):
    # Lookup of terminal rewards only. Learners never consult counterfactuals.
    return [[[[payoffs(offer, a, b, rate) for b in range(2)] for a in range(2)]
             for offer in OFFERS] for rate in (0., share)]


def freeze(A, B, S, regime, draw):
    joins = ([binary(q, 0, 0, draw) for q in (A, B)]
             if regime == "optional" else [int(regime == "required")] * 2)
    on = joins[0] * joins[1]
    choice = [None, None]
    for state in (on, 1-on):
        choice[state] = supplier(S[state], 0, draw)
    actions = []
    # Complete the off-path buyer policy only AFTER all historical draws.
    for state in (on, 1-on):
        a, b = [], []
        for k in range(M):
            i = 2 + 2 * (state*M + k)
            a.append(binary(A, i, 0, draw))
            b.append(binary(B, i, 0, draw))
        actions.extend([a, b])
    return dict(joins=joins, on=on, choice=choice, a=actions[0], b=actions[1],
                other_a=actions[2], other_b=actions[3])


def train(seed, regime, percent, *, rounds=8000, gain=.08, rng="mulberry",
          start=.6, floor=.02, method="mc", return_values=False):
    """Train one trio. Each buyer has two opt-in values and 2 × M binary rows."""
    if regime not in ("required", "optional", "none") or (regime == "none" and percent):
        raise ValueError("invalid institution")
    if rng not in ("mulberry", "python") or method not in ("mc", "q"):
        raise ValueError("unknown RNG or algorithm")
    if not (0 < gain <= 1 and 0 <= floor <= start <= 1 and rounds > 0):
        raise ValueError("invalid hyperparameters")
    draw = mulberry32(seed) if rng == "mulberry" else random.Random(seed).random
    A, B = [0.] * (2+4*M), [0.] * (2+4*M)
    S = [[0.] * M for _ in range(2)]
    optional = regime == "optional"
    on = int(regime == "required")
    rewards = outcomes(percent/100)
    visits = [[0] * M for _ in range(2)]
    curve = [[0, 0, 0, 0] for _ in range(min(rounds, 20))]
    span = start - floor
    for t in range(rounds):
        eps = floor + span * (1-t/rounds)
        if optional:
            ja = binary(A, 0, eps, draw)
            jb = binary(B, 0, eps, draw)
            on = ja * jb
        k = supplier(S[on], eps, draw)
        i = 2 + 2 * (on*M + k)
        a, b = binary(A, i, eps, draw), binary(B, i, eps, draw)
        ra, rb, rs = rewards[on][k][a][b]
        if optional:
            ta, tb = ((ra, rb) if method == "mc" else
                      (max(A[i], A[i+1]), max(B[i], B[i+1])))
        update(A, i+a, ra, gain)
        update(B, i+b, rb, gain)
        update(S[on], k, rs, gain)
        if optional:
            update(A, ja, ta, gain)
            update(B, jb, tb, gain)
        visits[on][k] += 1
        bucket = curve[t * len(curve) // rounds]
        bucket[0] += a+b == 0
        bucket[1] += rs
        bucket[2] += on
        bucket[3] += 1
    run = freeze(A, B, S, regime, draw)
    run.update(seed=seed, visits=[x+y for x, y in zip(*visits)], visits_on=visits[1],
               curve=[[r/n, p/n, s/n] for r, p, s, n in curve])
    if return_values:
        run["values"] = A, B, S
    return run


def probe(run, seed, rounds=8000):
    """A new supplier learns by interaction with one frozen mandatory-50 pair."""
    draw = random.Random(seed).random
    q = [0.] * M
    for t in range(rounds):
        k = supplier(q, .02 + .58 * (1-t/rounds), draw)
        profit = payoffs(OFFERS[k], run["a"][k], run["b"][k], .5)[2]
        update(q, k, profit, .08)
    return supplier(q, 0, draw)
