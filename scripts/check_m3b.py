"""Independent M3b H5 audit from raw checkpoints. No project imports.

The default audit replays the prefix and rebuilds all donor-based schedules.
--deep also replays both focal rows of all nine counterfactual conditions.
"""
import argparse
import csv
import gzip
import json
import math
import random
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np

MENU = [xy for xy in product([100, 650, 800, 1100], repeat=2) if sum(xy) <= 1950]
FOCAL = (6, 9)
ARMS = ("C", "E", "L", "KC", "KE", "KL", "HC", "HE", "HL", "live")
ROUNDS = (1500, 2000, 2500, 3000, 3500, 4000, 5000, 6000, 7000, 8000)
TRANSLATE = bytes.maketrans(b"0123456789abcde", bytes(range(15)))
EPS = {name: [low + (high-low)*(1-t/8000) for t in range(8000)]
       for name, high, low in [("", .60, .02), ("H", .90, .10), ("K", .27375, .27375)]}


def check(ok, location):
    if not ok:
        raise ValueError(f"M3b independent check failed at {location}")


def digest(data):
    return sha256(data).hexdigest()


def tape(raw):
    data = raw.encode("ascii").translate(TRANSLATE)
    check(len(data) == 8000 and max(data) < 15, "offer encoding")
    return data


def status(a, b):
    if not a or not b:
        return "tie"
    return "RA"[a > 0]+"RA"[b > 0]


def margins(record, k):
    i = 2*k
    return [record[key][i+1]-record[key][i] for key in ("qa", "qb")]


def keys(b, i, dev=False):
    # Within each role, maximum offsets (8,2,2,119) are below the four
    # strides. All 6,400 instances fit in disjoint million-seed domains.
    n = 8*b+i
    check(0 <= b < 800 and 0 <= i < 8, "block and pair IDs")
    return [(100_000_000 if dev else 0) + 10_000_000*j + n*stride
            for j, stride in enumerate((64, 64, 64, 128), 4)]


def checkpoint(seed, history, saved):
    """Relearn the first 1,000 markets using three fresh, separate streams."""
    draws = [random.Random(seed+j).random for j in range(3)]
    counts = [0, 0, 0]
    seller, buyers = [0.]*15, [[0.]*30 for _ in range(2)]
    for t, k in enumerate(history[:1000]):
        epsilon = EPS[""][t]
        draw = draws[2]
        counts[2] += 1
        if draw() < epsilon:
            offer = int(draw()*15)
            counts[2] += 1
        else:
            offer, ties = 0, 1
            for j in range(1, 15):
                if seller[j] > seller[offer]:
                    offer, ties = j, 1
                elif seller[j] == seller[offer]:
                    ties += 1
                    counts[2] += 1
                    if draw() < 1/ties:
                        offer = j
        check(offer == k, ("live prefix", t))
        code = []
        u = 2*k
        for i, q in enumerate(buyers):
            counts[i] += 1
            if draws[i]() < epsilon or q[u] == q[u+1]:
                counts[i] += 1
                code.append(int(draws[i]() < .5))
            else:
                code.append(int(q[u+1] > q[u]))
        cost = code[0]*MENU[k][0]+code[1]*MENU[k][1]
        reward, profit = (cost/2, 1950-cost) if cost else (1000, 0)
        for i, action in enumerate(code):
            q = buyers[i]
            q[u+action] = q[u+action]+.08*(reward-q[u+action])
        seller[k] += .08*(profit-seller[k])
    check(saved["steps"] == 1000 and saved["cursors"] == [[seed+j, counts[j]] for j in range(3)]
          and saved["qa"] == buyers[0] and saved["qb"] == buyers[1] and saved["qs"] == seller,
          "checkpoint and stream state")
    initial = [status(*margins(saved,k)) for k in FOCAL]
    check(initial == saved["initial"], "strict eligibility")
    return initial


def positions(seed):
    out = []
    for offset in (3, 4):
        draw = random.Random(seed+offset).random
        pool, order = list(range(1000)), []
        while len(pool)>1:
            j = int(draw()*len(pool))
            order.append(pool[j])
            pool[j] = pool[-1]
            pool.pop()
        out.append(pool + order[::-1])
    return out


def schedules(seed, donor, shuffles, k, metadata):
    """Independently reconstruct the two windows and the per-offer counts."""
    def sampler(offset):
        draw = random.Random(seed+offset+FOCAL.index(k)).random
        alternatives = [j for j in range(15) if j != k]
        return lambda: alternatives[int(14*draw())]

    fill, replace = sampler(5), sampler(7)
    replacement = bytes(replace() for _ in range(140))
    control = bytearray(donor[1000:])
    for start, order in zip((0, 2000), shuffles):
        for n, j in enumerate(order):
            i = start+j
            if n < 40:
                control[i] = k
            elif n < 180:
                control[i] = replacement[n-40]
            elif control[i] == k:
                control[i] = fill()
    result = {"C":control, "E":control.copy(), "L":control.copy()}
    for arm, start, order in zip("EL", (0,2000), shuffles):
        for x in order[40:180]:
            result[arm][start+x] = k
    for name, (early,late) in zip("CEL", ((40,40), (180,40), (40,180))):
        path = result[name]
        check(path[:1000].count(k)==early and path[2000:3000].count(k)==late
              and path[1000:2000]==donor[2000:3000] and path[3000:]==donor[4000:],
              "dose and common continuation")
        check(metadata[name]["digest"] == digest(path)
              and metadata[name]["counts"] == [path.count(i) for i in range(15)], "schedule digest")
    check(metadata["E"]["counts"] == metadata["L"]["counts"], "timing counts")
    return result


def policy(outcome):
    for key in "ab":
        q, policy = outcome["q"+key], outcome[key]
        check(len(q) == 30 and len(policy) == 15 and all(0 <= x <= 1000 for x in q)
              and all(a in (0,1) and q[2*k+a] >= q[2*k+1-a] for k,a in enumerate(policy)),
              "greedy buyer policy")


def replay(start, tape, k, bank, mode, final):
    """Focal-row dynamics given the independently rebuilt timeline."""
    q = [start[key][k*2:k*2+2] for key in ("qa","qb")]
    visits = streak = first = reversed_after = 0
    for t, deal in enumerate(tape, 1000):
        if deal != k:
            continue
        actions = []
        for side, values in enumerate(q):
            gate, act, tie = bank[side]
            if gate[visits] < EPS[mode][t]:
                a = act[visits] < .5
            elif values[0] == values[1]:
                a = tie[visits] < .5
            else:
                a = values[1] > values[0]
            actions.append(a)
        cost = actions[0]*MENU[k][0]+actions[1]*MENU[k][1]
        reward = cost/2 if cost else 1000
        for i, a in enumerate(actions):
            q[i][a] += .08*(reward-q[i][a])
        visits += 1
        now = status(q[0][1]-q[0][0], q[1][1]-q[1][0])
        streak = streak+1 if now == "RR" else 0
        if streak == 20 and first == 0:
            first = t+1
        if first and now == "AA":
            reversed_after = 1
    track = final["track"]
    check(track["first"] == first and track["reversed"] == reversed_after
          and q == [final[key][k*2:k*2+2] for key in ("qa","qb")], "focal independent replay")



def verify_track(track, path, k, terminal):
    visits = track["visits"]
    first = track["first"]
    check(visits == path.count(k) and (first == 0 or 1020 <= first <= 8000)
          and 0 <= track["reversed"] <= bool(first), "sustained event")
    check(len(track["path"]) == len(ROUNDS)
          and all(row[0] == t and row[3] == path.count(k, 0, t-1000)
                  for row, t in zip(track["path"], ROUNDS))
          and track["path"][-1][1:3] == margins(terminal, k), "path")


def inspect_block(data, b, source, *, dev=False, deep=False):
    check(data["source"] == source and data["block"] == b and len(data["pairs"]) == 8, "block")
    check(data["panel"] == [p["panelChoice"] for p in data["pairs"]], "panel")
    row = dict(block=b, eligible=0, **dict.fromkeys(ARMS, 0))
    for i, p in enumerate(data["pairs"]):
        seeds = keys(b, i, dev)
        check(p["keys"] == seeds and p["decisions"] == 3*8000+18*7000, "seeds or budget")
        history, donor = map(tape, (p["history"], p["donor"]))
        cp, live = p["checkpoint"], p["live"]
        initial = checkpoint(seeds[0], history, cp)
        policy(live)
        for values, action in [(live["qs"], live["choice"]), (p["panelValues"], p["panelChoice"])]:
            check(len(values) == 15 and action in range(15)
                  and max(values) == values[action], "seller policy")
        shuffles = positions(seeds[0])
        check(set(p["forks"]) == {"6", "9"}, "orientations")
        for k, start in zip(FOCAL, initial):
            paths = schedules(seeds[0], donor, shuffles, k, p["schedules"][str(k)])
            verify_track(live["track"][str(k)], history[1000:], k, live)
            forks = p["forks"][str(k)]
            check(set(forks) == set(ARMS[:-1]), "arms")
            check(all(forks["KE"][s] == forks["KL"][s] for s in ("a", "b", "qa", "qb")),
                  "constant exploration invariance")
            for mode in ("", "K", "H"):
                check(forks[mode+"C"]["track"]["path"][:4] == forks[mode+"L"]["track"]["path"][:4],
                      "pre-late agreement")
            if deep:
                cap = paths["E"].count(k)
                bank = []
                for side in range(2):
                    columns = []
                    for purpose in range(3):
                        draw = random.Random(seeds[3]+4*(15*side+k)+purpose).random
                        columns.append([draw() for _ in range(cap)])
                    bank.append(columns)
            for label, outcome in forks.items():
                path = paths[label[-1]]
                policy(outcome)
                verify_track(outcome["track"], path, k, outcome)
                if deep:
                    replay(cp, path, k, bank, label[:-1], outcome)
            if start == "AA":
                row["eligible"] += 1
                for label, outcome in {**forks, "live": live}.items():
                    row[label] += status(*margins(outcome, k)) == "RR"
    row["difference"] = row["E"]-row["C"]
    return row


def resample(rows):
    """Direct whole-block indexing, retaining every eligible denominator."""
    counts = np.array([row["eligible"] for row in rows])
    diffs = np.array([row["E"]-row["C"] for row in rows])
    n = len(rows)
    check(n > 1 and np.all((0 <= counts) & (counts <= 16)), "stratum")
    out = dict(numerator=int(diffs.sum()), denominator=int(counts.sum()),
               nonempty_blocks=int(np.count_nonzero(counts)), empty_draws=0,
               mean=None, sd=None, mcse=None, lo=None, hi=None)
    if not counts.any():
        out["empty_draws"] = 20000
        return out
    mean = out["numerator"]/out["denominator"]
    sd = float(np.std(diffs-mean*counts, ddof=1)/counts.mean())
    out.update(mean=mean, sd=sd, mcse=sd/math.sqrt(n))
    rng = np.random.default_rng(91_000_000)
    samples = []
    for _ in range(200):
        idx = rng.choice(n, (100, n), replace=True)
        totals = counts[idx].sum(axis=1)
        out["empty_draws"] += int(np.sum(totals == 0))
        if not out["empty_draws"]:
            samples.extend(diffs[idx].sum(axis=1)/totals)
    if not out["empty_draws"]:
        lo, hi = np.percentile(samples, [2.5, 97.5], method="linear")
        out.update(lo=float(lo), hi=float(hi))
    return out


def chunk(job):
    path, hash_value, first, lines, source, deep = job
    check(digest(path.read_bytes()) == hash_value, str(path))
    rows = []
    with gzip.open(path, "rb") as stream:
        for b, expected in enumerate(lines, first):
            line = stream.readline()
            check(digest(line) == expected and line.endswith(b"\n"), f"checkpoint {b}")
            rows.append(inspect_block(json.loads(line), b, source, deep=deep))
        check(not stream.read(1), "trailing data")
    return rows


def compare(root, rows):
    with (root/"primary_blocks.csv").open() as f:
        expected = [{k:int(v) for k, v in r.items()} for r in csv.DictReader(f)]
    check(rows == expected, "primary ledger")
    result = resample(rows)
    with (root/"summary.csv").open() as f:
        summary, = [r for r in csv.DictReader(f) if r["orientation"] == "pooled"
                    and r["initial"] == "AA" and r["comparison"] == "E-C" and r["metric"] == "RR"]
    for name, value in result.items():
        check(summary[name] == "" if value is None else
              math.isclose(value, float(summary[name]), rel_tol=0, abs_tol=1e-13), name)
    return result


def audit(root, workers, deep):
    lock = Path("configs/m3b-lock.json").read_bytes()
    for filename, sha in json.loads(lock).items():
        check(digest(Path(filename).read_bytes()) == sha, filename)
    source = digest(lock)
    seal = json.loads((root/"training-lock.json").read_bytes())
    names = [f"raw/{first:04d}.jsonl.gz" for first in range(0, 800, 50)]
    lines = seal["checkpoint_sha256"]
    check(seal["blocks"] == len(lines) == 800 and seal["markets"] == 960_000_000
          and source == seal["source"] and sorted(seal["sha256"]) == names, "seal")
    jobs = [(root/name, seal["sha256"][name], j*50, lines[50*j:50*j+50], source, deep)
            for j, name in enumerate(names)]
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for batch in pool.map(chunk, jobs):
            rows.extend(batch)
            print(f"Independent audit {len(rows)}/800 blocks", flush=True)
    print(json.dumps(compare(root, rows), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("results/m3b"))
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--deep", action="store_true")
    args = parser.parse_args()
    audit(args.root, args.workers, args.deep)
