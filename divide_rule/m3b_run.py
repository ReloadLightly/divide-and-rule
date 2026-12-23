"""Deterministic block jobs, atomic checkpoints and ordered M3b release. No evaluation."""
import argparse
import gzip
import hashlib
import json
import math
import os
import queue
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from time import monotonic

ROOT = Path("results/m3b")
WORK = Path(".m3b-work")
LOCK = Path("configs/m3b-lock.json")
ALLOC = Path("configs/m3b-allocations.csv")
CONFIG = Path("configs/m3b.json")
CFG = json.loads(CONFIG.read_text())
BLOCKS, SHARD = CFG["blocks"], CFG["shard_blocks"]
ENGINE = "divide_rule/m3b_engine.js"
MARKETS = 8*(3*8000 + 18*7000)
FILES = (str(CONFIG),str(ALLOC),ENGINE,"requirements.txt","docs/m3b_protocol.md",
         "docs/m3b_statistics.md","docs/m3b_theory.md","docs/m3_retrospective.md",
         "divide_rule/m3_engine.js","divide_rule/__init__.py","divide_rule/game.py",
         "divide_rule/m3b_run.py","divide_rule/m3b_register.py","divide_rule/m3b_eval.py",
         "divide_rule/m3b_analysis.py","scripts/check_m3b.py","divide_rule/m3b_precision.py",
         "configs/m3b-precision.csv","divide_rule/m3b_cases.py","scripts/m3b_trace.cjs")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def jsonline(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def sources():
    return {name: sha(Path(name).read_bytes()) for name in FILES}


def check_source():
    if json.loads(LOCK.read_bytes()) != sources():
        raise ValueError("numerical source differs from the prospective M3b lock")
    return sha(LOCK.read_bytes())


def keys(b, i, dev=False):
    offset = CFG["development_offset"] if dev else 0
    return [CFG[role+"_seed"]+offset+(8*b+i)*(128 if role=="fork" else 64)
            for role in ("live","donor","panel","fork")]


def allocation(b, dev=False):
    return sha(jsonline([keys(b,i,dev) for i in range(8)]))


def allocations():
    if ALLOC.read_text() != "block,sha256\n"+"".join(f"{b},{allocation(b)}\n" for b in range(BLOCKS)):
        raise ValueError("stream commitment mismatch")


def publish(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"refusing to overwrite {path}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp,path)
    finally:
        tmp.unlink()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(data, source, b, dev):
    require(data["block"]==b and data["source"]==source and len(data["pairs"])==8, "block header")
    require(data["panel"]==[p["panelChoice"] for p in data["pairs"]],"inconsistent panel")
    for i,p in enumerate(data["pairs"]):
        require(p["keys"]==keys(b,i,dev) and p["decisions"]==MARKETS//8, "incorrect identity/budget")
        require(p["panelChoice"] in range(15) and len(p["panelValues"])==15 and
                p["panelValues"][p["panelChoice"]]==max(p["panelValues"]),"panel action")
        require(all(len(p[name])==8000 and not set(p[name])-set("0123456789abcde")
                    for name in ("history","donor")), "bad live history")
        cp = p["checkpoint"]
        require(cp["steps"]==1000 and len(cp["qs"])==15 and len(cp["cursors"])==3,
                "incomplete checkpoint")
        require(set(p["forks"])=={"6","9"}, "missing orientation")
        for k,arms in p["forks"].items():
            require(set(arms)=={m+a for m in ("","K","H") for a in "CEL"}, "missing branch")
            for key in ("qa","qb","a","b"):
                require(arms["KE"][key]==arms["KL"][key],"constant exploration mismatch")
            counts = p["schedules"][k]
            require(counts["E"]["counts"]==counts["L"]["counts"], "unmatched counts")
            for tag,meta in counts.items():
                require(sum(meta["counts"])==7000 and len(meta["digest"])==64, "incomplete exposure")
                for mode in ("","K","H"):
                    tr=arms[mode+tag]["track"]
                    require(tr["visits"]==meta["counts"][int(k)] and len(tr["path"])==10,"visit mismatch")
        for record in [cp,p["live"],*(x for arms in p["forks"].values() for x in arms.values())]:
            for role in ("a","b"):
                q = record["q"+role]
                require(len(q)==30 and all(map(math.isfinite,q)), "invalid values")
                if record is not cp:
                    actions=record[role]
                    require(len(actions)==15 and all(
                        a in (0,1) and q[2*j+a]>=q[2*j+1-a] for j,a in enumerate(actions)),
                        "policy disagrees with values")


def checkpoint(work,b):
    return work/f"{b:04d}.json.gz"


def read(work,source,b,dev):
    line = gzip.decompress(checkpoint(work,b).read_bytes())
    require(line.endswith(b"\n") and line.count(b"\n")==1, "invalid checkpoint line")
    validate(json.loads(line),source,b,dev)
    return line


def rss(workers):
    try:
        pids=[os.getpid(),*[p.pid for p in workers]]
        kb=sum(int(s.split()[1]) for pid in pids for s in Path(f"/proc/{pid}/status").read_text().splitlines()
               if s.startswith("VmRSS:"))
        return f"{kb/1024:.0f} MiB"
    except OSError:
        return "unavailable"


def run_jobs(work,source,n,workers,*,dev=False):
    jobs, storage=[],0
    for b in range(n):
        path=checkpoint(work,b)
        if path.exists():
            read(work,source,b,dev)
            storage+=path.stat().st_size
        else:
            jobs.append(b)
    prior=n-len(jobs)
    print(f"Validated {prior}/{n} blocks | {workers} workers | {len(jobs)*MARKETS:,} markets pending",
          flush=True)
    if not jobs:
        return
    # Queue limits the number of open pipes. A worker owns no inter-block learner state.
    procs=[]
    ready=queue.Queue()
    def one(b):
        proc=ready.get()
        try:
            proc.stdin.write(jsonline(dict(block=b,source=source,dev=dev)))
            proc.stdin.flush()
            line=proc.stdout.readline()
            require(line.endswith(b"\n"),f"worker exited on block {b}")
        finally:
            ready.put(proc)
        validate(json.loads(line),source,b,dev)
        data=gzip.compress(line,compresslevel=5,mtime=0)
        publish(checkpoint(work,b),data)
        return b,len(data)

    start=monotonic()
    try:
        for _ in range(min(workers,len(jobs))):
            proc=subprocess.Popen(["node",ENGINE],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
            procs.append(proc)
            ready.put(proc)
        with ThreadPoolExecutor(max_workers=len(procs)) as pool:
            tasks=[pool.submit(one,b) for b in jobs]
            try:
                for count, task in enumerate(as_completed(tasks),1):
                    b,size=task.result()
                    storage+=size
                    done=prior+count
                    if count==1 or done%5==0 or done==n:
                        elapsed=monotonic()-start
                        speed=count*MARKETS/elapsed
                        print(f"saved {b:04} | {done}/{n} blocks {done/n:.2%} | {done*MARKETS:,} markets "
                              f"| {speed:,.0f}/s | elapsed {elapsed:.1f}s | ETA {(n-done)*MARKETS/speed:.0f}s "
                              f"| RSS {rss(procs)} | disk {storage/2**20:.1f} MiB",flush=True)
            except BaseException:
                for t in tasks:
                    t.cancel()
                raise
    finally:
        for p in procs:
            p.stdin.close()
            p.stdout.close()
            p.wait()


def shard(first):
    return f"raw/{first:04d}.jsonl.gz"


def seal(work,root,source,n,*,dev=False):
    lines, files=[],{}
    for first in range(0,n,SHARD):
        chunk=bytearray()
        for b in range(first,min(first+SHARD,n)):
            raw=read(work,source,b,dev)
            lines.append(sha(raw))
            chunk.extend(raw)
        payload=gzip.compress(chunk,compresslevel=5,mtime=0)
        publish(root/shard(first),payload)
        files[shard(first)]=sha(payload)
        print(f"Verified and archived {len(lines)}/{n} blocks",flush=True)
    record=dict(blocks=n,markets=n*MARKETS,source=source,checkpoint_sha256=lines,sha256=files)
    publish(root/"training-lock.json",jsonline(record))
    print(f"Sealed {n} blocks | {n*MARKETS:,} markets",flush=True)


def read_release(root,source,n,*,dev=False):
    record=json.loads((root/"training-lock.json").read_bytes())
    files=record["sha256"]
    names=[shard(b) for b in range(0,n,SHARD)]
    require(record["blocks"]==n and record["markets"]==n*MARKETS and record["source"]==source
            and len(record["checkpoint_sha256"])==n and set(names)==set(files),"incomplete seal")
    for name in names:
        require(sha((root/name).read_bytes())==files[name],f"corrupt archive {name}")
    for first in range(0,n,SHARD):
        with gzip.open(root/shard(first)) as stream:
            for b in range(first,min(first+SHARD,n)):
                line=next(stream)
                require(sha(line)==record["checkpoint_sha256"][b],"changed block")
                data=json.loads(line)
                validate(data,source,b,dev)
                yield data
            require(not stream.read(1),"extra records")


def iter_blocks(root=ROOT):
    allocations()
    yield from read_release(root,check_source(),BLOCKS)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--work",type=Path,default=WORK)
    parser.add_argument("--workers",type=int,default=4)
    args=parser.parse_args()
    if args.workers<1:
        parser.error("workers must be positive")
    if (args.root/"training-lock.json").exists():
        print(f"Verified {sum(1 for _ in iter_blocks(args.root))} sealed M3b blocks")
        return
    allocations()
    source=check_source()
    run_jobs(args.work,source,BLOCKS,args.workers)
    seal(args.work,args.root,source,BLOCKS)


if __name__=="__main__":
    main()
