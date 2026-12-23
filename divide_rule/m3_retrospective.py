"""Reconstruct M3 buyer tables from the sealed offers, without running suppliers."""
import argparse
import csv
import gzip
import hashlib
import io
import random
import struct
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic

from .game import OFFERS
from .learning import binary, update, outcomes
from .m3_design import seeds, N, T, M3
from .m3_run import iter_blocks

OUT = Path("results/m3-retrospective")
TIMES = (400, 1000, 2000, 4000, 8000)
FOCAL = (OFFERS.index((650,800)), OFFERS.index((800,650)))
WINDOWS = ((0,1000),(1000,2000),(2000,3000),(3000,4000),(4000,8000))
ARMS = "ABCD"
STATES = ("AA", "AR", "RA", "RR", "tie")
EPS = tuple(M3["floor"]+(M3["start"]-M3["floor"])*(1-t/T) for t in range(T))
HEADER = ["block","arm","pair","offer","round","state","left_R","left_A","right_R","right_A",
          "visits","pre","early","middle","late","continuation"]


def classify(lr, la, rr, ra):
    """Strict post-update preferences in buyer order. Never break ties for observation."""
    if lr == la or rr == ra:
        return "tie"
    return ("A" if la > lr else "R")+("A" if ra > rr else "R")


def learner(tape, left_seed, right_seed):
    """Process one pair's tape, using only that pair's two original streams."""
    if len(tape) != T:
        raise ValueError("incomplete sequence")
    ldraw, rdraw = random.Random(left_seed).random, random.Random(right_seed).random
    left, right = [0.]*30, [0.]*30
    rewards, gain = outcomes(M3["sharing"])[1], M3["gain"]
    previous, tables = 0, []
    for stop in TIMES:
        for t in range(previous, stop):
            k, eps = tape[t], EPS[t]
            row = k+k
            a, b = binary(left,row,eps,ldraw), binary(right,row,eps,rdraw)
            r1, r2, _ = rewards[k][a][b]
            update(left,row+a,r1,gain)
            update(right,row+b,r2,gain)
        # Store full copies before any subsequent decision, without sampling.
        tables.append((left.copy(), right.copy()))
        previous = stop
    frozen = [[binary(q,2*k,0,draw) for k in range(15)]
              for q,draw in ((left,ldraw),(right,rdraw))]
    return tables, frozen


def reconstruct(item):
    record, histories = item
    b = record["block"]
    streams = seeds(b)
    rows, digests = [], [hashlib.sha256() for _ in TIMES]
    for label in ARMS:
        original = record["arms"][label]
        start = 0 if label in "AC" else N*T
        prefix = "" if label in "AB" else "replay_"
        for i in range(N):
            tape = histories[start+i:start+N*T:N]
            tables, frozen = learner(tape, streams[prefix+"A"][i], streams[prefix+"B"][i])
            for j, key in enumerate(("a","b")):
                if tables[-1][j] != original["q"+key][i] or frozen[j] != original[key][i]:
                    raise ValueError(f"failed final-state check in {b} {label} {i} {key}")
            for digest, (left,right) in zip(digests,tables):
                digest.update(struct.pack("<60d", *left, *right))
            for k in FOCAL:
                visits = [tape.count(k,lo,hi) for lo,hi in WINDOWS]
                for t,(left,right) in zip(TIMES,tables):
                    values = left[2*k:2*k+2]+right[2*k:2*k+2]
                    rows.append([b,label,i,k,t,classify(*values),*values,tape.count(k,0,t),*visits])
    return rows, [b, *(d.hexdigest() for d in digests)]


def run(workers=3):
    OUT.mkdir(exist_ok=True)
    start = monotonic()
    pending = deque()
    archive = iter_blocks()
    with ProcessPoolExecutor(max_workers=workers) as pool, (OUT/"table_hashes.csv").open("w") as checks, \
            (OUT/"snapshots.csv.gz").open("wb") as raw, \
            gzip.GzipFile(filename="", fileobj=raw,
                          mode="wb",mtime=0,compresslevel=5) as data, \
            io.TextIOWrapper(data,encoding="utf-8",newline="") as stream:
        digests, records = [csv.writer(f,lineterminator="\n") for f in (checks,stream)]
        digests.writerow(["block",*TIMES])
        records.writerow(HEADER)
        for b in range(M3["blocks"]):
            while len(pending) < min(workers*2,M3["blocks"]-b):
                pending.append(pool.submit(reconstruct,next(archive)))
            rows, hashes = pending.popleft().result()
            if hashes[0] != b:
                raise ValueError("unexpected order")
            records.writerows(rows)
            digests.writerow(hashes)
            if (b+1)%25 == 0 or b == 0:
                elapsed = monotonic()-start
                print(f"{b+1}/800 blocks, {(b+1)*4*N*T:,} buyer markets, {elapsed:.1f}s, "
                      f"ETA {elapsed*(799-b)/(b+1):.0f}s",flush=True)
        if next(archive,None) is not None:
            raise ValueError("excess blocks")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers",type=int,default=3)
    args = p.parse_args()
    if args.workers < 1:
        p.error("expected positive worker count")
    run(args.workers)
