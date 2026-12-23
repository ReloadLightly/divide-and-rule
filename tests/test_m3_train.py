"""Full-horizon verification uses only the M3 development stream namespace."""

import hashlib
from struct import Struct
import unittest

from divide_rule import h3_train
from divide_rule.game import OFFERS, payoffs
from divide_rule.m3_design import N, T, digest, rotations, seeds
from divide_rule.m3_train import FIXED, play, population, train_block


class Tape:
    """Record every action, payoff and update to the visited buyer rows."""

    market = Struct("<H4B7d")

    def __init__(self, schedule=None):
        self.schedule = schedule
        self.offers = bytearray()
        self.records = bytearray()
        self.values = [[[0.0]*30 for _ in range(N)] for _ in range(2)]
        self.sellers = [[0.0]*15 for _ in range(N)]

    def __call__(self, t, i, j, k, a, b, ra, rb, rs, qa, qb, qs):
        if (t, i) != divmod(len(self.offers), N):
            raise AssertionError("wrong time or pair")
        if (ra, rb, rs) != payoffs(OFFERS[k], a, b, .5):
            raise AssertionError("payoff mismatch")
        for role, (action, reward, actual) in enumerate(((a, ra, qa), (b, rb, qb))):
            values = self.values[role][i]
            index = 2*k+action
            values[index] += .08*(reward-values[index])
            if values != actual:
                raise AssertionError("incorrect buyer table")
        if self.schedule is None:
            if j is not None or qs is not None:
                raise AssertionError("unexpected supplier in replay")
        else:
            if j != self.schedule[t][i]:
                raise AssertionError("incorrect assignment")
            values = self.sellers[j]
            values[k] += .08*(rs-values[k])
            if values != qs:
                raise AssertionError("supplier state lost during rotation")
        self.offers.append(k)
        self.records.extend(self.market.pack(t, i, k, a, b, ra, rb, rs,
                                             *qa[2*k:2*k+2], *qb[2*k:2*k+2]))


class M3TrainingTest(unittest.TestCase):
    def test_matched_initialization_and_holdout_isolation(self):
        streams = seeds(9, development=True)
        pops = {arm: [x for row in population(streams, arm) for x in row]
                for arm in "ABCDH"}
        agents = [x for group in pops.values() for x in group]
        self.assertEqual(len({id(x.q) for x in agents}), 104)
        self.assertEqual(len({id(x.draw.__self__) for x in agents}), 104)
        self.assertTrue(all(x.steps == 0 and not any(x.q) for x in agents))
        states = {arm: [x.draw.__self__.getstate() for x in group]
                  for arm, group in pops.items()}
        self.assertEqual(states["A"], states["B"])
        self.assertEqual(states["C"], states["D"])
        self.assertEqual(len(set(states["A"]+states["C"]+states["H"])), 64)

    def test_exact_self_replay_and_original_rng_order(self):
        # Two complete donor populations and two self-replay validations.
        # Only here do recipients intentionally use the donors' buyer seeds.
        streams = seeds(17, development=True)
        for label, schedule in (("A", FIXED), ("B", rotations(17, development=True))):
            with self.subTest(arm=label):
                live = population(streams, label)
                donor = Tape(schedule)
                recorded, history = play(live, schedule, trace=donor)
                self.assertEqual(history, donor.offers)
                self.assertEqual(len(history), 64_000)
                self.assertEqual(recorded["qs"], donor.sellers)

                # H3 has no offer recorder. All tables, freeze choices and
                # complete RNG states must agree after the last tie draw.
                reference = h3_train.population(streams)
                original = h3_train.play(reference, schedule, "standard")
                for key in ("a", "b", "choices", "decisions", "curve", "visits"):
                    self.assertEqual(recorded[key], original[key])
                for left, right in zip(live, reference, strict=True):
                    for x, y in zip(left, right, strict=True):
                        self.assertEqual(x.q, y.q)
                        self.assertEqual(x.draw.__self__.getstate(), y.draw.__self__.getstate())

                self_tape = Tape()
                buyers = population(streams, label)[:2]
                replayed, received = play(buyers, None, replay=history, trace=self_tape)
                self.assertEqual(history, received)
                self.assertTrue(donor.records == self_tape.records)
                self.assertEqual(self_tape.values, [recorded["qa"], recorded["qb"]])
                for key in ("a", "b", "qa", "qb", "curve", "visits", "history_sha256"):
                    self.assertEqual(replayed[key], recorded[key])

    def test_experimental_replay_and_history_encoding(self):
        record, histories = train_block(2, development=True)
        streams = seeds(2, development=True)
        rotation = rotations(2, development=True)
        self.assertEqual(len(histories), 128_000)
        self.assertEqual(record["allocation_sha256"], digest(streams, rotation))
        arms = record["arms"]
        for label in "ABCDH":
            arm = arms[label]
            self.assertEqual(arm["decisions"], [[8000]*8]*(2 if label in "CD" else 3))
            self.assertEqual("qs" in arm and "choices" in arm, label in "ABH")
        for index, (live, recipient) in enumerate((("A", "C"), ("B", "D"))):
            history = histories[index*N*T:(index+1)*N*T]
            checksum = hashlib.sha256(history).hexdigest()
            for label in (live, recipient):
                self.assertEqual(arms[label]["history_sha256"], checksum)
                visits = [[history[i::N].count(k) for k in range(15)] for i in range(N)]
                self.assertEqual(arms[label]["visits"], visits)
            # Rebuild from the recipient's independent streams and offer bytes
            # alone. Actions and rewards can diverge with no effect on timing.
            tape = Tape()
            rebuilt, _ = play(population(streams, recipient), None, replay=history, trace=tape)
            self.assertEqual(tape.offers, history)
            self.assertEqual(rebuilt, arms[recipient])
            self.assertNotEqual(arms[live]["qa"], rebuilt["qa"])
            self.assertNotEqual(arms[live]["curve"], rebuilt["curve"])
        panel, _ = play(population(streams, "H"), FIXED)
        del panel["history_sha256"]
        self.assertEqual(panel, arms["H"])

    def test_replay_rejects_incomplete_or_mutable_input(self):
        buyers = population(seeds(0, development=True), "C")
        for history in (bytes(N*T-1), bytes(N*T+1), bytes([15])*N*T, bytearray(N*T)):
            with self.assertRaises(ValueError):
                play(buyers, None, replay=history)
        with self.assertRaises(ValueError):
            play(buyers, FIXED, replay=bytes(N*T))
