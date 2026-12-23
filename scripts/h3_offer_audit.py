"""Retrospective H3 extension. Reconcile policies and tournaments with integer ledgers."""
import csv
import gzip
import json
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path

ROOT = Path("results/h3")
OUT = Path("results/h3-retrospective/offers.csv")
MENU = tuple(xy for xy in product((100, 650, 800, 1100), repeat=2) if sum(xy) <= 1950)


def require(ok):
    if not ok:
        raise ValueError("H3 audit inconsistency")


def reconstruct():
    rows = [Counter() for _ in MENU]
    with gzip.open(ROOT/"policies.jsonl.gz") as policies, gzip.open(ROOT/"matches.jsonl.gz") as matches:
        for b, p, m in zip(range(800), map(json.loads, policies), map(json.loads, matches), strict=True):
            panel = p["arms"]["H"]["choices"]
            require(b == p["block"] == m["block"] and m["panel"] == panel)
            for arm in "AB":
                policy, results = p["arms"][arm], m["arms"][arm]
                for i in range(8):
                    codes = [2*a+c for a,c in zip(policy["a"][i], policy["b"][i], strict=True)]
                    require(codes == results["menu"][i])
                    require([int(codes[k] == 0) for k in panel] == results["heldout"][i])
                    for weight, indices in (("heldout", panel), ("uniform", range(15))):
                        for k in indices:
                            x, y = MENU[k]
                            a, c = divmod(codes[k], 2)
                            fields = dict(rr=int(a+c == 0), single=int(a+c == 1),
                                          both=int(a+c == 2), profit=1950-a*x-c*y if a+c else 0)
                            for key, value in fields.items():
                                rows[k][f"{weight}_{arm}_{key}"] += value
    with (ROOT/"contrasts.csv").open() as src:
        standard = [r for r in csv.DictReader(src) if r["comparison"] == "standard"]
    require(len(standard) == 800)
    output = []
    for k, row in enumerate(rows):
        x,y = MENU[k]
        out = dict(offer=k, x=x, y=y)
        for weight, n in (("heldout", 51200), ("uniform", 96000)):
            for arm in "AB":
                times = sum(row[f"{weight}_{arm}_{v}"] for v in ("rr","single","both"))
                require(out.setdefault(weight+"_presentations", times) == times)
            for v in ("rr","profit"):
                delta = row[f"{weight}_B_{v}"] - row[f"{weight}_A_{v}"]
                out[f"{weight}_{v}_delta"] = delta
                out[f"{weight}_{v}_contribution"] = delta / n
        output.append(out | dict(row))
    for weight, n in (("heldout", 51200), ("uniform", 96000)):
        require(sum(r[weight+"_presentations"] for r in output) == n)
        for v in ("rr","profit"):
            key = weight if v == "rr" else weight+"_profit"
            # Recover each block's integer numerator before summing rounded CSV floats.
            recovered = [float(r[key])*(n//800) for r in standard]
            require(all(abs(z-round(z)) < 1e-8 for z in recovered))
            expected = sum(map(round, recovered))
            total = sum(r[f"{weight}_{v}_delta"] for r in output)
            require(total == expected)
            print(key, total, "/", n, "=", float(Fraction(total,n)))
    return output


def main():
    rows = reconstruct()
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
