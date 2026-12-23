"""Exercise the independent reader only on synthetic and development blocks."""
import copy
import gzip
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts import check_m3b as audit


class IndependentReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        job = json.dumps(dict(block=0, dev=True, source="dev"))+"\n"
        cls.block = json.loads(subprocess.check_output(
            ["node", "divide_rule/m3b_engine.js"], text=True, input=job))

    def test_exact_independent_replay(self):
        row = audit.inspect_block(self.block, 0, "dev", dev=True, deep=True)
        self.assertEqual((row["eligible"], row["E"], row["C"], row["difference"]), (3, 2, 1, 1))
        with self.assertRaisesRegex(ValueError, "seeds"):
            audit.inspect_block(self.block, 0, "dev")

    def test_reject_invalid_record(self):
        for failure in ("schedule digest", "checkpoint", "constant", "focal independent replay"):
            with self.subTest(failure=failure):
                block = copy.deepcopy(self.block)
                pair = block["pairs"][0]
                if failure == "schedule digest":
                    pair["schedules"]["6"]["E"]["digest"] = "0"*64
                elif failure == "checkpoint":
                    pair["checkpoint"]["cursors"][1][1] += 1
                elif failure == "constant":
                    pair["forks"]["6"]["KL"]["qa"][0] += 1
                else:
                    track = pair["forks"]["6"]["C"]["track"]
                    track.update(first=4000 if not track["first"] else 0, reversed=0)
                with self.assertRaisesRegex(ValueError, failure):
                    audit.inspect_block(block, 0, "dev", dev=True, deep=True)

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"example.gz"
            data = gzip.compress(b"changed\n")
            path.write_bytes(data)
            line = audit.digest(b"original\n")
            with self.assertRaisesRegex(ValueError, "checkpoint 0"):
                audit.chunk((path, audit.digest(data), 0, [line], "dev", False))
            with self.assertRaisesRegex(ValueError, "example"):
                audit.chunk((path, "bad", 0, [line], "dev", False))

    def test_ratio_bootstrap(self):
        rows = [dict(eligible=1, E=1, C=0), dict(eligible=9, E=1, C=3)]*5
        report = audit.resample(rows)
        self.assertEqual(report["mean"], -.1)
        idx = np.random.default_rng(91_000_000).integers(10, size=(20000, 10))
        heavy = (idx % 2).sum(axis=1)
        quantiles = np.quantile((10-3*heavy)/(10+8*heavy), [.025, .975])
        np.testing.assert_array_equal(quantiles, [report["lo"], report["hi"]])
        rows[0] = dict(eligible=0, E=0, C=0)
        sparse = audit.resample(rows[:2])
        self.assertGreater(sparse["empty_draws"], 0)
        self.assertIsNone(sparse["lo"])
        self.assertIsNone(audit.resample([rows[0]]*2)["mean"])
