"""Check that the reader tools, figures and illustration rows describe the release."""
import csv
import gzip
import json
import unittest
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from divide_rule.m3_explorer import render
from divide_rule.m3_manifest import FIGURES, MANIFEST, build
from divide_rule.m3_report import build as manuscript
from divide_rule.m3_run import ROOT, iter_blocks


class Release(unittest.TestCase):
    def test_inventory_and_tables(self):
        self.assertEqual(json.loads(MANIFEST.read_text()), build())
        self.assertEqual(manuscript(),Path("docs/m3_report.md").read_text())
        for name in FIGURES:
            stem = Path("figures/m3")/name
            self.assertTrue(ET.parse(stem.with_suffix(".svg")).getroot().findtext("{*}desc"))
            self.assertTrue(stem.with_suffix(".pdf").read_bytes().startswith(b"%PDF"))

    def test_offline_data_and_cases(self):
        with (ROOT/"cases.csv").open() as f:
            cases = list(csv.DictReader(f))
        blocks = {int(c["block"]) for c in cases}
        tapes = {}
        def records():
            for record,tape in iter_blocks():
                if record["block"] in blocks:
                    tapes[record["block"]] = tape
                yield record
        self.assertEqual(render(records(), cases), (ROOT/"explorer.html").read_text())
        rounds = defaultdict(list)
        with gzip.open(ROOT/"case_visits.csv.gz","rt") as f:
            for r in csv.DictReader(f):
                rounds[r["case"],r["arm"]].append(int(r["round"]))
        for c in cases:
            start = 64000 if c["arm"] in "BD" else 0
            seq = tapes[int(c["block"])][start+int(c["pair"]):start+64000:8]
            actual = rounds[c["case"],c["arm"]]
            self.assertEqual(actual,[t+1 for t,k in enumerate(seq) if k==int(c["offer"])])
            self.assertEqual(len(actual),int(c["visits"]))
