"""Block checkpoints and chronological archives for the live/replay experiment.

The training command has no evaluation step. The last published file is the seal.
"""
import argparse
import gzip
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import monotonic

from .h3_run import canonical, publish, rss, sha
from .m3_design import M3, N, T
from .m3_train import train_block

ROOT = Path("results/m3")
WORK = Path(".m3-work")
LOCK = Path("configs/m3-lock.json")
ALLOC = Path("configs/m3-allocations.csv")
BLOCKS, SHARD = M3["blocks"], M3["history_shard_blocks"]
MARKETS = 5*N*T
WIDTH = 2*N*T
FILES = ["configs/m3.json", str(ALLOC), "docs/m3_protocol.md", "docs/m3_statistics.md",
         "configs/h3.json", "requirements.txt", "scripts/check_m3.py",
         "docs/m3_literature.md", "docs/h3_retrospective.md",
         "results/h3-retrospective/offers.csv"] + [
    f"divide_rule/{module}.py" for module in (
        "__init__", "game", "learning", "evaluate", "allocation", "h3_train",
        "h3_run", "h3_eval", "h3_analysis", "m3_design", "m3_train", "m3_run",
        "m3_register", "m3_eval", "m3_analysis", "m3_dynamics")]


def source_hashes():
    return {f: sha(Path(f).read_bytes()) for f in FILES}


def check_source():
    if json.loads(LOCK.read_bytes()) != source_hashes():
        raise ValueError("M3 numerical source differs from prospective lock")
    return sha(LOCK.read_bytes())


def allocation_hashes():
    rows = ALLOC.read_text().splitlines()[1:]
    if len(rows) != BLOCKS or any(not s.startswith(f"{i},") for i, s in enumerate(rows)):
        raise ValueError("missing M3 allocation")
    return [s.split(",")[1] for s in rows]


def validate(data, history, b, source, expected):
    if (data["block"] != b or data["source"] != source or data["allocation_sha256"] != expected
            or set(data["arms"]) != set("ABCDH") or len(history) != WIDTH or max(history) >= 15):
        raise ValueError(f"invalid block {b}")
    for label, arm in data["arms"].items():
        live = label in "ABH"
        if arm["decisions"] != [[T]*N]*(3 if live else 2):
            raise ValueError("decision budget mismatch")
        if len(arm["curve"]) != 20 or any(len(r) != 3 or not all(map(math.isfinite, r))
                                         for r in arm["curve"]):
            raise ValueError("invalid curve")
        if any(len(arm[name]) != N for name in ("a","b","qa","qb","visits")):
            raise ValueError("incomplete population")
        for role in ("a", "b"):
            for actions, values in zip(arm[role], arm["q"+role], strict=True):
                if (len(actions) != 15 or len(values) != 30 or not all(map(math.isfinite, values))
                        or any(a not in (0,1) or values[2*k+a] < values[2*k+1-a]
                               for k,a in enumerate(actions))):
                    raise ValueError("invalid greedy buyer policy")
        if live:
            if len(arm["choices"]) != N or any(
                    len(q) != 15 or not all(map(math.isfinite, q)) or k not in range(15)
                    or q[k] != max(q) for k, q in zip(arm["choices"], arm["qs"], strict=True)):
                raise ValueError("invalid supplier")
        elif "choices" in arm or "qs" in arm:
            raise ValueError("replay with supplier policy")
        if any(len(v) != 15 or min(v) < 0 or sum(v) != T for v in arm["visits"]):
            raise ValueError("invalid offer counts")

    for offset, labels in enumerate(("AC","BD")):
        tape = history[offset*N*T:(offset+1)*N*T]
        digest = sha(tape)
        counts = [[row.count(k) for k in range(15)] for row in (tape[i::N] for i in range(N))]
        for label in labels:
            arm = data["arms"][label]
            if arm["history_sha256"] != digest or arm["visits"] != counts:
                raise ValueError("history and replay disagree")


def path_for(work, b):
    return work / f"{b:04d}.gz"


def checkpoint(job):
    work, b, source, expected, development = job
    data, history = train_block(b, development=development)
    data["source"] = source
    validate(data, history, b, source, expected)
    payload = canonical(data)+history
    path = path_for(work, b)
    publish(path, gzip.compress(payload, compresslevel=4, mtime=0))
    return b, path.stat().st_size


def load_checkpoint(work, b, source, expected):
    payload = gzip.decompress(path_for(work, b).read_bytes())
    line, history = payload[:-WIDTH], payload[-WIDTH:]
    data = json.loads(line)
    if line != canonical(data):
        raise ValueError("noncanonical policy record")
    validate(data, history, b, source, expected)
    return line, history


def run_jobs(work, source, allocations, workers, *, development=False):
    jobs, storage = [], 0
    for b, expected in enumerate(allocations):
        path = path_for(work, b)
        if path.exists():
            load_checkpoint(work, b, source, expected)
            storage += path.stat().st_size
        else:
            jobs.append((work, b, source, expected, development))
    total = len(allocations)
    prior = total - len(jobs)
    print(f"Validated {prior}/{total} checkpoints | {workers} workers | "
          f"{len(jobs)*MARKETS:,} markets pending", flush=True)
    start = monotonic()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        tasks = [pool.submit(checkpoint, job) for job in jobs]
        for count, task in enumerate(as_completed(tasks), 1):
            b, size = task.result()
            storage += size
            done = prior + count
            if count == 1 or done % 5 == 0 or done == total:
                elapsed = monotonic()-start
                rate = MARKETS*count/elapsed
                print(f"saved {b:04} | {done}/{total} blocks ({done/total:.2%}) | "
                      f"{MARKETS*done:,} markets | {rate:,.0f}/s "
                      f"(live {rate*.4:,.0f}, replay {rate*.4:,.0f}, H {rate*.2:,.0f}) | "
                      f"{elapsed:.1f}s elapsed | ETA {(total-done)*MARKETS/rate:.0f}s | "
                      f"RSS {rss()} | checkpoints {storage/2**20:.1f} MiB", flush=True)


def shard(first):
    return f"histories/{first:04d}.bin.gz"


def seal(work, root, source, allocations):
    digests, files, lines = [], {}, []
    for first in range(0, len(allocations), SHARD):
        histories = bytearray()
        for b in range(first, min(len(allocations), first+SHARD)):
            line, history = load_checkpoint(work, b, source, allocations[b])
            digests.append(sha(line+history))
            lines.append(line)
            histories.extend(history)
        compressed = gzip.compress(histories, compresslevel=6, mtime=0)
        publish(root/shard(first), compressed)
        files[shard(first)] = sha(compressed)
        print(f"Sealed histories through block {b:04d}", flush=True)
    policies = gzip.compress(b"".join(lines), compresslevel=6, mtime=0)
    publish(root/"policies.jsonl.gz", policies)
    files["policies.jsonl.gz"] = sha(policies)
    record = dict(source=source, blocks=len(digests), markets=MARKETS*len(digests),
                  checkpoint_sha256=digests, sha256=files)
    publish(root/"training-lock.json", canonical(record))
    print(f"Sealed {len(digests)} blocks and {len(digests)*MARKETS:,} markets", flush=True)


def read_release(root, source, allocations):
    seal = json.loads((root/"training-lock.json").read_bytes())
    n = len(allocations)
    names = [shard(i) for i in range(0,n,SHARD)]+["policies.jsonl.gz"]
    if (seal["source"] != source or seal["blocks"] != n or seal["markets"] != n*MARKETS
            or len(seal["checkpoint_sha256"]) != n or set(seal["sha256"]) != set(names)
            or any(sha((root/name).read_bytes()) != seal["sha256"][name] for name in names)):
        raise ValueError("inconsistent or incomplete M3 seal")
    with gzip.open(root/"policies.jsonl.gz") as f:
        for first in range(0,n,SHARD):
            with gzip.open(root/shard(first)) as histories:
                for b in range(first, min(n, first+SHARD)):
                    line, history = f.readline(), histories.read(WIDTH)
                    if sha(line+history) != seal["checkpoint_sha256"][b]:
                        raise ValueError(f"broken seal in block {b}")
                    data = json.loads(line)
                    validate(data, history, b, source, allocations[b])
                    yield data, history
                if histories.read(1):
                    raise ValueError("extra offers")
        if f.read(1):
            raise ValueError("extra policies")


def iter_blocks(root=ROOT):
    yield from read_release(root, check_source(), allocation_hashes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    if sys.version_info[:2] != (3,10) or args.workers < 1:
        parser.error("use Python 3.10 and a positive number of workers")
    if (args.root/"training-lock.json").exists():
        print(f"Verified {sum(1 for _ in iter_blocks(args.root))} sealed blocks. No retraining.")
        return
    source, allocations = check_source(), allocation_hashes()
    run_jobs(args.work, source, allocations, args.workers)
    seal(args.work, args.root, source, allocations)


if __name__ == "__main__":
    main()
