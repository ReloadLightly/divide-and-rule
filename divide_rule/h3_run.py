"""Train and seal H3 without evaluating any held-out match."""

import argparse
import gzip
import hashlib
import json
import math
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import monotonic

from .allocation import H3
from .h3_train import train_block

ROOT = Path("results/h3")
WORK = Path(".h3-work")
LOCK = Path("configs/h3-lock.json")
FILES = ("configs/h3.json", "docs/h3.md", "docs/h3_protocol.md", "requirements.txt",
         "configs/h3-allocations.csv", "divide_rule/allocation.py", "divide_rule/game.py",
         "divide_rule/learning.py", "divide_rule/evaluate.py", "divide_rule/h3_train.py", "divide_rule/h3_eval.py",
         "divide_rule/h3_run.py", "divide_rule/h3_analysis.py")
ROUNDS = H3["episodes_per_agent"]
N = H3["pairs_per_block"]
BLOCKS = H3["blocks"]
MARKETS = N * ROUNDS * 5


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def source_hashes():
    return {f: sha(Path(f).read_bytes()) for f in FILES}


def check_source():
    if json.loads(LOCK.read_text()) != source_hashes():
        raise ValueError("H3 source/configuration differs from the prospective lock")
    return sha(LOCK.read_bytes())


def check_arm(arm, rotating):
    n = N
    if arm["decisions"] != [[ROUNDS]*n for _ in range(3)]:
        raise ValueError("decision clock mismatch")
    if len(arm["curve"]) != 20 or any(len(row) != 3 or not all(map(math.isfinite, row))
                                     for row in arm["curve"]):
        raise ValueError("invalid learning curve")
    if sorted(arm["last"]) != list(range(n)) or (not rotating and arm["last"] != list(range(n))):
        raise ValueError("invalid final assignment")
    if len(arm["choices"]) != n or any(k not in range(15) for k in arm["choices"]):
        raise ValueError("invalid supplier policy")
    for field in ("a", "b", "visits", "recent", "encounters"):
        if len(arm[field]) != n:
            raise ValueError("missing pair")
    for i in range(n):
        expected = [ROUNDS//n]*n if rotating else [ROUNDS*int(i == j) for j in range(n)]
        if arm["encounters"][i] != expected:
            raise ValueError("unbalanced encounters")
        for role in ("a", "b"):
            actions = arm[role][i]
            if len(actions) != 15 or not set(actions) <= {0, 1}:
                raise ValueError("invalid buyer policy")
        visits, recent = arm["visits"][i], arm["recent"][i]
        if (len(visits) != 15 or len(recent) != 15 or sum(visits) != ROUNDS or
                sum(recent) != 800 or any(not 0 <= x <= y for x, y in zip(recent, visits))):
            raise ValueError("incomplete visits")


def validate(data, block, source, allocation):
    if data["block"] != block or data["source"] != source or set(data["arms"]) != set("ABCDH"):
        raise ValueError(f"incompatible checkpoint for block {block}")
    if data["allocation_sha256"] != allocation:
        raise ValueError(f"assignment hash mismatch in block {block}")
    for key, arm in data["arms"].items():
        check_arm(arm, key in "BD")
    if data["arms"]["B"]["last"] != data["arms"]["D"]["last"]:
        raise ValueError("rotation schedules differ")


def publish(path, payload):
    """Flush a private temporary file, then atomically install it without replacing anything."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError(f"refusing to replace {path}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp, path)
    finally:
        tmp.unlink()


def path_for(work, block):
    return work / f"{block:04d}.json.gz"


def checkpoint(job):
    work, block, source, allocation, development = job
    result = train_block(block, development=development)
    result["source"] = source
    validate(result, block, source, allocation)
    publish(path_for(work, block), gzip.compress(canonical(result), compresslevel=6, mtime=0))
    return block


def rss():
    """Approximate current aggregate Linux RSS, including shared pages in each process."""
    try:
        pids = [str(os.getpid())] + Path(f"/proc/self/task/{os.getpid()}/children").read_text().split()
        kb = sum(int(line.split()[1]) for pid in pids for line in
                 Path(f"/proc/{pid}/status").read_text().splitlines() if line.startswith("VmRSS:"))
        return f"{kb/1024:.0f} MiB"
    except OSError:
        return "unavailable"


def run_jobs(work, source, allocations, workers, *, development=False):
    start = monotonic()
    jobs = []
    for b, digest in enumerate(allocations):
        path = path_for(work, b)
        if path.exists():
            validate(json.loads(gzip.decompress(path.read_bytes())), b, source, digest)
        else:
            jobs.append((work, b, source, digest, development))
    total = len(allocations)
    prior = total-len(jobs)
    print(f"Validated {prior}/{total} checkpoints | {workers} workers | {len(jobs)*MARKETS:,} markets pending",
          flush=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        tasks = [pool.submit(checkpoint, j) for j in jobs]
        for count, task in enumerate(as_completed(tasks), 1):
            completed = task.result()
            done = prior+count
            elapsed = monotonic()-start
            speed = count*MARKETS/elapsed
            if count == 1 or done % 5 == 0 or done == total:
                print(f"saved {completed:04} | {done}/{total} blocks ({done/total:.2%}) | "
                      f"{done*MARKETS:,} markets | {speed:,.0f}/s | {elapsed:.1f}s elapsed | "
                      f"ETA {(total-done)*MARKETS/speed:.0f}s | RSS {rss()}", flush=True)


def seal(work, root, source, allocations):
    """Commit the exact ordered set of checkpoints before an evaluator can read them."""
    entries, chunks = [], []
    for b, digest in enumerate(allocations):
        payload = gzip.decompress(path_for(work, b).read_bytes())
        validate(json.loads(payload), b, source, digest)
        entries.append(sha(payload))
        chunks.append(payload)
    archive = gzip.compress(b"".join(chunks), compresslevel=6, mtime=0)
    record = dict(source=source, blocks=len(entries), markets=len(entries)*MARKETS,
                  checkpoint_sha256=entries, archive_sha256=sha(archive))
    publish(root/"policies.jsonl.gz", archive)
    publish(root/"training-lock.json", canonical(record))
    print(f"Sealed {len(entries)} blocks, {record['markets']:,} training markets | {sha(archive)}", flush=True)


def allocation_hashes():
    rows = Path("configs/h3-allocations.csv").read_text().splitlines()[1:]
    if len(rows) != BLOCKS or [int(s.split(",")[0]) for s in rows] != list(range(BLOCKS)):
        raise ValueError("incomplete allocations")
    return [row.split(",")[1] for row in rows]


def iter_blocks(root=ROOT):
    source = check_source()
    record = json.loads((root/"training-lock.json").read_text())
    path = root/"policies.jsonl.gz"
    if (record["source"] != source or record["blocks"] != BLOCKS or
            record["markets"] != BLOCKS*MARKETS or sha(path.read_bytes()) != record["archive_sha256"]):
        raise ValueError("missing or mismatched training lock")
    with gzip.open(path, "rb") as f:
        for b, (line, digest, allocation) in enumerate(zip(
                f, record["checkpoint_sha256"], allocation_hashes(), strict=True)):
            if sha(line) != digest:
                raise ValueError(f"broken block seal {b}")
            data = json.loads(line)
            validate(data, b, source, allocation)
            yield data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 10):
        parser.error("use the protocol's Python 3.10 for assignment and agent streams")
    if (args.root/"training-lock.json").exists():
        print(f"Verified {sum(1 for _ in iter_blocks(args.root))} sealed blocks. No retraining.")
        return
    source = check_source()
    allocations = allocation_hashes()
    run_jobs(args.work, source, allocations, args.workers)
    seal(args.work, args.root, source, allocations)


if __name__ == "__main__":
    main()
