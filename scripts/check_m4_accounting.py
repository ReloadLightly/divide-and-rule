"""Independent, direct enumeration of the exploratory decomposition and intervals."""
import csv
import gzip
import json
from pathlib import Path
import numpy as np

root = Path("results/lab/m4")
with (root/"accounting.csv").open() as f:
    saved = list(csv.DictReader(f))
assert len(saved) == 25
comparisons = ["active-blind", "active-once", "early-base", "early-late", "earlyR-lateR"]
totals = np.zeros((1000, 5, 5), dtype=int)
for file in sorted((root/"raw").glob("*.gz")):
    with gzip.open(file) as f:
        for record in map(json.loads, f):
            b = record["block"]
            for pair in record["data"]:
                for branch in pair["a"].values():
                    x, y, z, w = branch["v"][:4]
                    joint_refusals = branch["n"][pair["k"]]-branch["sales"]
                    if y < x and w < z:
                        assert joint_refusals > 0
                    if y > x and w > z:
                        assert branch["joint"] > 0
                if pair["k"] == 5:
                    continue
                for i, contrast in enumerate(comparisons):
                    x, y = (pair["a"][arm] for arm in contrast.split("-"))
                    for opponent in record["panel"]:
                        k = opponent["choice"]
                        change = int(x["policy"][k] == "0")-int(y["policy"][k] == "0")
                        totals[b, i, 0] += change
                        totals[b, i, 1 if k == pair["k"] else 2] += change
                    def state(arm):
                        a, c, d, e = arm["v"][:4]
                        return (int(c > a), int(e > d)) if a != c and d != e else None
                    totals[b, i, 3] += state(y) == (1, 1) and state(x) == (0, 0)
                    totals[b, i, 4] += state(x) == (1, 1) and state(y) == (0, 0)
assert np.array_equal(totals[:, :, 0], totals[:, :, 1]+totals[:, :, 2])
assert np.array_equal(totals[:, 3, 2], totals[:, 4, 2])
assert totals[:, 0, 3].sum()-totals[:, 0, 4].sum() == 3268
scale = np.array([128, 128, 128, 16, 16])
rng = np.random.default_rng(390000000)
samples = np.empty((20000, 25))
for i in range(0, 20000, 200):
    counts = np.stack([np.bincount(rng.integers(1000, size=1000), minlength=1000)
                       for _ in range(200)])
    samples[i:i+200] = counts.astype(float) @ totals.reshape(1000, 25) / 1000
lo, hi = np.percentile(samples, [2.5, 97.5], axis=0).reshape(2, 5, 5)/scale
mean = totals.mean(axis=0)/scale
for row in saved:
    i = comparisons.index(row["comparison"])
    j = ["panel", "same_offer", "other_offers", "AA_to_RR", "RR_to_AA"].index(row["metric"])
    expected = [float(row[x]) for x in ("mean", "lo", "hi")]
    np.testing.assert_allclose(expected, [mean[i,j], lo[i,j], hi[i,j]], atol=1e-12)
print("M4 post hoc panel decomposition, transition counts and all 25 intervals agree.")
print("Both joint experience implications hold on all 240,000 terminal focal states.")

# Bound from the two buyers' first post-sale decision at the maximum threshold.
# Node simulates the response on a fresh clone and knows nothing of final outcomes.
import subprocess
is_rr = np.array(json.loads(subprocess.check_output(["node", "-e", """
const {RNG,trade,state,act,second,eps,pref,values}=require('./lab/kernel.js');
const result=[];
for(let b=0;b<1000;b++) for(let i=0;i<16;i++){
  const k=i<8?6:9, q=state(), start=300000000+8192*b+256*i;
  trade(q,k,1,1);
  const w=[];
  for(let j=4*k;j<4*k+4;j++) w[j]={at:()=>new RNG(start+j).draw()};
  trade(q,k,act(q.x,k,eps(1),w,0),second(q.y,k,eps(1),w,0));
  result.push(pref(values(q,k))===0?1:0);
}
console.log(JSON.stringify(result));
"""]))).reshape(1000, 16)
signed = np.zeros_like(is_rr)
for file in sorted((root/"raw").glob("*.gz")):
    with gzip.open(file) as f:
        for record in map(json.loads, f):
            for i, pair in enumerate(record["data"][:16]):
                for treatment, sign in [("active", 1), ("blind", -1)]:
                    x, y, z, w, _ = pair["a"][treatment]["v"]
                    signed[record["block"], i] += sign*(y > x and w > z)
columns = [is_rr, signed*is_rr, signed*(1-is_rr), signed]
assert signed.sum() == -3268 and signed.shape == (1000, 16)
matrix = np.column_stack([col.sum(axis=1) for col in columns])
report = json.loads((root/"first_return.json").read_bytes())
rng = np.random.default_rng(390000000)
estimates = [np.bincount(rng.integers(1000, size=1000), minlength=1000) @ matrix
             for _ in range(20000)]
lims = np.percentile(estimates, [2.5, 97.5], axis=0)/16000
for j, col in enumerate(["envelope", "in", "out", "all"]):
    r = report[col]
    assert r["count"] == matrix[:, j].sum() and r["denominator"] == 16000
    np.testing.assert_allclose(lims[:, j], [r["lo"], r["hi"]], atol=1e-12)
print("M4 first-return bound, contributions and descriptive limits independently verified.")
