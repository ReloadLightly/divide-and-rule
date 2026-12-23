"""Post hoc first-return envelope. No restriction to observed returners."""
import json
from pathlib import Path
from random import Random

import numpy as np

from .archive import config, records, require


def bound(root=Path("results/lab/m4")):
    cfg = config("m4")
    b = cfg["blocks"]
    columns = ["envelope", "in", "out", "all"]
    counts = np.zeros((b, 4), dtype=int)
    emax = .02+.58*(1-1/8000)
    for r in records(cfg, root):
        block = r["block"]
        for i, pair in enumerate(r["data"][:16]):
            k = pair["k"]
            first = cfg["seed"]+8192*block+256*i+4*k
            u, a, v, c = [Random(first+j).random() for j in range(4)]
            possible = int(max(u, v) < emax and min(a, c) >= .5)
            delta = 0
            for name, sign in (("active", 1), ("blind", -1)):
                arm = pair["a"][name]
                if arm["repeated"]:
                    require((arm["path"][0][1] == 0) == possible, "round two recovery")
                delta += sign*(arm["path"][-1][1] == 3)
            counts[block] += [possible, possible*delta, (1-possible)*delta, delta]
    rng = np.random.default_rng(cfg["bootstrap"])
    draw = np.empty((cfg["draws"], 4))
    for i in range(0, len(draw), 100):
        draw[i:i+100] = counts[rng.integers(b, size=(100, b))].mean(axis=1)/16
    lo, hi = np.quantile(draw, [.025, .975], axis=0)
    out = {k: dict(count=int(counts[:, j].sum()), denominator=b*16,
                   lo=lo[j], hi=hi[j]) for j, k in enumerate(columns)}
    (root/"first_return.json").write_text(json.dumps(out, sort_keys=True, indent=2)+"\n")
    return out


if __name__ == "__main__":
    print(bound())
