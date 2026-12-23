"""Recount the M3 contrasts in integer cells. No training or project imports."""
import csv
import gzip
import json
from pathlib import Path

root = Path("results/m3")
counts = dict.fromkeys("ABCD", 0)
offer = {k: dict.fromkeys("ABCD", 0) for k in range(15)}
joint = {k: dict.fromkeys("ABCD", 0) for k in range(15)}
with gzip.open(root/"matches.jsonl.gz") as file:
    for b, row in enumerate(map(json.loads, file)):
        assert row["block"] == b and len(row["panel"]) == 8
        for arm, data in row["arms"].items():
            for policy, cells in zip(data["menu"], data["heldout"], strict=True):
                assert cells == [int(policy[k] == 0) for k in row["panel"]]
                for k in row["panel"]:
                    offer[k][arm] += policy[k] == 0
                for k, state in enumerate(policy):
                    joint[k][arm] += state == 3
                counts[arm] += sum(cells)
assert b == 799


def contrasts(c):
    a, b, d1, d2 = (c[x] for x in "ABCD")
    return dict(live=b-a, replay=d2-d1, fixed=a-d1, rotating=b-d2, feedback=b-a-d2+d1)


with (root/"summary.csv").open() as file:
    reported = {r["comparison"]: float(r["mean"]) for r in csv.DictReader(file)
                if r["metric"] == "heldout"}
for label, n in (counts | contrasts(counts)).items():
    assert abs(reported[label]-n/51200) < 1e-12
    print(label, n, n/512, "pp")
with (root/"offers.csv").open() as file:
    for r in csv.DictReader(file):
        for x, field in [(offer, "heldout_rr"), (joint, "menu_both")]:
            c = x[int(r["offer"])]
            assert (c | contrasts(c))[r["comparison"]] == int(r[field])
for k in (5, 6, 9):
    print(k, "joint signatures", joint[k], "panel refusals", contrasts(offer[k]))
