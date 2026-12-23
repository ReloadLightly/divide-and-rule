"""Release consistency checks in addition to the independent numerical audit."""

import csv
import gzip
import json
import unittest
import xml.etree.ElementTree as ET

from divide_rule.h3_explorer import render
from divide_rule.h3_run import ROOT, iter_blocks
from divide_rule.h3_manifest import MANIFEST, build


class ReleaseTest(unittest.TestCase):
    def test_h3_manifest_and_plates(self):
        manifest = json.loads(MANIFEST.read_text())
        self.assertEqual(build(manifest["training_commit"]), manifest)
        svgs = [p for p in manifest["sha256"] if p.endswith(".svg")]
        self.assertEqual(len(svgs), 12)
        for path in svgs:
            self.assertTrue(ET.parse(path).getroot().findtext("{*}desc"))

    def test_policy_and_tournament_alignment(self):
        counts = [0, 0, 0]
        with gzip.open(ROOT/"matches.jsonl.gz", "rt") as matches, \
                gzip.open(ROOT/"pairs.csv.gz", "rt") as pairs:
            rows = csv.DictReader(pairs)
            for block, line in zip(iter_blocks(), matches, strict=True):
                detail = json.loads(line)
                self.assertEqual(block["block"], detail["block"])
                self.assertEqual(block["arms"]["H"]["choices"], detail["panel"])
                for label in "ABCD":
                    arm = block["arms"][label]
                    data = detail["arms"][label]
                    for i in range(8):
                        row = next(rows)
                        self.assertEqual((int(row["block"]), row["arm"], int(row["pair"])),
                                         (block["block"], label, i))
                        menu = [2*a+b for a,b in zip(arm["a"][i], arm["b"][i])]
                        self.assertEqual(data["menu"][i], menu)
                        counts[0] += len(menu)
                        for j, (test, panel) in enumerate(
                                [("heldout", detail["panel"]), ("training", arm["choices"])], 1):
                            rr = [int(menu[k] == 0) for k in panel]
                            self.assertEqual(data[test][i], rr)
                            self.assertEqual(float(row[test]), sum(rr)/8)
                            counts[j] += len(rr)
                        for window, field in [("all", "visits"), ("recent", "recent")]:
                            obs = arm[field][i]
                            exposure = data["exposure"][window]
                            self.assertEqual(obs, exposure["counts"][i])
                            self.assertEqual([n/sum(obs) for n in obs], exposure["frequencies"][i])
            self.assertIsNone(next(rows, None))
        self.assertEqual(counts, [384000, 204800, 204800])

    def test_viewer_embeds_the_sealed_policies(self):
        self.assertEqual(render(), (ROOT/"explorer.html").read_text())
