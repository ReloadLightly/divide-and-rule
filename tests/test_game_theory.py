"""Verify closed forms independently with exact matrix payoffs."""

import tempfile
import unittest
from fractions import Fraction as F
from itertools import product
from pathlib import Path

from divide_rule.game import OFFERS
from divide_rule.theory import (
    ACTIONS, RATES, agreement_matrix, analyze, export, gains, is_equilibrium,
    matrix, study, supplier_br, supplier_profit,
)


class AcceptanceTest(unittest.TestCase):
    def test_equilibria_and_deviations(self):
        for result in study():
            rate = result["share"]
            k = result["x"], result["y"]
            table = matrix(k, rate)
            retained = [(1 - rate) * x for x in k]
            self.assertEqual(result["social_optimum"], "RR")
            self.assertEqual(result["pure_NE"], "RR|AA" if max(retained) <= 1000 else "AA")
            for i, r in enumerate(retained):
                self.assertEqual(gains(table, i), (r - 1000, r))
                dominance = "none" if r < 1000 else "weak" if r == 1000 else "strict"
                self.assertEqual(result["AB"[i] + "_accept_dominance"], dominance)
            if max(retained) < 1000:
                p = result["p_A"], result["p_B"]
                self.assertEqual(p, tuple(1 - r / 1000 for r in reversed(retained)))
                self.assertTrue(is_equilibrium(table, p))
                total = sum(retained)
                risk = "RR" if total < 1000 else "AA" if total > 1000 else "tie"
                self.assertEqual(result["risk"], risk)
            else:
                self.assertEqual(result["risk"], "undefined")

    def test_exact_split_cut_points(self):
        split = (1100, 100)
        # Independently reconstruct the affine roots from matrix entries.
        def losses(rate):
            t = matrix(split, rate)
            rr_a = t[0, 0][0] - t[1, 0][0]
            rr_b = t[0, 0][1] - t[0, 1][1]
            aa_a = t[1, 1][0] - t[0, 1][0]
            aa_b = t[1, 1][1] - t[1, 0][1]
            return rr_a, rr_a * rr_b - aa_a * aa_b

        roots = tuple(-v / (2 * (w - v)) for v, w in zip(losses(0), losses(F(1, 2))))
        self.assertEqual(roots, (F(1, 11), F(1, 6)))
        for i, threshold in enumerate(roots):
            self.assertLess(losses(threshold - F(1, 10000))[i], 0)
            self.assertEqual(losses(threshold)[i], 0)
            self.assertGreater(losses(threshold + F(1, 10000))[i], 0)
        self.assertEqual(matrix(split, F(1, 10))[1, 1], (1000, 200, 750))
        self.assertEqual(analyze(split, F(1, 6))["risk"], "tie")

    def test_boundary_continuum(self):
        for other in (100, 650, 800):
            for k in ((1100, other), (other, 1100)):
                t = matrix(k, F(1, 11))
                result = analyze(k, F(1, 11))
                self.assertEqual(result["mixing"], "segment_from_RR")
                high = k.index(1100)
                limit = 1 - F(other, 1100)
                self.assertEqual(result[("p_A", "p_B")[high]], limit)
                for prob in (0, limit / 2, limit, limit + F(1, 100)):
                    p = [0, 0]
                    p[high] = prob
                    self.assertEqual(is_equilibrium(t, p), prob <= limit)
                self.assertFalse(is_equilibrium(t, (F(1, 2), F(1, 2))))

    def test_exact_export(self):
        self.assertEqual(len(list(study())), len(OFFERS) * (len(RATES) + 2))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "table.csv"
            export(path)
            archived = Path(__file__).resolve().parents[1] / "results" / "game_theory.csv"
            self.assertEqual(path.read_bytes(), archived.read_bytes())


class EarlierStagesTest(unittest.TestCase):
    def test_supplier_expectation_and_pure_br(self):
        for k, p, q in product(OFFERS, [0, F(1, 3), 1], [0, F(3, 5), 1]):
            t = matrix(k, F(1, 4))
            expected = sum(t[a, b][2] * (p if a else 1 - p) * (q if b else 1 - q)
                           for a, b in ACTIONS)
            self.assertEqual(supplier_profit(k, (p, q)), expected)
        self.assertEqual(supplier_br([(0, 0)] * 15), tuple(range(15)))
        self.assertEqual(supplier_br([(1, 1)] * 15), (0,))
        profile = [(1, 1)] * 15
        profile[3] = (1, 0)
        self.assertEqual(supplier_br(profile), (3,))

    def test_supportable_pure_paths(self):
        for row in study():
            s = row["share"]
            k = row["x"], row["y"]
            self.assertEqual(bool(row["BR_all_AA"]), k == (100, 100))
            self.assertEqual(bool(row["BR_RR_when_possible"]), s >= F(1, 11) or sum(k) == 1200)
            self.assertEqual(bool(row["supportable_RR"]), s >= F(1, 11))
            self.assertEqual(bool(row["supportable_AA"]), s >= F(1, 11) or sum(k) <= 1200)

    def test_agreement_best_responses(self):
        for da, db in product((-1, 0, 1), repeat=2):
            t = agreement_matrix((0, 0), (da, db))
            self.assertTrue(is_equilibrium(t, (0, 0)))
            self.assertEqual(is_equilibrium(t, (1, 1)), da >= 0 and db >= 0)
            self.assertEqual(is_equilibrium(t, (0, 1)), da <= 0)
            self.assertEqual(is_equilibrium(t, (1, 0)), db <= 0)
            self.assertEqual(is_equilibrium(t, (F(1, 2), F(1, 3))), da == db == 0)
