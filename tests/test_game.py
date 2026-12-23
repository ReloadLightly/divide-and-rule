"""Cross-check payoffs, stage transitions and the PettingZoo adapter."""

import unittest
from fractions import Fraction as F
from itertools import product

from pettingzoo.test import api_test

from divide_rule.env import env
from divide_rule.game import AGENTS, BUYERS, OFFERS, SUPPLIER, Game, payoffs


class GameTest(unittest.TestCase):
    def test_every_payoff(self):
        amounts = (100, 650, 800, 1100)
        self.assertEqual(OFFERS, tuple(k for k in product(amounts, repeat=2) if sum(k) <= 1950))
        self.assertEqual(len(OFFERS), 15)
        for k, (a, b), i in product(OFFERS, product(range(2), repeat=2), range(11)):
            share = F(i, 20)
            x, y = k
            # Independent ledger with one net transfer.
            net = (a * x - b * y) * share
            expected = (a * x - net, b * y + net, 1950 - a * x - b * y)
            if a == b == 0:
                expected = (1000, 1000, 0)
            outcome = payoffs(k, a, b, share)
            self.assertEqual(outcome, expected)
            self.assertEqual(sum(outcome), 1950 if a or b else 2000)
            self.assertGreaterEqual(min(outcome), 0)
            self.assertEqual(payoffs(k[::-1], b, a, share), (outcome[1], outcome[0], outcome[2]))

    def test_all_joint_histories(self):
        for regime in ("required", "optional", "none"):
            votes = list(product(range(2), repeat=2)) if regime == "optional" else [None]
            rate = 0 if regime == "none" else F(2, 5)
            for vote, k, ab in product(votes, range(15), product(range(2), repeat=2)):
                game = Game(rate, regime)
                if vote is not None:
                    self.assertEqual(game.observe(), ("agreement", None, None))
                    game.step(dict(zip(BUYERS, vote)))
                on = all(vote) if vote is not None else regime == "required"
                self.assertEqual(game.observe(), ("offer", on, None))
                self.assertEqual(game.actors, (SUPPLIER,))
                game.step({SUPPLIER: k})
                self.assertEqual(game.observe(), ("acceptance", on, OFFERS[k]))
                self.assertEqual(game.actors, BUYERS)
                self.assertEqual(game.rewards, dict.fromkeys(AGENTS, 0))
                game.step(dict(zip(BUYERS, ab)))
                self.assertEqual(game.actors, ())
                self.assertEqual(game.stage, "terminal")
                self.assertEqual(tuple(game.rewards.values()), payoffs(OFFERS[k], *ab, rate * on))
                with self.assertRaises(RuntimeError):
                    game.step({})

    def test_zero_is_still_an_institution(self):
        required, optional, plain = (Game(0, r) for r in ("required", "optional", "none"))
        self.assertIs(required.active, True)
        self.assertIs(plain.active, False)
        self.assertIsNone(optional.active)
        optional.step(dict.fromkeys(BUYERS, 1))
        self.assertIs(optional.active, True)

    def test_illegal_steps_are_atomic(self):
        for args in [(-0.1, "optional"), (0.51, "required"), (0.2, "none"), (0, "unknown")]:
            with self.assertRaises(ValueError):
                Game(*args)
        game = Game(0.5, "optional")
        for actions in [{}, {SUPPLIER: 1}, {BUYERS[0]: 0}, dict.fromkeys(BUYERS, 2)]:
            with self.assertRaises(ValueError):
                game.step(actions)
            self.assertEqual(game.observe(), ("agreement", None, None))
        game.step(dict.fromkeys(BUYERS, 0))
        for invalid in (-1, 15, 0.0):
            with self.assertRaises(ValueError):
                game.step({SUPPLIER: invalid})
        with self.assertRaises(ValueError):
            payoffs((1100, 1100), 1, 1, 0)


class EnvironmentTest(unittest.TestCase):
    def test_pettingzoo(self):
        for regime in ("required", "none", "optional"):
            api_test(env(regime=regime), num_cycles=10)

    def test_simultaneous_information_and_rewards(self):
        e = env(0.5, "optional", render_mode="ansi")
        for first_vote, first_signature in product(range(2), repeat=2):
            e.reset(seed=42)
            for decision, public in (
                (first_vote, [0, -1, -1, -1]),
                (first_signature, [2, first_vote, 1100, 100]),
            ):
                self.assertEqual(e.agent_selection, BUYERS[0])
                before = e.render()
                e.step(decision)
                self.assertEqual(e.agent_selection, BUYERS[1])
                for agent in AGENTS:
                    self.assertEqual(e.observe(agent).tolist(), public)
                    self.assertEqual(e.infos[agent], {})
                self.assertEqual(e.render(), before)
                self.assertFalse(any(e.rewards.values()))
                if public[0] == 0:
                    e.step(1)
                    self.assertEqual(e.agent_selection, SUPPLIER)
                    self.assertEqual(e.last()[0].tolist(), [1, first_vote, -1, -1])
                    e.step(OFFERS.index((1100, 100)))
            e.step(0)
            result = {}
            for agent in e.agent_iter():
                obs, result[agent], done, truncated, _ = e.last()
                self.assertTrue(done and not truncated)
                self.assertEqual(obs[0], 3)
                e.step(None)
            expected = payoffs((1100, 100), first_signature, 0, first_vote * 0.5)
            self.assertEqual(result, dict(zip(AGENTS, expected)))
            self.assertFalse(e.agents)
