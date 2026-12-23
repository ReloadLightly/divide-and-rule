"""M3 training. Live markets generate the sole input to the replay buyers."""

from hashlib import sha256

from .h3_train import Agent, check_rotation
from .learning import M, binary, outcomes, supplier, update
from .m3_design import M3, N, T, digest, rotations, seeds

FIXED = (tuple(range(N)),) * T


def population(streams, label):
    """Allocate fresh tables and independent persistent RNGs for one arm."""
    prefix = {"A": "", "B": "", "C": "replay_", "D": "replay_", "H": "holdout_"}[label]
    roles = ("A", "B") if label in ("C", "D") else ("A", "B", "supplier")
    return tuple([Agent(seed, M if role == "supplier" else 2*M)
                  for seed in streams[prefix+role]] for role in roles)


def play(agents, assignment, *, replay=None, trace=None):
    """Run one population, returning frozen policies and round-major offer bytes.

    Live runs take a schedule. Replays take only immutable offer bytes, with
    assignment=None. An optional read-only observer receives, after each update,
    (round, pair, supplier_id, offer, a, b, ra, rb, rs, qa, qb, qs).
    Q tables are borrowed references. Copy entries before storing them.
    In a replay supplier_id and qs are None and rs is the implied profit.
    """
    live = replay is None
    if live:
        if assignment is None or len(assignment) != T:
            raise ValueError("missing or incomplete live assignment")
        lefts, rights, sellers = agents
    else:
        if assignment is not None or not isinstance(replay, bytes):
            raise ValueError("replay requires only immutable offer bytes")
        if len(replay) != T*N or max(replay) >= M:
            raise ValueError("invalid replay history")
        lefts, rights = agents
    if any(len(group) != N or any(x.steps for x in group) for group in agents):
        raise ValueError("expected a full population at decision zero")

    start, floor, gain = M3["start"], M3["floor"], M3["gain"]
    eps = [floor + (start-floor)*(1-t/T) for t in range(T)]
    rewards = outcomes(M3["sharing"])[1]
    history = bytearray(N*T)
    visits = [[0]*M for _ in range(N)]
    curve = [[0, 0, 0, 0] for _ in range(20)]

    for t in range(T):
        bucket = curve[t*len(curve)//T]
        for i in range(N):
            left, right = lefts[i], rights[i]
            index = t*N+i
            if live:
                j = assignment[t][i]
                seller = sellers[j]
                k = supplier(seller.q, eps[seller.steps], seller.draw)
            else:
                k = replay[index]
            # Neither decision can observe the other action or its update.
            row = 2*k
            a = binary(left.q, row, eps[left.steps], left.draw)
            b = binary(right.q, row, eps[right.steps], right.draw)
            ra, rb, rs = rewards[k][a][b]
            update(left.q, row+a, ra, gain)
            update(right.q, row+b, rb, gain)
            left.steps += 1
            right.steps += 1
            if live:
                update(seller.q, k, rs, gain)
                seller.steps += 1

            history[index] = k
            visits[i][k] += 1
            bucket[0] += a+b == 0
            bucket[1] += rs
            bucket[2] += ra+rb
            bucket[3] += 1
            if trace is not None:
                trace(t, i, j if live else None, k, a, b, ra, rb, rs,
                      left.q, right.q, seller.q if live else None)

    decisions = [[agent.steps for agent in group] for group in agents]
    if decisions != [[T]*N for _ in agents]:
        raise ValueError("decision budget mismatch")

    def freeze_buyers(group):
        return [[binary(x.q, 2*k, 0, x.draw) for k in range(M)] for x in group]

    frozen = {}
    if live:
        frozen.update(choices=[supplier(x.q, 0, x.draw) for x in sellers],
                      qs=[x.q for x in sellers])
    frozen.update(a=freeze_buyers(lefts), b=freeze_buyers(rights),
                  qa=[x.q for x in lefts], qb=[x.q for x in rights],
                  decisions=decisions, visits=visits,
                  curve=[[rr/n, p/n, buyers/n] for rr, p, buyers, n in curve],
                  history_sha256=sha256(history).hexdigest())
    return frozen, bytes(history)


def train_block(b, development=False):
    """Keep the synchronized donors, recipient pairs and separate panel together."""
    streams = seeds(b, development=development)
    rotation = rotations(b, development=development)
    check_rotation(rotation)
    arms, histories = {}, []
    for label, schedule in (("A", FIXED), ("B", rotation)):
        arms[label], history = play(population(streams, label), schedule)
        histories.append(history)
    for label, history in zip("CD", histories, strict=True):
        arms[label], received = play(population(streams, label), None, replay=history)
        if received != history:
            raise ValueError(f"incorrect replay in arm {label}")
    arms["H"], _ = play(population(streams, "H"), FIXED)
    del arms["H"]["history_sha256"]
    record = {"block": b, "allocation_sha256": digest(streams, rotation), "arms": arms}
    return record, b"".join(histories)
