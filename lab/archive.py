"""One durable checkpoint per independent block. Never score a partial archive."""
import gzip
import hashlib
import importlib
import json
import os
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from queue import Queue


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, allow_nan=False, sort_keys=True, separators=(",", ":"))+"\n").encode()


def write(path, data, replace=False):
    """A completed link survives an interrupted writer. Never replace a seal."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, prefix=".stage-") as out:
        tmp = Path(out.name)
        try:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
            if replace:
                os.replace(tmp, path)
            else:
                try:
                    os.link(tmp, path)
                except FileExistsError:
                    require(path.read_bytes() == data, f"conflicting data at {path}")
        finally:
            tmp.unlink(missing_ok=True)


def config(study):
    require(re.fullmatch(r"m[1-9]\d*", study), "invalid study name")
    cfg = json.loads(Path(f"configs/lab/{study}.json").read_bytes())
    require(cfg["id"] == study and 0 < cfg["blocks"] <= 10000 and cfg["pairs"] <= 24
            and cfg["panel"] == 8 and cfg["rounds"] == 8000, "bad design or stream capacity")
    return cfg


def module(cfg):
    return importlib.import_module("lab."+cfg["id"])


def lockfile(cfg):
    return Path("configs/lab")/(cfg["id"]+".lock.json")


def inventory(cfg):
    sid = cfg["id"]
    files = ["requirements.txt", "divide_rule/m3_engine.js", "divide_rule/learning.py",
             "divide_rule/game.py", "lab/__init__.py", "lab/archive.py", "lab/kernel.js",
             "lab/worker.js", "lab/inference.py", f"lab/{sid}.py", f"lab/{sid}.js",
             f"configs/lab/{sid}.json", f"configs/lab/{sid}.pilot.csv",
             f"docs/lab/{sid}_protocol.md", "docs/lab/method.md", *cfg.get("kernels", []),
             *cfg.get("sources", [])]
    return {f: sha(Path(f).read_bytes()) for f in sorted(files)}


def register(cfg):
    # Both development and production reserve all 32 slots, even if unused.
    used = [(0, 200_000_000)]
    for path in Path("configs/lab").glob("m*.lock.json"):
        if path != lockfile(cfg):
            used.extend(json.loads(path.read_bytes())["reserved"])
    seed = cfg["seed"]
    spans = [[x, x+8192*cfg["blocks"]] for x in [seed, seed+100_000_000]]
    spans.append([cfg["bootstrap"], cfg["bootstrap"]+1])
    for a, b in spans:
        require(0 <= a < b <= 2**32 and all(d <= a or b <= c for c, d in used),
                "overlapping stream reservations")
        used.append((a, b))
    doc = dict(study=cfg["id"], reserved=spans, files=inventory(cfg))
    write(lockfile(cfg), (json.dumps(doc, indent=2, sort_keys=True)+"\n").encode())
    return source(cfg)


def dev_version(cfg):
    names = ["lab/kernel.js", "lab/worker.js", "divide_rule/m3_engine.js",
             f"lab/{cfg['id']}.js", *cfg.get("kernels", [])]
    return "dev-"+sha(encode(cfg)+encode([sha(Path(f).read_bytes()) for f in names]))


def source(cfg):
    raw = lockfile(cfg).read_bytes()
    require(json.loads(raw)["files"] == inventory(cfg), "protocol or numerical source changed")
    return sha(raw)


def decode(line, cfg, block, dev):
    record = json.loads(line)
    require(record["block"] == block and record["development"] is dev, "block/stream mismatch")
    module(cfg).check(record, cfg)
    return record


@contextmanager
def pool(cfg, workers):
    """Bounded Node processes. A Python thread holds one pipe for one complete job."""
    require(1 <= workers <= 32, "invalid worker count")
    queue, active = Queue(), []
    try:
        for _ in range(workers):
            process = subprocess.Popen(["node", "lab/worker.js", cfg["id"]],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            active.append(process)
            queue.put(process)

        def run(b, dev):
            p = queue.get()
            try:
                p.stdin.write(encode(dict(block=b, development=dev)))
                p.stdin.flush()
                line = p.stdout.readline()
                require(line.endswith(b"\n"), f"incomplete worker output for {b}")
                return line
            finally:
                queue.put(p)
        yield run
    finally:
        for p in active:
            p.stdin.close()
            p.stdout.close()
        for p in active:
            require(p.wait() == 0, "worker failed")


def checkpoint(work, cfg, b, dev, version, run=None):
    path = work/f"{b:05}.gz"
    if not path.exists():
        require(run is not None, f"missing checkpoint {b}")
        line = run(b, dev)
        decode(line, cfg, b, dev)
        header = encode([version, b, dev, sha(line)])
        write(path, gzip.compress(header+line, compresslevel=3, mtime=0))
    header, line = gzip.decompress(path.read_bytes()).split(b"\n", 1)
    require(json.loads(header) == [version, b, dev, sha(line)], f"bad checkpoint {b}")
    decode(line, cfg, b, dev)
    return line


def train(cfg, work, workers, *, development=False, count=None, limit=None):
    version = dev_version(cfg) if development else source(cfg)
    count = cfg["blocks"] if count is None else count
    require(0 < count <= cfg["blocks"] and (development or count == cfg["blocks"]), "sample")
    work.mkdir(parents=True, exist_ok=True)
    pending = []
    for b in range(count):
        if (work/f"{b:05}.gz").exists():
            checkpoint(work, cfg, b, development, version)
        else:
            pending.append(b)
    print(f"{count-len(pending)}/{count} checkpoints validated", flush=True)
    start = time.monotonic()
    if not pending:
        return
    with pool(cfg, workers) as run, ThreadPoolExecutor(workers) as executor:
        def work_one(b):
            checkpoint(work, cfg, b, development, version, run)
            return b
        for n, _ in enumerate(executor.map(work_one, pending[:limit]), 1):
            if n == len(pending) or n % 20 == 0:
                elapsed = time.monotonic()-start
                print(f"{count-len(pending)+n}/{count}  {elapsed:.1f}s  "
                      f"ETA {(len(pending)-n)*elapsed/n:.0f}s", flush=True)


def seal(cfg, work, root):
    version, total = source(cfg), cfg["blocks"]
    hashes, shards = [], {}
    for first in range(0, total, 25):
        raw = bytearray()
        for b in range(first, min(total, first+25)):
            line = checkpoint(work, cfg, b, False, version)
            hashes.append(sha(line))
            raw.extend(line)
        name = f"raw/{first:05}.jsonl.gz"
        data = gzip.compress(bytes(raw), compresslevel=6, mtime=0)
        write(root/name, data)
        shards[name] = sha(data)
    data = dict(id=cfg["id"], source=version, blocks=total, hashes=hashes, shards=shards,
                markets=module(cfg).markets(cfg)*total)
    write(root/"seal.json", encode(data))
    return data


def records(cfg, root):
    """Iterate in allocation order. Readers must consume the complete iterator."""
    info = json.loads((root/"seal.json").read_bytes())
    total = cfg["blocks"]
    names = [f"raw/{i:05}.jsonl.gz" for i in range(0, total, 25)]
    require(info["source"] == source(cfg) and info["id"] == cfg["id"] and
            info["blocks"] == len(info["hashes"]) == total and list(info["shards"]) == names
            and info["markets"] == module(cfg).markets(cfg)*total, "invalid seal")
    b = 0
    for name in names:
        data = (root/name).read_bytes()
        require(sha(data) == info["shards"][name], "shard corruption "+name)
        lines = gzip.decompress(data).splitlines(keepends=True)
        require(len(lines) == min(25, total-b), "shard length")
        for line in lines:
            require(sha(line) == info["hashes"][b], f"block {b}")
            yield decode(line, cfg, b, False)
            b += 1
    require(b == total, "incomplete archive")
