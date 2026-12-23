"""M4 checks and paired, block-level sufficient statistics."""
import math
from .archive import require


def markets(c):
    return c["rounds"]*(c["pairs"]*len(c["arms"])+c["panel"])


def check(r, c):
    require(len(r["data"]) == c["pairs"] and len(r["panel"]) == c["panel"], "size")
    for member in r["panel"]:
        require(member["choice"] in range(15) and len(member["digest"]) == 64, "panel")
    for i, row in enumerate(r["data"]):
        k, arms = row["k"], row["a"]
        require(k == (6 if i < 8 else 9 if i < 16 else 5) and list(arms) == c["arms"], "allocation")
        for name, x in arms.items():
            require(len(x["n"]) == 15 and min(x["n"]) >= 0 and sum(x["n"]) == c["rounds"]
                    and len(x["path"]) == len(c["landmarks"]) and x["path"][-1][0] == x["n"][k]
                    and len(x["v"]) == 5 and all(math.isfinite(y) for y in x["v"])
                    and len(x["policy"]) == 15 and set(x["policy"]) <= set("0123")
                    and len(x["digest"]) == 64, "malformed record")
            if name in c["arms"][5:]:
                n = [p[0] for p in x["path"]]
                require(n[5]-1 == (180 if name in ("early", "earlyR", "flatE") else 40)
                        and n[8]-n[7] == (180 if name in ("late", "lateR", "flatL") else 40),
                        "schedule mismatch")
        for arm in ["late", "earlyR", "lateR", "flatE", "flatL"]:
            require(arms[arm]["n"] == arms["early"]["n"], "counts")
        for field in ["digest", "policy", "profit", "joint", "sales", "v"]:
            require(arms["flatE"][field] == arms["flatL"][field], "constant control")


def scores(r, k, panel, c):
    from .inference import menu_scores
    v = r["v"]
    tie = v[0] == v[1] or v[2] == v[3]
    result = dict(AA=int(v[1] > v[0] and v[3] > v[2]), RR=int(v[1] < v[0] and v[3] < v[2]),
                  tie=int(tie), visit1k=r["path"][4][0], visits=r["n"][k], repeat=r["repeated"],
                  returnRR=int(r["repeated"] and r["path"][0][1] == 0),
                  sustained=int(r["first"] != 0), relapse=r["again"],
                  trainingProfit=r["profit"]/8000, sales=r["sales"], joint=r["joint"],
                  **menu_scores(r["policy"], panel))
    for t, (n, status) in zip(c["landmarks"][:-1], r["path"][:-1], strict=True):
        result["AA"+str(t)] = int(status == 3)
        result["N"+str(t)] = n
    return result


def endpoints(record, c):
    from .inference import contrast
    panel = [m["choice"] for m in record["panel"]]
    out = {}
    for i, row in enumerate(record["data"]):
        k = row["k"]
        arms = {name: scores(data, k, panel, c) for name, data in row["a"].items()}
        for a, b in [("active", "blind"), ("active", "once"), ("active", "refusal"),
                     ("refusal", "blindR"), ("blind", "blindR"),
                     ("early", "base"), ("late", "base"), ("early", "late"),
                     ("earlyR", "lateR"), ("flatE", "flatL")]:
            contrast(arms, a+"-"+b, {a: 1, b: -1})
        contrast(arms, "feedbackXsale", {"active-blind": 1, "refusal-blindR": -1})
        contrast(arms, "timingXsale", {"early-late": 1, "earlyR-lateR": -1})
        groups = ("mixed", str(k)) if k in (6, 9) else ("5",)
        for group in groups:
            for arm, metrics in arms.items():
                for metric, x in metrics.items():
                    if group != "mixed" and metric not in ("AA", "RR", "visits", "visit1k", "panel", "worst"):
                        continue
                    cell = out.setdefault(f"{group}/{arm}/{metric}", [0., 0])
                    cell[0] += x
                    cell[1] += 1
    return out
