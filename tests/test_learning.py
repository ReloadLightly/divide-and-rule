import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from divide_rule.learning import binary, mulberry32, supplier, train, update
from divide_rule.study import archive, batch, checked, design, execute, specification
from divide_rule.verify import historical, verify


class LearningTest(unittest.TestCase):
    def test_updates_and_ties(self):
        values = [0., 0.]
        update(values, 1, 1000, .08)
        update(values, 1, 100, .08)
        self.assertEqual(values, [0, 81.6])
        draws = iter([.9, .51, .8])
        self.assertEqual(binary([0, 0], 0, 0, draws.__next__), 0)
        self.assertEqual(binary(values, 0, 0, draws.__next__), 1)
        self.assertEqual(supplier([0.]*15, 0, lambda: 0.), 14)
        self.assertEqual(supplier([0.]*15, 0, lambda: .99), 0)

    def test_mc_and_q(self):
        def learn(mode, method, rounds=1):
            return train(42, mode, 50, rng="python", rounds=rounds, method=method, return_values=True)
        self.assertEqual(learn("required", "q", 500), learn("required", "mc", 500))
        a, b, s = learn("optional", "q")["values"]
        aa, bb, ss = learn("optional", "mc")["values"]
        self.assertEqual(a[:2] + b[:2], [0]*4)  # bootstraps from untrained state
        self.assertEqual((a[2:], b[2:], s), (aa[2:], bb[2:], ss))
        for buyer in (aa, bb):
            self.assertEqual(sum(buyer[:2]), sum(buyer[2:]))
        self.assertGreater(sum(aa[:2] + bb[:2]), 0)

    def test_python_replay_and_flags(self):
        args = dict(seed=100015, regime="optional", percent=0, rounds=400, rng="python")
        run = train(**args)
        self.assertEqual(run, train(**args))
        self.assertEqual(run["on"], int(all(run["joins"])))
        self.assertEqual(sum(run["visits"]), 400)
        self.assertLess(sum(run["visits_on"]), 400)
        self.assertEqual(train(1, "none", 0, rounds=5)["on"], 0)
        self.assertEqual(train(1, "required", 0, rounds=5)["on"], 1)

    def test_exact_javascript_tables_and_rng(self):
        # Instrument a transient in-memory copy. Production JS remains untouched.
        js = Path("reference/divide-and-rule.mjs").read_text().split("function study(")[0]
        js = js.replace("return {on, choice, resist};",
                        "return {on, choice, resist, values:[[...A],[...B],[...S]]};")
        js += """
        const draw = generator(7);
        console.log(JSON.stringify(Array.from({length: 1000}, draw)));
        for (const optional of [false,true]) for (let p=0;p<=50;p+=5)
          for (const seed of [1,300]) console.log(JSON.stringify(train(seed,p/100,optional)));
        """
        for count in (3, 127):
            lines = iter(subprocess.check_output(
                ["node", "--input-type=module", "-e", js], text=True,
                env={**os.environ, "ROUNDS":str(count), "GAIN":"0.08", "SEEDS":"2"}).splitlines())
            rng = mulberry32(7)
            self.assertEqual(json.loads(next(lines)), [rng() for _ in range(1000)])
            for regime in ("required", "optional"):
                for p in range(0, 51, 5):
                    for seed in (1, 300):
                        js_run = json.loads(next(lines))
                        py = train(seed, regime, p, rounds=count, return_values=True)
                        a, b, s = py["values"]
                        self.assertEqual(js_run["values"], [a, b, s[0]+s[1]])
                        self.assertEqual((js_run["on"], js_run["choice"]), (py["on"], py["choice"]))
                        self.assertEqual(js_run["resist"], [int(x+y == 0) for x,y in zip(py["a"],py["b"])])

    def test_js_aggregates(self):
        js = json.loads(subprocess.check_output(
            ["node", "reference/divide-and-rule.mjs", "--json"],
            env={**os.environ, "SEEDS":"5", "ROUNDS":"89", "GAIN":"0.08"}))
        for row in js["results"]:
            r, p = row["pact"], row["sharePercent"]
            self.assertEqual(row, historical([train(i,r,p,rounds=89) for i in range(1,6)], r, p))

    def test_archived_full_design(self):
        verify()

    def test_resume_after_interruption(self):
        study, r, p, defaults = next(design())
        params = dict(defaults, groups=5, rounds=91)
        cells = [(study, r, p, params)]
        meta, seeds = specification(*cells[0])
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            target = archive(study, r, p, root)
            part = target.parent/".batches"/f"{target.stem}-0.gz"
            batch((part, meta, seeds[:2]))
            execute(cells, root, workers=1, size=2)
            self.assertEqual(checked(target, meta, seeds), [train(i,r,p,rounds=91) for i in seeds])
            execute(cells, root, workers=1, size=2)
            execute(cells, root/"new", workers=2, size=3)
            self.assertEqual(target.read_bytes(), archive(study, r, p, root/"new").read_bytes())
            with self.assertRaises(ValueError):
                checked(target, meta, reversed(seeds))
            with self.assertRaises(ValueError):
                execute([(study,r,p,dict(params,gain=.25))], root)
