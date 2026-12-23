"""Run a study or resume at a completed batch boundary."""

import argparse
import gzip
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic

from .learning import train

CONFIG = Path("configs/study.json")
ROOT = Path("results/study")


def design():
    spec = json.loads(CONFIG.read_text())
    for study, overrides in spec["studies"].items():
        params = spec["defaults"] | overrides
        regimes, rates = params.pop("regimes"), params.pop("percent")
        for regime in regimes:
            for percent in rates:
                yield study, regime, percent, params


def archive(study, regime, percent, root=ROOT):
    return root / study / f"{regime}-{percent:02}.json.gz"


def read(path):
    with gzip.open(path, "rt") as stream:
        return json.load(stream)


def load_runs(study, regime, percent, root=ROOT):
    key = study, regime, percent
    params = next(p for s, r, t, p in design() if (s, r, t) == key)
    meta, seeds = specification(*key, params)
    return checked(archive(*key, root), meta, seeds)


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as stream, gzip.GzipFile(
            filename="", mode="wb", fileobj=stream, mtime=0) as zipped:
        zipped.write(json.dumps(data, separators=(",", ":"), allow_nan=False).encode())
    os.replace(tmp, path)


def batch(job):
    path, meta, seeds = job
    params = meta["params"].copy()
    params.pop("groups")
    params.pop("first_seed")
    runs = [train(i, meta["regime"], meta["percent"], **params) for i in seeds]
    save(path, dict(meta=meta, runs=runs))
    return len(seeds) * params["rounds"]


def checked(path, meta, seeds):
    doc = read(path)
    if doc["meta"] != meta or [r["seed"] for r in doc["runs"]] != list(seeds):
        raise ValueError(f"incompatible checkpoint {path}, choose a clean output root")
    return doc["runs"]


def specification(study, regime, percent, params):
    # Refuse stale checkpoints after changing the training or payoff implementation.
    digest = hashlib.sha256()
    for module in ("learning.py", "game.py"):
        digest.update(Path(__file__).with_name(module).read_bytes())
    meta = dict(study=study, regime=regime, percent=percent,
                params=params, source=digest.hexdigest())
    first = params["first_seed"]
    return meta, range(first, first + params["groups"])


def execute(cells, root=ROOT, workers=3, size=15):
    todo, total = [], 0
    for study, regime, percent, params in cells:
        dest = archive(study, regime, percent, root)
        meta, seeds = specification(study, regime, percent, params)
        if dest.exists():
            checked(dest, meta, seeds)
            print(f"verified {dest}", flush=True)
            continue
        jobs, parts = [], []
        for start in range(0, len(seeds), size):
            part = dest.parent / ".batches" / f"{dest.stem}-{start}.gz"
            subset = seeds[start:start+size]
            parts.append((part, subset))
            if part.exists():
                checked(part, meta, subset)
            else:
                jobs.append((part, meta, subset))
                total += len(subset) * params["rounds"]
        todo.append((dest, meta, jobs, parts))
    start = monotonic()
    done = 0
    print(f"{total:,} episodes pending | {workers} workers", flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for dest, meta, jobs, parts in todo:
            for j, episodes in enumerate(pool.map(batch, jobs), 1):
                done += episodes
                elapsed = monotonic()-start
                speed = done/elapsed
                if j % 5 == 0 or j == len(jobs):
                    print(f"{dest} {j}/{len(jobs)} batches | {done:,}/{total:,} | "
                          f"{elapsed:.1f}s | {speed:,.0f} ep/s | "
                          f"ETA {(total-done)/speed:.0f}s", flush=True)
            runs = [r for part, seeds in parts for r in checked(part, meta, seeds)]
            save(dest, dict(meta=meta, runs=runs))
            for part, _ in parts:
                part.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", action="append", help="repeat to select several studies")
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    cells = list(design())
    if args.study:
        unknown = set(args.study) - {cell[0] for cell in cells}
        if unknown:
            parser.error(f"unknown studies {unknown}")
        cells = [c for c in cells if c[0] in args.study]
    execute(cells, args.root, args.workers)


if __name__ == "__main__":
    main()
