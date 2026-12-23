import csv
import gzip
import struct
import unittest
import xml.etree.ElementTree as ET
from base64 import b64decode
from pathlib import Path


from divide_rule.diagnostics import inspect
from divide_rule.explorer import encode, render
from divide_rule.game import OFFERS
from divide_rule.study import design, load_runs
from divide_rule.verify import historical


class ArchiveTest(unittest.TestCase):
    def test_all_conditions(self):
        cells = list(design())
        self.assertEqual(len(cells), 51)
        with Path("results/summary.csv").open() as stream:
            metrics = {(row["study"], row["regime"], int(row["percent"]), row["metric"]):
                       float(row["mean"]) for row in csv.DictReader(stream)}
        totals = {}
        for study, regime, percent, params in cells:
            key = study, regime, percent
            runs = load_runs(*key)
            self.assertEqual(len(runs), 300)
            for r in runs:
                self.assertEqual(sum(r["visits"]), params["rounds"])
                self.assertEqual(r["on"], int(all(r["joins"])))
                self.assertEqual(len(r["curve"]), 20)
                for role in ["a", "b", "other_a", "other_b"]:
                    self.assertEqual(len(r[role]), 15)
                    self.assertTrue(set(r[role]) <= {0, 1})
                self.assertTrue(all(k in range(len(OFFERS)) for k in r["choice"]))
            original = historical(runs, regime, percent)
            for name, rate in original["rejectionPercent"].items():
                self.assertAlmostEqual(metrics[(*key, name)], rate/100)
            self.assertAlmostEqual(metrics[(*key, "robust")], original["pairsRejectingAll"]/300)
            totals[study] = totals.get(study, 0) + len(runs)*params["rounds"]
        self.assertEqual(totals["replication"], 52_800_000)
        self.assertEqual(totals["parity"], 52_800_000)
        self.assertEqual(sum(totals.values()), 127_800_000)
        with gzip.open("results/groups.csv.gz", "rt") as stream:
            self.assertEqual(sum(1 for _ in csv.DictReader(stream)), 15300)

    def test_explorer(self):
        self.assertEqual(Path("results/explorer.html").read_text(), render())
        runs = load_runs("replication", "optional", 50)
        data = b64decode(encode(runs))
        for run, encoded in zip(runs, struct.iter_unpack("<BB17H", data), strict=True):
            votes, offers, a, b, *visits = encoded
            self.assertEqual([votes//2, votes%2], run["joins"])
            self.assertEqual([offers%16, offers//16], run["choice"])
            for mask, role in [(a, "a"), (b, "b")]:
                self.assertEqual([(mask>>k)&1 for k in range(15)], run[role])
            self.assertEqual(sum(visits), sum(run["visits_on"]) if run["on"]
                             else sum(run["visits"])-sum(run["visits_on"]))

    def test_post_protocol_diagnostics(self):
        runs = load_runs("replication", "required", 50)
        stats = inspect(runs)
        def reversal(run):
            return any(x < u and y < v and run["a"][i] and run["b"][i]
                       and not (run["a"][j] or run["b"][j])
                       for i, (x,y) in enumerate(OFFERS) for j, (u,v) in enumerate(OFFERS))
        self.assertEqual(stats["both_sign_lower_reject_higher"], sum(map(reversal, runs)))
        self.assertEqual(stats["own_sales"]+stats["unexploitable"]+stats["missed"], 300)
        self.assertLessEqual(stats["best_fixed_sales"], 300-stats["unexploitable"])

    def test_figure_exports(self):
        plates = list(Path("figures").glob("*.svg"))
        self.assertEqual(len(plates), 12)
        for svg in plates:
            root = ET.parse(svg).getroot()
            self.assertTrue(root.findtext("{*}desc"))
            self.assertTrue(svg.with_suffix(".pdf").read_bytes().startswith(b"%PDF-"))
