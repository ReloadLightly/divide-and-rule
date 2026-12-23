"""Audit the planned H3 randomization. Nothing here trains or evaluates a policy."""

import json
import random
from pathlib import Path

H3 = json.loads(Path("configs/h3.json").read_text())


def seeds(block):
    """Common random numbers across arms. Distinct roles and holdout panel."""
    if block not in range(H3["blocks"]):
        raise ValueError("invalid block")
    base = H3["first_seed"] + block * H3["streams_per_block"]
    n = H3["pairs_per_block"]
    return {role: tuple(range(base+i*n, base+(i+1)*n)) for i, role in
            enumerate(("A", "B", "supplier", "holdout_A", "holdout_B", "holdout_supplier"))} | {
                "assignment": base + 6*n}


def rotations(block):
    """Yield one tuple per market round, mapping each pair to its supplier."""
    rng = random.Random(seeds(block)["assignment"])
    n = H3["pairs_per_block"]
    for _ in range(H3["episodes_per_agent"] // n):
        buyers, suppliers, shifts = [rng.sample(range(n), n) for _ in range(3)]
        for shift in shifts:
            yield tuple(suppliers[(position + shift) % n] for position in buyers)
