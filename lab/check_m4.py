"""Independent replay of each state, schedule and summary from the M4 protocol."""
from collections import defaultdict
from random import Random

from .reference import (EPS, REWARDS, bank, check, digest, freeze, menu, original,
                        preference, supplier)

LIVE = ("active", "blind", "once", "refusal", "blindR")
ARMS = LIVE + ("base", "early", "late", "earlyR", "lateR", "flatE", "flatL")
LANDMARKS = (2, 10, 50, 200, 1000, 1001, 2000, 3001, 4001, 6000, 8000)


def paths(seed, k):
    background = Random(seed+81).random
    tape = [k]+[int(background()*15) for _ in range(7999)]
    draw, extra = Random(seed+82).random, Random(seed+83).random
    others = [i for i in range(15) if i != k]
    swaps = [others[int(extra()*14)] for _ in range(140)]
    cuts = []
    for start in [1, 3001]:
        slots = list(range(start, start+1000))
        for end in reversed(range(1, 1000)):
            j = int(draw()*(end+1))
            slots[j], slots[end] = slots[end], slots[j]
        for p in slots[:40]:
            tape[p] = k
        for p, v in zip(slots[40:180], swaps):
            tape[p] = v
        for p in slots[180:]:
            if tape[p] == k:
                tape[p] = others[int(extra()*14)]
        cuts.append(set(slots[40:180]))
    early, late = [[k if i in indices else m for i, m in enumerate(tape)] for indices in cuts]
    check(sorted(early) == sorted(late), "order matching")
    return dict(base=tape, early=early, earlyR=early, flatE=early,
                late=late, lateR=late, flatL=late)


def simulate(name, focal, tape, draws):
    buyer, z, u = draws
    x, y, s = [0.]*30, [0.]*30, [0.]*15
    visits, usage = [0]*15, [0]*15
    cumulative = sales = signatures = run = first = relapse = 0
    history = []
    skip = {"blind": 1000, "blindR": 1000, "once": 1}.get(name, 0)
    fixed = name in ("flatE", "flatL")
    for t, standard in enumerate(EPS):
        if t == 0:
            k = focal
            a = b = int(name not in ("refusal", "blindR", "earlyR", "lateR"))
        else:
            e = .45 if fixed else standard
            k = supplier(s, z, t-1, e) if tape is None else tape[t]
            g, h, v, w = buyer[k]
            j = usage[k]
            usage[k] += 1
            i = 2*k
            a = int(h[j] < .5 if g[j] < e or x[i] == x[i+1] else x[i] < x[i+1])
            b = int(w[j] < .5 if v[j] < e or y[i] == y[i+1] else y[i] < y[i+1])
        visits[k] += 1
        reward, profit = REWARDS[k][2*a+b]
        cumulative += profit
        x[2*k+a] += .08*(reward-x[2*k+a])
        y[2*k+b] += .08*(reward-y[2*k+b])
        if name in LIVE and (t >= skip or k != focal):
            s[k] += .08*(profit-s[k])
        if t == 1:
            repeat = int(k == focal)
        if k == focal:
            values = [x[2*k], x[2*k+1], y[2*k], y[2*k+1], s[k]]
            status = preference(values)
            sales += profit > 0
            signatures += a == b == 1
            run = run+1 if status == 0 else 0
            if run == 20 and not first:
                first = t+1
            if first and status == 3:
                relapse = 1
        if t+1 in LANDMARKS:
            history.append([visits[focal], status])
    return dict(n=visits, policy=freeze(x, y, u),
                choice=supplier(s, z, 7999, 0) if name in LIVE else -1,
                profit=cumulative, sales=sales, joint=signatures, repeated=repeat,
                first=first, again=relapse, v=values, path=history, digest=digest(x, y, s))


def replay(row, seed):
    k = row["k"]
    a = row["a"]
    limits = [max(arm["n"][j] for arm in a.values()) for j in range(15)]
    draws, inputs = bank(seed, limits), paths(seed, k)
    for name in ARMS:
        expected = simulate(name, k, inputs.get(name), draws)
        check(expected == a[name], (seed, name, [f for f in expected if expected[f] != a[name][f]]))


def verify(r, deep=False):
    b = r["block"]
    base = 300000000+8192*b+100000000*r["development"]
    check(len(r["data"]) == 20 and len(r["panel"]) == 8, "population")
    if deep:
        for i in range(8):
            check(original(base+256*(24+i)) == r["panel"][i], (b, "panel", i))
    panel = [z["choice"] for z in r["panel"]]
    totals = defaultdict(list)
    for i, row in enumerate(r["data"]):
        k = ([6]*8+[9]*8+[5]*4)[i]
        arms = row["a"]
        check(k == row["k"] and set(arms) == set(ARMS), "allocation")
        if deep:
            replay(row, base+256*i)
        data = {}
        check(arms["flatE"]["digest"] == arms["flatL"]["digest"], "negative control")
        for name, a in arms.items():
            s = preference(a["v"])
            if name not in LIVE:
                n = a["path"]
                check(n[5][0]-1 == (180 if name in ("early", "earlyR", "flatE") else 40)
                      and n[8][0]-n[7][0] == (180 if name in ("late", "lateR", "flatL") else 40),
                      "dose")
            check(a["path"][-1] == [a["n"][k], s] and sum(a["n"]) == 8000 and
                  (s == -1 or s == int(a["policy"][k])), "preference")
            m = dict(AA=int(s == 3), RR=int(s == 0), tie=int(s < 0), visits=a["n"][k],
                     returnRR=int(a["path"][0] == [2, 0]),
                     repeat=a["repeated"], visit1k=a["path"][4][0], sustained=int(a["first"] > 0),
                     relapse=a["again"], trainingProfit=a["profit"]/8000, sales=a["sales"],
                     joint=a["joint"], **menu(a["policy"], panel))
            for t, (count, state) in zip(LANDMARKS[:-1], a["path"][:-1], strict=True):
                m.update({"AA"+str(t): int(state == 3), "N"+str(t): count})
            data[name] = m
        for label in ("active-blind active-once active-refusal refusal-blindR blind-blindR "
                      "early-base late-base early-late earlyR-lateR flatE-flatL").split():
            high, low = label.split("-")
            data[label] = {m: v-data[low][m] for m, v in data[high].items()}
        for metric in list(data["active"]):
            for label, terms in [("feedbackXsale", ["active", "blind", "refusal", "blindR"]),
                                 ("timingXsale", ["early", "late", "earlyR", "lateR"])]:
                a, d, e, f = (data[arm][metric] for arm in terms)
                data.setdefault(label, {})[metric] = a-d-e+f
        for label, measures in data.items():
            for m, value in measures.items():
                if k != 5:
                    totals[f"mixed/{label}/{m}"].append(value)
                if m in ("AA", "RR", "visits", "visit1k", "panel", "worst"):
                    totals[f"{k}/{label}/{m}"].append(value)
    return {name: (sum(values), len(values)) for name, values in totals.items()}
