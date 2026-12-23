"""H3 training only. The holdout panel never faces treatment pairs here.

All policies have only one reachable pact state. Each control table stores that
state alone, with the same binary and supplier action rules as the foundation.
"""

import hashlib
import json
import random

from . import allocation
from .allocation import H3
from .learning import M, binary, outcomes, supplier, update

N = H3["pairs_per_block"]
T = H3["episodes_per_agent"]
ROLES = ("A", "B", "supplier")
IDENTITY = tuple(range(N))


def allocation_plan(block_id, *, development=False):
    """Return role seeds and one immutable rotation shared by both schedules."""
    streams = allocation.seeds(block_id)
    if development:
        # A separate draw namespace, including the assignment RNG. Do not
        # mutate the global configuration, even temporarily, in worker tests.
        offset = 9_000_000
        streams = {k: v+offset if k == "assignment" else tuple(x+offset for x in v)
                   for k, v in streams.items()}
        rng = random.Random(streams["assignment"])
        rotation = tuple(tuple((i+shift) % N for i in IDENTITY)
                         for _ in range(T//N) for shift in rng.sample(IDENTITY, N))
    else:
        rotation = tuple(allocation.rotations(block_id))
    return streams, rotation


def _digest(streams, rotation):
    digest = hashlib.sha256(json.dumps(streams, sort_keys=True, separators=(",", ":")).encode())
    for row in rotation:
        digest.update(bytes(row))
    return digest.hexdigest()


def allocation_digest(block_id, *, development=False):
    return _digest(*allocation_plan(block_id, development=development))


def check_rotation(rotation):
    """No repeated identity within either a round or a pair's eight-round cycle."""
    if len(rotation) != T:
        raise ValueError("wrong rotation length")
    for t in range(0, T, N):
        cycle = rotation[t:t+N]
        if any(tuple(sorted(row)) != IDENTITY for row in (*cycle, *zip(*cycle))):
            raise ValueError(f"unbalanced rotation at round {t}")


class Agent:
    """An agent's values, RNG stream and exploration clock stay together."""

    __slots__ = ("q", "draw", "steps")

    def __init__(self, seed, size):
        self.q = [0.0] * size
        self.draw = random.Random(seed).random
        self.steps = 0


def population(streams, holdout=False):
    prefix = "holdout_" if holdout else ""
    return tuple([Agent(seed, M if role == "supplier" else 2*M)
                  for seed in streams[prefix+role]] for role in ROLES)


def play(agents, assignment, schedule):
    """Train one arm. Assignment indexes agents but never enters a policy."""
    buyers_a, buyers_b, suppliers = agents
    rounds = len(assignment)
    start, floor = H3["schedules"][schedule]
    eps = [floor + (start-floor)*(1-t/rounds) for t in range(rounds)]
    gain = H3["gain"]
    rewards = outcomes(H3["percent"]/100)[1]
    visits = [[0]*M for _ in IDENTITY]
    recent = [[0]*M for _ in IDENTITY]
    encounters = [[0]*N for _ in IDENTITY]
    curve = [[0, 0, 0, 0] for _ in range(min(20, rounds))]
    for t, pairing in enumerate(assignment):
        bucket = curve[t*len(curve)//rounds]
        for i, j in enumerate(pairing):
            left, right, seller = buyers_a[i], buyers_b[i], suppliers[j]
            k = supplier(seller.q, eps[seller.steps], seller.draw)
            row = 2*k
            a = binary(left.q, row, eps[left.steps], left.draw)
            b = binary(right.q, row, eps[right.steps], right.draw)
            ra, rb, rs = rewards[k][a][b]
            update(left.q, row+a, ra, gain)
            update(right.q, row+b, rb, gain)
            update(seller.q, k, rs, gain)
            left.steps += 1
            right.steps += 1
            seller.steps += 1
            visits[i][k] += 1
            if t >= rounds-800:
                recent[i][k] += 1
            encounters[i][j] += 1
            bucket[0] += a+b == 0
            bucket[1] += rs
            bucket[2] += ra+rb
            bucket[3] += 1

    decisions = [[agent.steps for agent in group] for group in agents]
    if decisions != [[rounds]*N for _ in ROLES]:
        raise ValueError("an agent missed a decision or played twice")
    # Resolve ties once, using each agent's own continuing stream. The on-state
    # supplier action and buyers' menu-order actions are the only reachable rows.
    def freeze_buyers(group):
        return [[binary(agent.q, 2*k, 0, agent.draw) for k in range(M)] for agent in group]

    return dict(choices=[supplier(s.q, 0, s.draw) for s in suppliers],
                a=freeze_buyers(buyers_a), b=freeze_buyers(buyers_b),
                last=list(assignment[-1]), visits=visits, recent=recent,
                encounters=encounters, decisions=decisions,
                curve=[[rr/n, p/n, buyers/n] for rr, p, buyers, n in curve])


def train_block(block_id, *, development=False):
    """Five fresh populations. No evaluation, treatment comparisons or selection."""
    streams, rotation = allocation_plan(block_id, development=development)
    check_rotation(rotation)
    fixed = (IDENTITY,) * T
    arms = {}
    for label, assignments, schedule in (
        ("A", fixed, "standard"), ("B", rotation, "standard"),
        ("C", fixed, "high"), ("D", rotation, "high"), ("H", fixed, "standard"),
    ):
        arms[label] = play(population(streams, holdout=label == "H"), assignments, schedule)
    return {"block": block_id, "arms": arms, "allocation_sha256": _digest(streams, rotation)}
