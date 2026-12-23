"""Independent episode oracle and schedule checks. Never train a study seed here."""

import hashlib
import json
import random
import unittest
from pathlib import Path
from unittest.mock import patch

from divide_rule import h3_train as h3
from divide_rule.allocation import H3, rotations, seeds
from divide_rule.game import OFFERS, payoffs


def oracle(streams, schedule, start, minimum):
    """Separate mapping by (role, identity) with explicit state dictionaries."""
    keys = [(role, i) for role in ("A", "B", "supplier") for i in range(8)]
    rng = {key: random.Random(streams[key[0]][key[1]]) for key in keys}
    values = {key: [0.]*(15 if key[0] == "supplier" else 30) for key in keys}
    actions = [[0]*15 for _ in range(8)]
    tail = [[0]*15 for _ in range(8)]

    def choose_offer(key, eps):
        r, q = rng[key], values[key]
        if r.random() < eps:
            return int(r.random()*15)
        winner = 0
        maxima = 1
        for j in range(1, 15):
            if q[j] > q[winner]:
                winner, maxima = j, 1
            elif q[j] == q[winner]:
                maxima += 1
                if r.random() < 1 / maxima:
                    winner = j
        return winner

    def choose_binary(key, k, eps):
        x, y = values[key][2*k:2*k+2]
        if rng[key].random() < eps or x == y:
            return int(rng[key].random() < .5)
        return int(x < y)

    for t, order in enumerate(schedule):
        epsilon = minimum + (start-minimum)*(1-t/len(schedule))
        # Process in reverse pair order to check independence within a round.
        for i in reversed(range(8)):
            who = ("A", i), ("B", i), ("supplier", order[i])
            k = choose_offer(who[2], epsilon)
            a, b = [choose_binary(player, k, epsilon) for player in who[:2]]
            rewards = payoffs(OFFERS[k], a, b, .5)
            for key, index, reward in zip(who, (k*2+a, k*2+b, k), rewards):
                q = values[key]
                q[index] = q[index]+.08*(reward-q[index])
            actions[i][k] += 1
            if len(schedule)-t <= 800:
                tail[i][k] += 1
    expected = {"visits": actions, "recent": tail,
                "choices": [choose_offer(("supplier", i), 0) for i in range(8)]}
    for role in ("A", "B"):
        expected[role.lower()] = [[choose_binary((role, i), k, 0)
                                   for k in range(15)] for i in range(8)]
    return expected, values, rng


class H3TrainingTest(unittest.TestCase):
    def test_all_800_assignment_blocks(self):
        # Allocation-only check. No learners or study outcomes are involved.
        expected = tuple(range(8))
        hashes = Path("configs/h3-allocations.csv").read_text().splitlines()[1:]
        self.assertEqual(len(hashes), 800)
        for block in range(800):
            schedule = tuple(rotations(block))
            self.assertEqual(len(schedule), 8000)
            h3.check_rotation(schedule)
            header = json.dumps(seeds(block), sort_keys=True, separators=(",", ":")).encode()
            digest = hashlib.sha256(header + b"".join(map(bytes, schedule))).hexdigest()
            self.assertEqual(hashes[block], f"{block},{digest}")
            # Exactly one exposure to every supplier in each eight-round cycle.
            for t in (0, 7992):
                for column in zip(*schedule[t:t+8]):
                    self.assertEqual(tuple(sorted(column)), expected)
        corrupted = ((0,)*8,) + schedule[1:]
        with self.assertRaises(ValueError):
            h3.check_rotation(corrupted)
        with self.assertRaises(ValueError):
            h3.check_rotation((expected,)*8000)

    def test_stream_initialization(self):
        source = seeds(17)
        stream, assignment = h3.allocation_plan(17, development=True)
        self.assertEqual(stream["assignment"], source["assignment"]+9_000_000)
        for role in ["A", "B", "supplier", "holdout_A", "holdout_B", "holdout_supplier"]:
            self.assertEqual(stream[role], tuple(v+9_000_000 for v in source[role]))
        sample = [h3.population(stream, holdout=(j==4)) for j in range(5)]
        flat = [[agent for row in arm for agent in row] for arm in sample]
        self.assertEqual(len({id(x.q) for arm in flat for x in arm}), 120)
        self.assertEqual(len({id(x.draw.__self__) for arm in flat for x in arm}), 120)
        draws = [[x.draw() for x in arm] for arm in flat]
        self.assertEqual(draws[:4], [draws[0]]*4)
        self.assertEqual(len(set(draws[0]+draws[4])), 48)
        self.assertTrue(all(x.steps == 0 and not any(x.q) for arm in flat for x in arm))
        self.assertEqual(assignment, h3.allocation_plan(17, development=True)[1])

    def test_persistent_identity_tables_and_draws(self):
        streams, rotating = h3.allocation_plan(21, development=True)
        fixed = (tuple(range(8)),)*1016
        for schedule, regime in [(fixed, "standard"), (rotating[:1016], "high")]:
            agents = h3.population(streams)
            actual = h3.play(agents, schedule, regime)
            expected, values, rng = oracle(streams, schedule, *H3["schedules"][regime])
            for field, data in expected.items():
                self.assertEqual(data, actual[field])
            for role, arm in zip(("A", "B", "supplier"), agents):
                for i, learner in enumerate(arm):
                    self.assertEqual(learner.q, values[role, i])
                    self.assertEqual(learner.draw(), rng[role, i].random())
                    self.assertEqual(learner.steps, 1016)

    def test_full_development_block(self):
        with patch.object(h3, "play", wraps=h3.play) as mock:
            result = h3.train_block(6, development=True)
        calls = mock.call_args_list
        self.assertEqual([c.args[2] for c in calls], ["standard"]*2+["high"]*2+["standard"])
        self.assertIs(calls[1].args[1], calls[3].args[1])
        streams, rotation = h3.allocation_plan(6, development=True)
        encoded = json.dumps(streams, sort_keys=True, separators=(",", ":")).encode()
        encoded += b"".join(map(bytes, rotation))
        self.assertEqual(result["allocation_sha256"], hashlib.sha256(encoded).hexdigest())
        self.assertEqual(result["allocation_sha256"], h3.allocation_digest(6, development=True))
        self.assertEqual(list(result["arms"]), list("ABCDH"))
        for label, arm in result["arms"].items():
            self.assertEqual(arm["decisions"], [[8000]*8]*3)
            self.assertEqual(arm["last"], list(rotation[-1] if label in "BD" else range(8)))
            self.assertEqual(len(arm["curve"]), 20)
            for rr, profit, combined in arm["curve"]:
                self.assertAlmostEqual(profit + combined, 1950 + 50*rr)
            for i in range(8):
                self.assertEqual(sum(arm["visits"][i]), 8000)
                self.assertEqual(sum(arm["recent"][i]), 800)
                self.assertEqual(arm["encounters"][i], [1000]*8 if label in "BD" else
                                 [8000*int(i == j) for j in range(8)])
