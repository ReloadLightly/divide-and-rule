"""M5 eligibility, assignment, chronological, state and output controls on dev data."""
import copy
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np

from lab import archive, check_m5, m5

C = archive.config("m5")


def node(script):
    header = """
const c=require('./lab/kernel.js'),m=require('./lab/m5.js'),
 hash=require('./lab/worker.js'),cfg=require('./configs/lab/m5.json'),
 z=m.setup(cfg,2,true);
"""
    return json.loads(subprocess.check_output(["node", "-e", header+script]))


class Feedback(unittest.TestCase):
    def test_windows(self):
        e = (.02+.58*(1-np.arange(8000)/8000))/2
        n = e@e
        starts = np.arange(8, 4000, 8)
        error = np.abs([np.sum(e[a:a+4000]**2)/n-.5 for a in starts])
        self.assertEqual(C["cuts"][1], starts[error.argmin()])
        self.assertEqual(C["cuts"][2], C["cuts"][1]+4000)
        self.assertLess(error.min(), .0007)

    def test_exact_switch_and_antidote(self):
        x = node("""
const u=m.empty(),fixed=(v)=>({at:()=>v});
z.cfg={...cfg,cuts:[0,2,4,6]};
for(let i=0;i<16;i++) z.buyers[i].buyers=Array.from({length:60},(_,j)=>fixed(
    j%2 ? (i<8?.2:.9) : .1));
for(let j=0;j<8;j++)z.sellers[j]=Array.from({length:16},(_,i)=>({
  at:t=>i===0 ? (t===0?.1:.95) : (i===1?.36:.99)}));
const rows=[true,false].map(credit=>{
  const a=m.fork(u);m.advance(z,a,"F",0,credit);
  return [a.offers[0][0],a.offers[0][1],a.actions[0][0],a.actions[8][0],a.sellers[0][5]];
});
console.log(JSON.stringify([rows,u.n[0][5],u.buyers[0].x[11]]))""")
        self.assertEqual(x[0][0][:4], [5, 5, 3, 0])
        self.assertEqual(x[0][1], [5, 0, 3, 0, 0])
        self.assertAlmostEqual(x[0][0][4], 52+.08*(650-52))
        self.assertEqual(x[1:], [0, 0])

    def test_irrelevance_of_uncredited_cohort(self):
        result = node("""
const a=m.population(z,"R",hash);
const rev=m.population(z,"R",hash,true);
const same=a.every((row,i)=>Object.keys(row).every(k=>JSON.stringify(row[k])===JSON.stringify(rev[i][k])));
for(let i=0;i<8;i++)z.buyers[i+8]=z.buyers[i];
const cloned=m.population(z,"R",hash);
console.log(JSON.stringify([same,
  a.slice(0,8).every((r,i)=>a[i].R111.digest===cloned[i].R111.digest),
  cloned.every(r=>Object.values(r).every(d=>JSON.stringify(d)===JSON.stringify(r.R000))),
  a[8].R000.digest!==cloned[8].R000.digest,
  a[0].R010.digest===m.single(m.setup(cfg,2,true),0,"R010",hash).digest]))
""")
        self.assertEqual(result, [True]*5)

    def test_complete_reconstruction(self):
        with archive.pool(C, 1) as run:
            r = archive.decode(run(1, True), C, 1, True)
        expected = check_m5.verify(r, True)
        before = copy.deepcopy(r)
        actual = m5.endpoints(r, C)
        self.assertEqual(before, r)
        self.assertEqual(actual.keys(), expected.keys())
        for key in actual:
            np.testing.assert_allclose(actual[key], expected[key], atol=1e-10)
        # Natural fixed vs rotating, own vs replay, reversing the M3 sign convention.
        def get(key):
            return actual[key][0]
        self.assertEqual(get("gap/full-none/panel"),
                         get("F/111/panel")-get("F/000/panel")-get("R/111/panel")+get("R/000/panel"))
        for prefix in ("F", "R", "gap"):
            for arm in ("mid-outer", "full-none", "joint"):
                name = f"{prefix}/{arm}/"
                self.assertEqual(get(name+"panel"), sum(get(name+s) for s in
                                                        ("panelMix", "panel650", "panelOther")))
        for p in r["panel"]:
            p["choice"] = 1
        modified = m5.endpoints(r, C)
        for key in actual:
            if "/panel" not in key:
                self.assertEqual(actual[key], modified[key])
        r["data"][0]["a"]["F111"]["offerDigest"] = "0"*64
        with self.assertRaisesRegex(ValueError, "exposure"):
            m5.check(r, C)
        r["data"][0]["a"]["F111"] = before["data"][0]["a"]["F111"]
        r["data"][0]["a"]["F111"]["path"][0]["profit"] += 1
        with self.assertRaisesRegex(ValueError, "anticipation"):
            m5.check(r, C)

    def test_pilot_recovery_and_worker_equivalence(self):
        with Path("configs/lab/m5.pilot.csv").open() as f:
            ledger = list(csv.DictReader(f))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            archive.train(C, path, 1, development=True, count=3, limit=1)
            archive.train(C, path, 2, development=True, count=3)
            for b in range(3):
                raw = archive.checkpoint(path, C, b, True, archive.dev_version(C))
                self.assertEqual(sha256(raw).hexdigest(), ledger[b]["raw_sha256"])
                x, n = m5.endpoints(json.loads(raw), C)[C["primary"]]
                self.assertEqual((x, n), (float(ledger[b]["numerator"]), int(ledger[b]["denominator"])))
            with self.assertRaises(ValueError):
                archive.checkpoint(path, C, 1, False, archive.dev_version(C))
