"""Structural controls and the predeclared M5 estimands."""
from .archive import require
from .inference import menu_scores, contrast

MASKS = tuple(f"{i:03b}" for i in range(8))
EFFECTS = {
    "mid-outer": {"010": 1, "101": -1},
    "full-none": {"111": 1, "000": -1},
    "mid-alone": {"010": 1, "000": -1},
    "mid-added": {"111": 1, "101": -1},
    "outer-alone": {"101": 1, "000": -1},
    "outer-added": {"111": 1, "010": -1},
    "joint": {"111": 1, "101": -1, "010": -1, "000": 1},
    "early-alone": {"100": 1, "000": -1},
    "late-alone": {"001": 1, "000": -1},
    "early-added": {"111": 1, "011": -1},
    "late-added": {"111": 1, "110": -1},
    "mid-after-early": {"110": 1, "100": -1},
    "mid-before-late": {"011": 1, "001": -1},
}
MIX = (6, 9)


def markets(c):
    return c["rounds"]*(c["pairs"]*len(c["arms"])+c["panel"])


def check(r, c):
    require(len(r["data"]) == 16 and len(r["rotation"]) == 64 and len(r["panel"]) == 8, "size")
    require(all(x["choice"] in range(15) and len(x["digest"]) == 64 for x in r["panel"]), "panel")
    for i, row in enumerate(r["data"]):
        require(row["k"] == (6 if i % 8 < 4 else 9) and list(row["a"]) == c["arms"], "arms")
        for name, item in row["a"].items():
            other_name = name[0]+name[1:].translate(str.maketrans("10", "01"))
            other = r["data"][i ^ 8]["a"][other_name]
            require(item["offerDigest"] == other["offerDigest"] and item["n"] == other["n"]
                    and item["seller"] == other["seller"] and item["choice"] == other["choice"],
                    "paired exposure or supplier")
            require(item["seller"] in range(8) and (name[0] == "R" or item["seller"] == i % 8)
                    and len(item["policy"]) == 15 and set(item["policy"]) <= set("0123")
                    and len(item["path"]) == 3 and sum(item["n"]) == 8000, "state")
            totals = [0]*15
            for t, period in enumerate(item["path"]):
                a, b = c["cuts"][t:t+2]
                counts = period["counts"]
                require(len(counts) == 15 and min(counts) >= 0 and sum(counts) == b-a
                        and other["path"][t]["counts"] == counts and 0 <= period["rr"] <= b-a
                        and len(period["pref"]) == 15 and set(period["pref"]) <= set("01234"), "epoch")
                totals = [x+y for x, y in zip(totals, counts)]
                prefix = name[:t+2].ljust(4, "0")
                require(period == row["a"][prefix]["path"][t], "anticipation")
            require(totals == item["n"] and all(a == "4" or a == b for a, b in
                    zip(item["path"][-1]["pref"], item["policy"])), "terminal")


def measures(item, panel):
    policy = item["policy"]
    out = menu_scores(policy, panel)
    out["panelMix"] = sum(k in MIX and policy[k] == "0" for k in panel)/8
    out["panel650"] = sum(k == 5 and policy[k] == "0" for k in panel)/8
    out["panelOther"] = out["panel"]-out["panelMix"]-out["panel650"]
    out["AA650"] = int(item["path"][-1]["pref"][5] == "3")
    out["training"] = sum(stage["profit"] for stage in item["path"])/8000
    out["realizedRR"] = sum(stage["rr"] for stage in item["path"])/8000
    for j, stage in enumerate(item["path"]):
        end = stage["pref"]
        suffix = str(j+1)
        out["mixAA"+suffix] = sum(end[k] == "3" for k in MIX)/2
        out["strictRR"+suffix] = end.count("0")/15
        out["strictAA"+suffix] = end.count("3")/15
        if j:
            before = item["path"][j-1]["pref"]
            n = stage["counts"]
            out["practice"+suffix] = sum(v for v, s in zip(n, before) if s == "3")/sum(n)
            out["escape"+suffix] = sum(a == "3" and b == "0" for a, b in zip(before, end))/15
            out["relapse"+suffix] = sum(a == "0" and b == "3" for a, b in zip(before, end))/15
            out["mixEscape"+suffix] = sum(before[k] == "3" and end[k] == "0" for k in MIX)/2
    return out


def endpoints(r, c):
    panel = [m["choice"] for m in r["panel"]]
    result = {}
    for pair in r["data"]:
        table = {g: {m: measures(pair["a"][g+m], panel) for m in MASKS} for g in ("F", "R")}
        table["gap"] = {m: {k: x-table["R"][m][k] for k, x in table["F"][m].items()} for m in MASKS}
        for group, levels in table.items():
            for key, weights in EFFECTS.items():
                contrast(levels, key, weights)
            for arm, record in levels.items():
                for m, v in record.items():
                    sums = result.setdefault(group+"/"+arm+"/"+m, [0., 0])
                    sums[0] += v
                    sums[1] += 1
    return result
