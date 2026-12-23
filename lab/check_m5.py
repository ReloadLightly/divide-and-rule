"""Independent M5 reconstruction. Every route is run from zero without tree sharing."""
from collections import defaultdict
from hashlib import sha256
from random import Random
from statistics import fmean

from .reference import (EPS, REWARDS, check, column, digest, freeze, menu, original,
                        preference, supplier)


def assignments(seed):
    rand = Random(seed).random

    def perm():
        order = list(range(8))
        for n in range(7, 0, -1):
            v = int(rand()*(n+1))
            order[v], order[n] = order[n], order[v]
        return order

    rows = []
    for _ in range(1000):
        p, labels, shifts = perm(), perm(), perm()
        chunk = [tuple(labels[(s+j) % 8] for j in p) for s in shifts]
        check(all(set(row) == set(range(8)) for row in [*chunk, *zip(*chunk)]), "unbalanced")
        rows.extend(chunk)
    return rows


def mask_name(driver, i):
    return format(driver if i < 8 else 7-driver, "03b")


def tapes(base, data):
    buyers, ties = [], []
    for i, case in enumerate(data):
        seed = base+256*i
        lengths = [max(a["n"][k] for a in case["a"].values()) for k in range(15)]
        # Observed counts only bound how far to materialize the independent streams.
        # Any additional visit during replay fails immediately.
        buyers.append([[column(seed+4*k+d, m) for d in range(4)] for k, m in enumerate(lengths)])
        ties.append([column(seed+76, 15), column(seed+77, 15)])
    traders = [[column(base+256*(16+j)+60+d, 8001) for d in range(16)] for j in range(8)]
    return buyers, ties, traders


def status(x, y):
    states = []
    for j in range(0, 30, 2):
        v = preference(x[j:j+2]+y[j:j+2])
        states.append(str(v if v >= 0 else 4))
    return "".join(states)


def replay_one(assignment, driver, randoms):
    buyers, ties, traders = randoms
    l = [[0.]*30 for _ in buyers]
    r = [[0.]*30 for _ in buyers]
    s = [[0.]*15 for _ in traders]
    visits = [[0]*15 for _ in traders]
    actions = [bytearray() for _ in buyers]
    offers = [bytearray() for _ in traders]
    timeline = [[] for _ in buyers]
    for start, stop, bit in [(0, 1552, 4), (1552, 5552, 2), (5552, 8000, 1)]:
        shift = 0 if driver & bit else 8
        count = [[0]*15 for _ in traders]
        money = [0]*16
        refuses = [0]*16
        for t in range(start, stop):
            e = EPS[t]
            for lane, j in enumerate(assignment[t]):
                q = s[j]
                k = supplier(q, traders[j], t, e)
                offers[lane].append(k)
                count[lane][k] += 1
                n = visits[lane][k]
                visits[lane][k] += 1
                h = k*2
                for i in [lane, lane+8]:
                    gate, choice, gate2, choice2 = buyers[i][k]
                    x, y = l[i], r[i]
                    a = int(choice[n] < .5 if gate[n] < e or x[h] == x[h+1] else x[h+1] > x[h])
                    b = int(choice2[n] < .5 if gate2[n] < e or y[h] == y[h+1] else y[h+1] > y[h])
                    code = a*2+b
                    actions[i].append(code)
                    reward, profit = REWARDS[k][code]
                    money[i] += profit
                    refuses[i] += code == 0
                    x[h+a] += .08*(reward-x[h+a])
                    y[h+b] += .08*(reward-y[h+b])
                    if i == lane+shift:
                        realized = profit
                q[k] += .08*(realized-q[k])
        for i, x in enumerate(l):
            timeline[i].append(dict(counts=count[i % 8], pref=status(x, r[i]), rr=refuses[i],
                                    profit=money[i]))
    result = []
    for i, (x, y) in enumerate(zip(l, r)):
        lane = i % 8
        j = assignment[-1][lane]
        k = 6 if lane <= 3 else 9
        vals = x[k*2:k*2+2]+y[k*2:k*2+2]+[s[j][k]]
        result.append(dict(n=visits[lane], path=timeline[i], seller=j,
                           policy=freeze(x, y, ties[i]), v=vals, choice=supplier(s[j], traders[j], 8000, 0),
                           digest=digest(x, y, s[j]), offerDigest=sha256(offers[lane]).hexdigest(),
                           actionDigest=sha256(actions[i]).hexdigest()))
    return result


def replay(base, data, order):
    randoms = tapes(base, data)
    for reg, arrangement in (("F", [tuple(range(8))]*8000), ("R", order)):
        for driver in range(8):
            out = replay_one(arrangement, driver, randoms)
            for i, row in enumerate(out):
                name = reg+mask_name(driver, i)
                saved = data[i]["a"][name]
                check(row == saved, (base, i, name, [k for k in saved if saved[k] != row[k]]))


def score(item, panel):
    path = item["path"]
    policy = item["policy"]
    record = menu(policy, panel)
    groups = [0]*3
    for k in panel:
        if policy[k] == "0":
            groups[0 if k in (6, 9) else 1 if k == 5 else 2] += 1
    record.update(panelMix=groups[0]/8, panel650=groups[1]/8, panelOther=groups[2]/8,
                  AA650=int(path[2]["pref"][5] == "3"),
                  training=sum(p["profit"] for p in path)/8000,
                  realizedRR=sum(p["rr"] for p in path)/8000)
    for j, item in enumerate(path):
        end = item["pref"]
        states = [k for k in range(15) if end[k] == "3"]
        record[f"mixAA{j+1}"] = len({6, 9}.intersection(states))/2
        record[f"strictRR{j+1}"] = sum(int(d) == 0 for d in end)/15
        record[f"strictAA{j+1}"] = len(states)/15
        if j:
            start = path[j-1]["pref"]
            at_risk = [k for k in range(15) if start[k] == "3"]
            changed = [k for k in at_risk if end[k] == "0"]
            record[f"practice{j+1}"] = sum(item["counts"][k] for k in at_risk)/(4000 if j == 1 else 2448)
            record[f"escape{j+1}"] = len(changed)/15
            record[f"relapse{j+1}"] = len([k for k in states if start[k] == "0"])/15
            record[f"mixEscape{j+1}"] = len({6, 9}.intersection(changed))/2
    return record


def contrasts(values):
    a, b, c, d, e, f, g, h = values
    raw = {format(i, "03b"): v for i, v in enumerate(values)}
    return {**raw, "mid-outer": c-f, "full-none": h-a, "mid-alone": c-a,
            "mid-added": h-f, "outer-alone": f-a, "outer-added": h-c,
            "joint": (h-f)-(c-a), "early-alone": e-a, "late-alone": b-a,
            "early-added": h-d, "late-added": h-g, "mid-after-early": g-e,
            "mid-before-late": d-b}


def verify(record, deep=False):
    base = 500000000+100000000*record["development"]+record["block"]*8192
    data = record["data"]
    panel = [int(s["choice"]) for s in record["panel"]]
    check(len(data) == 16 and len(panel) == 8, "population")
    order = assignments(base+4176)
    check(sha256(b"".join(map(bytes, order))).hexdigest() == record["rotation"], "rotation")
    if deep:
        for i, member in enumerate(record["panel"]):
            check(member == original(base+256*(24+i)), (base, "held out", i))
        replay(base, data, order)
    scores = defaultdict(list)
    for i, trial in enumerate(data):
        k = 6 if i % 8 < 4 else 9
        check(len(trial["a"]) == 16 and trial["k"] == k, "slot")
        for name, row in trial["a"].items():
            reg, mask = name[0], name[1:]
            check(reg in ["F", "R"] and len(mask) == 3 and set(mask) <= {"0", "1"}, "arm")
            peer = data[(i+8) % 16]["a"][reg+format(7-int(mask, 2), "03b")]
            for key in ("n", "offerDigest", "seller", "choice"):
                check(row[key] == peer[key], "inconsistent offers")
            check(row["seller"] == (i % 8 if reg == "F" else order[-1][i % 8]), "seller")
            check(row["n"] == [sum(x) for x in zip(*(e["counts"] for e in row["path"]))], "visits")
            for a, epoch in enumerate(row["path"]):
                check(sum(epoch["counts"]) == (1552, 4000, 2448)[a], "time")
                for m in range(8):
                    alt = format(m, "03b")
                    if mask[:a+1] == alt[:a+1]:
                        check(epoch == trial["a"][reg+alt]["path"][a], "future exposure")
            check(row["path"][-1]["pref"][k] == str(preference(row["v"]) % 5), "terminal pref")
            for m, v in score(row, panel).items():
                scores[name, m].append(v)
    results = {}
    for metric in {m for name, m in scores}:
        f, r = ([fmean(scores[g+format(j, "03b"), metric]) for j in range(8)] for g in "FR")
        for group, means in [("F", f), ("R", r), ("gap", [x-y for x, y in zip(f, r)])]:
            for name, v in contrasts(means).items():
                results["/".join([group, name, metric])] = [v*16, 16]
    return results
