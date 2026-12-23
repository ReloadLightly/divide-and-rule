import copy
import unittest

import numpy as np

from divide_rule.analysis import interval, summarize
from divide_rule.evaluate import bootstrap_weights, crossplay, evaluate, outcomes, wilson
from divide_rule.game import OFFERS, payoffs
from divide_rule.learning import probe, train
from divide_rule.study import load_runs
from divide_rule.theory import supplier_br


class EvaluationTest(unittest.TestCase):
    def setUp(self):
        self.runs = [train(i, "optional", 35, rounds=32) for i in range(1, 10)]
        self.weights = bootstrap_weights(len(self.runs), repeats=80)
        self.assertEqual(set(r["on"] for r in self.runs), {0, 1})

    def test_no_mutation_host_flag_and_off_diagonal(self):
        prior = copy.deepcopy(self.runs)
        table = outcomes(self.runs, 35)
        matches = crossplay(self.runs, table)
        scores, _ = evaluate(self.runs, 35, self.weights)
        for i, host in enumerate(prior):
            rr = []
            for j, supplier in enumerate(prior):
                k = supplier["choice"][host["on"]]
                a, b = host["a"][k], host["b"][k]
                x, y, p = payoffs(OFFERS[k], a, b, .35*host["on"])
                np.testing.assert_allclose(matches[i, j], [a+b==0, a+b==1, a+b==2, x,y,x+y,p])
                if i != j:
                    rr.append(a+b == 0)
            self.assertEqual(scores["swapped"][i], np.mean(rr))
            self.assertEqual(scores["own"][i], matches[i, i, 0])
        self.assertEqual(self.runs, prior)

    def test_bootstrap_equals_explicit_resampled_tournaments(self):
        scores, samples = evaluate(self.runs, 35, self.weights)
        n = len(self.runs)
        matches = crossplay(self.runs, outcomes(self.runs, 35))
        for b, w in enumerate(self.weights):
            ii = np.repeat(np.arange(n), w.astype(int))
            tournament = matches[np.ix_(ii, ii)]
            expected = tournament[~np.eye(n, dtype=bool)].mean(0)
            got = [samples["swapped"+suffix][b] for suffix in
                   ("", "_single", "_both", "_A", "_B", "_buyers", "_profit")]
            np.testing.assert_allclose(got, expected)
            self.assertAlmostEqual(samples["gap"][b], expected[0]-scores["own"][ii].mean())
        self.assertTrue(np.array_equal(self.weights, bootstrap_weights(n, repeats=80)))

    def test_frozen_best_response_and_conditioning(self):
        for r in self.runs:
            r.update(on=1, a=[0]*15, b=[0]*15, choice=[3,0])
        self.runs[0]["a"][3] = 1  # pays 100 and earns 1850
        self.runs[0]["a"][12] = 1  # pays 1100 and earns 850
        self.runs[1]["a"][0] = self.runs[1]["b"][0] = 1
        probe_k = [probe(r, 200001+i, rounds=1200) for i,r in enumerate(self.runs)]
        s, b = evaluate(self.runs, 50, self.weights, probe_k)
        self.assertEqual(s["br_profit"][0], 1850)
        self.assertEqual(s["targeted"][0], 0)
        self.assertEqual(s["uniform"][0], 13/15)
        self.assertEqual(s["own_both"][1], 1)
        self.assertEqual(s["robust"].sum(), 7)
        self.assertEqual(np.nanmean(s["discovery"]), .5)
        self.assertEqual(np.nanmean(s["probe_discovery"]), 1)
        self.assertTrue(np.isnan(b["discovery"]).any())
        self.assertEqual(summarize([], "discovery", s["discovery"], b["discovery"])[4], 2)

    def test_theory_against_data(self):
        runs = load_runs("parity", "required", 50)
        s, _ = evaluate(runs, 50, bootstrap_weights(300, repeats=5))
        for i, r in enumerate(runs):
            br = supplier_br(list(zip(r["a"], r["b"])))
            self.assertEqual(s["optimal"][i], r["choice"][1] in br)
            self.assertEqual(s["robust"][i], not any(r["a"]+r["b"]))
        for k in ("own","uniform","swapped","br","targeted"):
            np.testing.assert_allclose(s[k]+s[k+"_both"]+s[k+"_single"], 1)
            np.testing.assert_allclose(s[k+"_buyers"]+s[k+"_profit"], 1950+50*s[k])

    def test_intervals(self):
        np.testing.assert_allclose(interval(np.arange(101.)), [2.5, 97.5])
        self.assertAlmostEqual(wilson(0, 300)[1], .012642971, places=7)
        self.assertAlmostEqual(wilson(300, 300)[0], 1-wilson(0,300)[1])
