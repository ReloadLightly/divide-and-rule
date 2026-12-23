import unittest

from divide_rule.allocation import H3, rotations, seeds


class AllocationTest(unittest.TestCase):
    def test_disjoint_blocks(self):
        used = set()
        for i in range(H3["blocks"]):
            block = seeds(i)
            used.add(block.pop("assignment"))
            for streams in block.values():
                used.update(streams)
        self.assertEqual(len(used), H3["blocks"]*49)
        self.assertGreater(min(used), 200300)
        self.assertNotIn(H3["bootstrap_seed"], used)

    def test_balanced_rotations(self):
        n = H3["pairs_per_block"]
        expected = set(range(n))
        schedule = list(rotations(0))
        self.assertEqual(len(schedule), H3["episodes_per_agent"])
        self.assertEqual(schedule, list(rotations(0)))
        self.assertNotEqual(schedule[:8], list(rotations(1))[:8])
        for i in range(0, len(schedule), n):
            cycle = schedule[i:i+n]
            for assignment in cycle:
                self.assertEqual(set(assignment), expected)
            for opponents in zip(*cycle):
                self.assertEqual(set(opponents), expected)
