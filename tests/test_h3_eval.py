"""Synthetic fixtures only. No training containers or study outcomes required."""

import copy
import json
import math
import random
import unittest

import numpy as np

from divide_rule.game import OFFERS, payoffs
from divide_rule.h3_eval import ARMS, evaluate
from divide_rule.theory import is_equilibrium, matrix, supplier_br


def fixture():
    arms = {}
    for name in ARMS:
        fixed = name in "AC"
        arms[name] = {
            "a": [[0]*15 for _ in range(8)], "b": [[0]*15 for _ in range(8)],
            "choices": [3]*4 + [12]*4,
            "last": list(range(8)) if fixed else list(reversed(range(8))),
            "visits": [[6000, 2000]+[0]*13 for _ in range(8)],
            "recent": [[400, 400]+[0]*13 for _ in range(8)],
            "encounters": [[8000*int(i == j) if fixed else 1000
                            for j in range(8)] for i in range(8)],
        }
    # Count identities with identical policies separately in the panel.
    arms["H"] = {"choices": [3]*7+[12]}
    return {"arms": arms, "block": -1}


class FrozenEvaluationTest(unittest.TestCase):
    def test_duplicates_assignments_and_no_updates(self):
        block = fixture()
        for name in ARMS:
            block["arms"][name]["a"][0][3] = 1
        prior = copy.deepcopy(block)
        means, pairs, detail = evaluate(block)
        self.assertEqual(block, prior)
        self.assertEqual((means, pairs, detail), evaluate(block))
        json.dumps((means, pairs, detail), allow_nan=False)
        self.assertEqual(len(pairs), 32)
        self.assertEqual(means[0]["heldout"], 57/64)
        self.assertEqual(means[0]["robust"], 7/8)
        self.assertEqual(means[0]["split_both"], 7/8)
        self.assertEqual(means[0]["targeted"], 15/16)
        self.assertEqual(pairs[0]["heldout"], 1/8)
        self.assertEqual(pairs[0]["heldout_single"], 7/8)
        self.assertEqual(pairs[0]["heldout_profit"], 1850*7/8)
        self.assertEqual(pairs[0]["training"], 1/2)
        self.assertEqual(pairs[0]["final"], 0)
        self.assertEqual(pairs[0]["original"], 0)
        self.assertEqual(pairs[8]["final"], 1)
        self.assertEqual(pairs[8]["final_miss"], 1)
        self.assertNotIn("original", pairs[8])
        self.assertEqual(pairs[0]["br_profit"], 1850)
        self.assertEqual(pairs[0]["min_buyers"], 100)
        self.assertEqual(pairs[0]["non_ne"], 1/15)
        self.assertEqual(pairs[0]["holes"], 1)
        self.assertEqual(pairs[0]["br_A"], 50)
        self.assertEqual(pairs[0]["br_B"], 50)
        self.assertEqual(detail["arms"]["A"]["heldout"][0], [0]*7+[1])
        self.assertEqual(detail["arms"]["A"]["menu"][0][3], 2)

    def test_diversity_windows(self):
        means, pairs, detail = evaluate(fixture())
        self.assertEqual([m["identities"] for m in means], [1, 8, 1, 8])
        self.assertEqual([m["frozen_distinct"] for m in means], [1, 2, 1, 2])
        self.assertEqual([m["population_distinct"] for m in means], [2]*4)
        h = -.75*math.log(.75)-.25*math.log(.25)
        for row in pairs:
            self.assertAlmostEqual(row["all_effective"], math.exp(h))
            self.assertEqual(row["all_hhi"], .625)
            self.assertEqual(row["all_top"], .75)
            self.assertAlmostEqual(row["recent_entropy"], math.log(2))
            self.assertAlmostEqual(row["recent_effective"], 2)
        data = detail["arms"]["A"]["exposure"]
        self.assertEqual(data["all"]["pooled_counts"][:2], [48000, 16000])
        self.assertEqual(data["recent"]["frequencies"][0][:2], [.5, .5])
        self.assertEqual(data["frozen"]["pooled"]["distinct"], 2)
        self.assertEqual(data["population"]["pooled_counts"][3], 4)

    def test_random_policies_independent_payoff_and_equilibrium_checks(self):
        rng = random.Random(12_000_001)
        block = fixture()
        for arm in block["arms"].values():
            arm["choices"] = [rng.randrange(15) for _ in range(8)]
            for role in ("a", "b"):
                arm[role] = [[rng.randrange(2) for _ in OFFERS] for _ in range(8)]
        means, pairs, detail = evaluate(block)
        for role, metric in zip(ARMS, means):
            arm = block["arms"][role]
            panel = block["arms"]["H"]["choices"]
            extra = detail["arms"][role]
            self.assertEqual(metric["heldout"], extra["heldout_dot"])
            self.assertEqual(metric["heldout"], np.mean(extra["heldout"]))
            self.assertEqual(metric["training"], np.mean(extra["training"]))
            for row in (r for r in pairs if r["arm"] == role):
                i = row["pair"]
                ab = list(zip(arm["a"][i], arm["b"][i]))
                outcomes = [payoffs(xy, *actions, .5) for xy, actions in zip(OFFERS, ab)]
                violations = sum(not is_equilibrium(matrix(xy, .5), actions)
                                 for xy, actions in zip(OFFERS, ab))
                self.assertEqual(row["non_ne"], violations/15)
                self.assertEqual(row["br_profit"], max(v[2] for v in outcomes))
                self.assertEqual(extra["br"][i], supplier_br(ab)[0])
                self.assertEqual(row["min_buyers"], min(x+y for x,y,_ in outcomes))
                for test, ids in (("heldout", panel), ("training", arm["choices"]),
                                  ("uniform", range(15)), ("targeted", [3, 12])):
                    for j, suffix in enumerate(("_A", "_B", "_profit")):
                        self.assertEqual(row[test+suffix], np.mean([outcomes[k][j] for k in ids]))
                    self.assertAlmostEqual(row[test]+row[test+"_single"]+row[test+"_both"], 1)
                    self.assertAlmostEqual(row[test+"_buyers"]+row[test+"_profit"],
                                           1950+50*row[test])

    def test_invalid_input_stops_evaluation(self):
        for field, broken in (("choices", [1]*7), ("last", [0]*8),
                              ("a", [[2]*15]*8), ("recent", [[5000]*15]*8),
                              ("visits", [[np.nan]*15]*8), ("encounters", [[0]*8]*8)):
            block = fixture()
            block["arms"]["A"][field] = broken
            with self.subTest(field=field), self.assertRaises(ValueError):
                evaluate(block)
