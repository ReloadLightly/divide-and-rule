import copy
import json
import tempfile
import subprocess
import unittest
from pathlib import Path

import numpy as np

from lab import archive, audit, check_m4, inference, m4, reference
from divide_rule.game import OFFERS, payoffs

C = archive.config("m4")


def node(script):
    return json.loads(subprocess.check_output(["node", "-e", script], text=True))


class Mechanics(unittest.TestCase):
    def test_game_and_update(self):
        self.assertEqual(reference.MENU, list(OFFERS))
        rows = node("""
        const c=require('./lab/kernel.js');
        console.log(JSON.stringify(c.offers.map((pair,k)=>[0,1,2,3].map(code=>{
          const q=c.state(),a=code>>1,b=code%2;
          q.x[2*k+a]=5; q.y[2*k+b]=9;
          const p=c.trade(q,k,a,b);
          return [q.x[2*k+a],q.y[2*k+b],q.s[k],p];
        }))))""")
        for k, offer in enumerate(OFFERS):
            for code, row in enumerate(rows[k]):
                r, s, p = payoffs(offer, *divmod(code, 2), .5)
                self.assertEqual(reference.REWARDS[k][code], (r, p))
                self.assertEqual(row, [5+.08*(r-5), 9+.08*(s-9), .08*p, p])

    def test_original_and_keyed(self):
        info = node("""
        const c=require('./lab/kernel.js'),hash=require('./lab/worker.js');
        let {q,choice,policy}=c.original(400000120);
        const w=c.bank(400000137);
        console.log(JSON.stringify([{choice,policy,digest:hash(q)},
          w.buyers.map(t=>[t.at(8191),t.at(0),t.at(423)])]))""")
        self.assertEqual(info[0], reference.original(400000120))
        for i, triplet in enumerate(info[1]):
            series = reference.column(400000137+i, 8192)
            self.assertEqual(triplet, [series[-1], series[0], series[423]])

    def test_timing_control_and_counterexample(self):
        # First sale gives 58. One exploratory RR is enough to reverse both values.
        data = node("""
        const c=require('./lab/kernel.js'),q=c.state(); c.trade(q,6,1,1);
        const z=[.53,.31,.53].map(e=>{
          const r=c.clone(q), w=Array.from({length:60},(_,j)=>({at:()=>j%2?.71:.41}));
          const a=c.act(r.x,6,e,w,0),b=c.second(r.y,6,e,w,0);
          c.trade(r,6,a,b); return c.values(r,6);
        }); console.log(JSON.stringify([c.values(q,6),...z]))""")
        self.assertEqual(data[0], [0, 58, 0, 58, 40])
        self.assertEqual(data[1], data[3])
        self.assertEqual(data[1][:4], [80, 58, 80, 58])
        self.assertEqual([reference.preference(v) for v in data], [3, 0, 3, 0])

    def test_order_cloning_and_schedule(self):
        result = node("""
        const m=require('./lab/m4.js'),c=require('./configs/lab/m4.json'),h=require('./lab/worker.js');
        let a=m.pair(c,1,2,true,h),b=m.pair(c,1,2,true,h,[...c.arms].reverse());
        const z=m.setup(c,1,2,true),before=[h(z.sale),h(z.refusal)];
        m.run(z,'active');
        console.log(JSON.stringify([a,b,before,[h(z.sale),h(z.refusal)],
          Array.from(z.schedule.early),Array.from(z.schedule.late)]))""")
        self.assertEqual(result[0], result[1])
        self.assertEqual(result[2], result[3])
        expected = check_m4.paths(400000000+8192+512, 6)
        self.assertEqual(result[4:], [expected["early"], expected["late"]])
        self.assertEqual(sorted(result[4]), sorted(result[5]))
        check_m4.replay(result[0], 400000000+8192+512)

    def test_complete_development_block(self):
        with archive.pool(C, 1) as run:
            r = archive.decode(run(2, True), C, 2, True)
        independent = check_m4.verify(r, True)
        before = copy.deepcopy(r)
        actual = m4.endpoints(r, C)
        self.assertEqual(r, before)
        self.assertEqual(actual.keys(), independent.keys())
        for name in actual:
            np.testing.assert_allclose(actual[name], independent[name], atol=1e-9)
        # The independent panel is a reader-only input, affecting panel scores only.
        for x in r["panel"]:
            x["choice"] = 0
        altered = m4.endpoints(r, C)
        for name in actual:
            if "/panel" not in name:
                self.assertEqual(altered[name], actual[name])
        r["data"][0]["a"]["early"]["n"][5] += 1
        with self.assertRaises(ValueError):
            m4.check(r, C)


class Execution(unittest.TestCase):
    def test_resume_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            one, two = Path(tmp)/"one", Path(tmp)/"two"
            args = dict(development=True, count=2)
            archive.train(C, one, 1, limit=1, **args)
            saved = (one/"00000.gz").read_bytes()
            archive.train(C, one, 1, **args)
            archive.train(C, two, 2, **args)
            self.assertEqual((one/"00000.gz").read_bytes(), saved)
            for path in one.glob("*.gz"):
                self.assertEqual(path.read_bytes(), (two/path.name).read_bytes())
            with self.assertRaises(ValueError):
                archive.checkpoint(one, C, 0, False, "bad")
            (two/"00000.gz").write_bytes(saved[:-12])
            with self.assertRaises((ValueError, EOFError, OSError)):
                archive.train(C, two, 1, **args)
            with self.assertRaises(ValueError):
                archive.write(one/"00000.gz", b"different")
            self.assertEqual((one/"00000.gz").read_bytes(), saved)

    def test_statistics(self):
        c = dict(C, primary="x", blocks=4, draws=1000)
        x = np.array([[2., 0, 0], [1., 1, 0], [0., 0, 0], [-1., 0, 0]])
        d = np.array([[2., 0, 0], [2., 1, 0], [1., 0, 0], [4., 0, 0]])
        rows = list(inference.summarize(c, ["x", "y", "z"], x, d))
        idx = np.random.default_rng(C["bootstrap"]).integers(0, 4, size=(1000, 4))
        direct = x[idx, 0].sum(axis=1)/d[idx, 0].sum(axis=1)
        np.testing.assert_allclose([rows[0]["lo"], rows[0]["hi"]],
                                   np.quantile(direct, [1/120, 119/120]))
        self.assertEqual(rows[0]["mean"], 2/9)
        self.assertIsNone(rows[1]["lo"])
        self.assertIsNone(rows[2]["mean"])
        self.assertEqual(rows[2]["empty_draws"], 1000)
        table = {r["endpoint"]: {k: "" if v is None else str(v) for k, v in r.items()} for r in rows}
        audit.audit_samples(c, x, d, table)
        table["x"]["lo"] = "1"
        with self.assertRaises(ValueError):
            audit.audit_samples(c, x, d, table)
