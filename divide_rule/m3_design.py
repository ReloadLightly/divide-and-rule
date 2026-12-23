"""M3 stream ownership and H3-compatible balanced assignments."""
import hashlib
import json
import random
from pathlib import Path

M3 = json.loads(Path("configs/m3.json").read_text())
N, T = M3["pairs_per_block"], M3["episodes_per_agent"]
ROLES = ("A", "B", "supplier", "replay_A", "replay_B",
         "holdout_A", "holdout_B", "holdout_supplier")


def seeds(block, development=False):
    if block not in range(M3["blocks"]):
        raise ValueError("block outside protocol")
    base = M3["development_base" if development else "first_seed"] + M3["streams_per_block"]*block
    return {role: tuple(range(base+i*N, base+(i+1)*N)) for i, role in enumerate(ROLES)} | {
        "assignment": base + len(ROLES)*N}


def rotations(block, development=False):
    rng = random.Random(seeds(block, development)["assignment"])
    order = []
    for _ in range(T//N):
        positions, labels, shifts = [rng.sample(range(N), N) for _ in range(3)]
        order.extend(tuple(labels[(i+s) % N] for i in positions) for s in shifts)
    return tuple(order)


def digest(streams, rotation):
    data = json.dumps(streams, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data+b"".join(map(bytes, rotation))).hexdigest()


def allocation(block, development=False):
    return digest(seeds(block, development), rotations(block, development))
