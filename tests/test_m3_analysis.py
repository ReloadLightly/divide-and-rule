"""Synthetic M3 fixtures, including off-equilibrium actions and repeated test offers."""

import csv
import gzip
import hashlib
import json
import random
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

from divide_rule.game import OFFERS, payoffs
from divide_rule.m3_analysis import analyze, bootstrap, contrasts, decision
from divide_rule.m3_eval import ARMS, M, N, T, evaluate
from divide_rule.theory import is_equilibrium, matrix, supplier_br


def fixture(b=0):
    tape = bytes([3, 12]*4 + [12, 3]*4)*(T//2)
    arms = {}
    for label in ARMS:
        visits = [[(T//2)*int(k in (3, 12)) for k in range(M)] for i in range(N)]
        arms[label] = dict(a=[[0]*M for _ in range(N)], b=[[0]*M for _ in range(N)],
                           qa=[[0.]*30 for _ in range(N)], qb=[[0.]*30 for _ in range(N)],
                           visits=visits, decisions=[[T]*N]*(2 if label in "CD" else 3),
                           history_sha256=hashlib.sha256(tape).hexdigest())
    arms["H"] = dict(choices=[3]*7+[12], decisions=[[T]*N]*3)
    return dict(arms=arms, block=b), tape*2


class EvaluationTest(unittest.TestCase):
    def test_measurement_and_no_updates(self):
        data, tapes = fixture()
        arm = data["arms"]["B"]
        arm["a"][0][3] = 1
        arm["qa"][0][6:8] = [5., 20.]
        arm["qb"][0][6:8] = [14., 3.]
        arm["a"][1][12] = arm["b"][1][12] = 1
        before = deepcopy(data)
        means, pairs, totals, detail = evaluate(data, tapes)
        self.assertEqual(data, before)
        self.assertEqual(means["B"]["heldout"], 56/64)
        self.assertAlmostEqual(means["B"]["uniform"], 118/120)
        self.assertEqual(means["B"]["inferior"], 1/120)
        self.assertEqual(means["B"]["non_ne"], 1/120)
        self.assertEqual(means["B"]["robust"], 6/8)
        self.assertEqual(means["B"]["split_both"], 6/8)
        self.assertEqual(means["B"]["targeted"], 14/16)
        self.assertEqual(means["B"]["heldout_single"], 7/64)
        self.assertEqual(means["B"]["heldout_both"], 1/64)
        self.assertEqual(means["B"]["qdiff_A"], 15/120)
        self.assertEqual(means["B"]["qdiff_B"], -11/120)
        self.assertEqual(pairs[8]["heldout"], 1/8)
        self.assertEqual(pairs[8]["min_buyers"], 100)
        self.assertEqual(pairs[8]["br_A"], 50)
        self.assertEqual(pairs[8]["br_profit"], 1850)
        self.assertEqual(pairs[9]["br_profit"], 750)
        self.assertEqual(detail["arms"]["B"]["heldout"][0], [0]*7+[1])
        self.assertEqual(detail["arms"]["B"]["menu"][1][12], 3)
        self.assertEqual(list(totals["B"][3]), [56, 49, 7, 0, 12950, 7, 1, 0, 1850, 15, -11])

    def test_random_exact_menu(self):
        data, tapes = fixture()
        rng = random.Random(32_500_000)
        for label in ARMS:
            for role in "ab":
                data["arms"][label][role] = [[rng.randrange(2) for _ in OFFERS] for _ in range(N)]
        panel = data["arms"]["H"]["choices"] = [rng.randrange(M) for _ in range(N)]
        means, pairs, totals, detail = evaluate(data, tapes)
        for row in pairs:
            arm, i = row["arm"], row["pair"]
            actions = list(zip(data["arms"][arm]["a"][i], data["arms"][arm]["b"][i]))
            table = [payoffs(xy, *ab, .5) for xy, ab in zip(OFFERS, actions)]
            failures = sum(not is_equilibrium(matrix(xy, .5), ab) for xy, ab in zip(OFFERS, actions))
            self.assertEqual(row["non_ne"], failures/M)
            self.assertEqual(detail["arms"][arm]["br"][i], supplier_br(actions)[0])
            self.assertEqual(row["min_buyers"], min(x+y for x, y, _ in table))
            for name, ix in [("heldout", panel), ("uniform", range(M)), ("targeted", [3, 12])]:
                self.assertEqual(row[name], sum(not any(actions[j]) for j in ix)/len(ix))
                for k, suffix in enumerate(("_A", "_B", "_profit")):
                    self.assertEqual(row[name+suffix], sum(table[j][k] for j in ix)/len(ix))
        for label in ARMS:
            self.assertEqual(means[label]["heldout"], detail["arms"][label]["heldout_dot"])
            self.assertEqual(means[label]["heldout_profit"], totals[label][:, 4].sum()/64)

    def test_mismatched_q_and_tapes(self):
        data, tapes = fixture()
        # Swap full rounds with the same marginal offer counts across the tape.
        changed = bytearray(tapes)
        changed[N:2*N], changed[:N] = changed[:N], changed[N:2*N]
        for bad in (tapes[1:], bytes(changed), bytes([255])+tapes[1:]):
            with self.assertRaises(ValueError):
                evaluate(data, bad)
        for key, val in (("qa", [[0., 1.]*M]*N), ("qb", [[float("nan")]*30]*N),
                         ("b", [[2]*M]*N), ("visits", [[T]*M]*N)):
            broken = deepcopy(data)
            broken["arms"]["D"][key] = val
            with self.assertRaises(ValueError):
                evaluate(broken, tapes)


class MatchedTest(unittest.TestCase):
    def test_primary_sign_and_boundaries(self):
        self.assertEqual(contrasts(.5, .25, .625, .5), (-.25, -.125, -.125, -.25, -.125))
        self.assertEqual(contrasts(0, 1, 1, 0)[-1], 2)
        for lo, hi, expected in [(-.08, -.03, "support"), (.01, .09, "opposite"),
                                 (0, .01, "inconclusive"), (-.01, 0, "inconclusive"),
                                 (-.04, .05, "inconclusive")]:
            self.assertEqual(decision(lo, hi), expected)

    def test_prespecified_bootstrap(self):
        ids = np.arange(800)
        x = np.column_stack((ids%15, (ids%7-4)/64, (ids%31-13)/64))
        rng = np.random.default_rng(31_000_000)
        direct = np.concatenate([x[rng.integers(0, 800, size=(100, 800))].mean(1)
                                 for _ in range(200)])
        np.testing.assert_array_equal(bootstrap(x),
                                      np.percentile(direct, [2.5, 97.5], axis=0, method="linear"))
        wide = np.tile(x, 65)  # force a second memory-bounded chunk
        limits = bootstrap(wide, draws=100, batch=33)
        np.testing.assert_array_equal(limits[:, :3], limits[:, -3:])
        with self.assertRaises(ValueError):
            bootstrap(np.array([[1.], [np.nan]]))

    def test_two_complete_synthetic_blocks(self):
        first, second = fixture(), fixture(1)
        first[0]["arms"]["B"]["a"][0][3] = 1
        second[0]["arms"]["D"]["a"][0][12] = second[0]["arms"]["D"]["b"][0][12] = 1
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            result = analyze([first, second], path, expected=2, draws=500)
            self.assertEqual(result["budget"]["heldout_matches"], 512)
            self.assertEqual(result["budget"]["full_menu"], 960)
            primary = result["primary"]
            self.assertEqual(primary["mean"], (-7+1)/128)
            self.assertEqual(primary["mcse"], 4/64)
            self.assertAlmostEqual(primary["normal_lo"], (-3-4*1.95996398454)/64)
            self.assertEqual(primary["verdict"], "inconclusive")
            with (path/"offers.csv").open() as f:
                offers = list(csv.DictReader(f))
            with (path/"summary.csv").open() as f:
                reference = {(row["comparison"], row["metric"]): float(row["mean"])
                             for row in csv.DictReader(f)}
            with (path/"contrasts.csv").open() as f:
                effects = [float(row["heldout"]) for row in csv.DictReader(f)
                           if row["comparison"] == "feedback"]
            self.assertEqual(effects, [-7/64, 1/64])
            with gzip.open(path/"matches.jsonl.gz") as f:
                self.assertEqual([json.loads(row)["block"] for row in f], [0, 1])
            for label in {r["comparison"] for r in offers}:
                rows = [r for r in offers if r["comparison"] == label]
                self.assertEqual(len(rows), 15)
                self.assertEqual(sum(int(r["presentations"]) for r in rows), 128)
                for key in ("heldout", "uniform", "heldout_profit", "uniform_profit"):
                    self.assertAlmostEqual(sum(float(r[key+"_contribution"]) for r in rows),
                                           reference[label, key])
            with self.assertRaises(ValueError):
                analyze([first], path, expected=2)
            with self.assertRaises(ValueError):
                analyze([first, first], path, expected=2)
