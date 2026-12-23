"""Prospective end-to-end checks. All learned fixtures use disjoint development streams."""

import csv
import gzip
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import numpy as np

from divide_rule.h3_analysis import analyze, bootstrap, decision, differences, summarize
from divide_rule.h3_run import MARKETS, checkpoint, iter_blocks, path_for, publish, run_jobs, seal
from divide_rule.h3_train import allocation_digest


class InferenceTest(unittest.TestCase):
    def test_prespecified_paired_resampling(self):
        x = np.arange(800)
        values = np.stack([(x%31-10)/64, x%9, 1-x%9], axis=1)
        rng = np.random.default_rng(8_000_000)
        # Direct indexing, without the frequency shortcut in the analysis.
        direct = np.concatenate([values[rng.integers(0, 800, size=(100, 800))].mean(1)
                                 for _ in range(200)])
        np.testing.assert_array_equal(bootstrap(values),
                                      np.quantile(direct, [.025, .975], axis=0, method="linear"))

    def test_decision_rule_and_interaction(self):
        for limits, expected in [((0, .1), "inconclusive"), ((-.1, 0), "inconclusive"),
                                 ((.01, .04), "support"), ((-.2, -.1), "harm")]:
            lo, hi = limits
            row = decision(dict(lo=lo, hi=hi, mean=(lo+hi)/2))
            self.assertEqual(row["verdict"], expected)
            self.assertEqual(row["small"], abs((lo+hi)/2) < .05)
        ds = [differences([dict(heldout=x) for x in group]) for group in
              [(0, .5, .25, .5), (.25, .25, .5, .25)]]
        self.assertEqual(ds[0]["interaction"]["heldout"], -.25)
        stats = summarize(ds, draws=50)
        self.assertEqual(stats[0]["mean"], .25)
        self.assertAlmostEqual(stats[0]["sd"], .5 / 2**.5)
        self.assertAlmostEqual(stats[0]["mcse"], .25)
        self.assertAlmostEqual(stats[0]["normal_hi"], .25+.25*1.95996398454)
        with self.assertRaises(ValueError):
            bootstrap(np.array([[1.], [np.nan]]))

    def test_interrupted_run_and_full_development_analysis(self):
        hashes = [allocation_digest(i, development=True) for i in range(2)]
        with tempfile.TemporaryDirectory() as name, redirect_stdout(io.StringIO()):
            base = Path(name)
            work, whole = base/"partial", base/"whole"
            checkpoint((work, 0, "development", hashes[0], True))
            first = path_for(work, 0)
            before = first.stat().st_mtime_ns
            with self.assertRaises(FileNotFoundError):
                seal(work, work, "development", hashes)
            self.assertFalse((work/"training-lock.json").exists())
            run_jobs(work, "development", hashes, 1, development=True)
            self.assertEqual(before, first.stat().st_mtime_ns)
            run_jobs(whole, "development", hashes, 2, development=True)
            for where in (whole, work):
                seal(where, where, "development", hashes)
            for f in ("training-lock.json", "policies.jsonl.gz"):
                self.assertEqual((whole/f).read_bytes(), (work/f).read_bytes())
            with self.assertRaises(ValueError):
                publish(first, b"conflict")
            with self.assertRaises(ValueError):
                run_jobs(work, "wrong", hashes, 1, development=True)
            with gzip.open(work/"policies.jsonl.gz") as f:
                record = analyze(map(json.loads, f), work, expected=2, draws=100)
            self.assertEqual(record["budget"]["total_markets"], 2*MARKETS)
            self.assertEqual(record["budget"]["heldout_matches"], 512)
            self.assertEqual(record["budget"]["full_menu"], 960)
            with (work/"blocks.csv").open() as f:
                blocks = list(csv.DictReader(f))
            self.assertEqual(len(blocks), 8)
            with gzip.open(work/"matches.jsonl.gz") as f:
                for block in map(json.loads, f):
                    for name, data in block["arms"].items():
                        row = blocks[4*block["block"]+"ABCD".index(name)]
                        self.assertEqual(float(row["heldout"]), np.mean(data["heldout"]))
            with self.assertRaises((FileNotFoundError, ValueError)):
                list(iter_blocks(work))  # never open a development run as H3
