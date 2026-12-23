"""Synthetic adversarial checks on the stand-alone policy and archive audit."""

import gzip
import json
import tempfile
import unittest
from pathlib import Path

from scripts.check_m3 import archive, check_policies, digest


def fixture():
    tape = (bytes([6]*8) + bytes([9]*8))*4000
    arms = {}
    for label in "ABCDH":
        live = label in "ABH"
        arms[label] = dict(
            decisions=[[8000]*8 for _ in range(3 if live else 2)],
            visits=[[4000 if k in (6, 9) else 0 for k in range(15)] for _ in range(8)],
            history_sha256=digest(tape),
            a=[[1]*15 for _ in range(8)], b=[[1]*15 for _ in range(8)],
            qa=[[0., 5.]*15 for _ in range(8)], qb=[[0., 5.]*15 for _ in range(8)])
        if live:
            arms[label].update(choices=[6]*8, qs=[[1.*(k == 6) for k in range(15)] for _ in range(8)])
    return arms, tape*2


class AuditTest(unittest.TestCase):
    def test_reordering_and_changed_replay_visits(self):
        arms, history = fixture()
        check_policies(arms, history)
        # Move two rounds without changing the offer histogram of any buyer.
        with self.assertRaisesRegex(ValueError, "chronology"):
            check_policies(arms, history[8:16]+history[:8]+history[16:])
        arms["C"]["visits"][3][6] += 1
        arms["C"]["visits"][3][9] -= 1
        with self.assertRaisesRegex(ValueError, "exposure"):
            check_policies(arms, history)

    def test_changed_frozen_actions(self):
        arms, history = fixture()
        arms["D"]["b"][2][6] = 0
        with self.assertRaisesRegex(ValueError, "greediness"):
            check_policies(arms, history)
        arms["D"]["b"][2][6] = 1
        arms["H"]["choices"][7] = 9
        with self.assertRaisesRegex(ValueError, "supplier"):
            check_policies(arms, history)

    def test_block_digest_and_source(self):
        arms, history = fixture()
        data = dict(block=0, source="synthetic", arms=arms)
        line = (json.dumps(data)+"\n").encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/"histories").mkdir()
            files = {"histories/0000.bin.gz": gzip.compress(history),
                     "policies.jsonl.gz": gzip.compress(line)}
            for name, payload in files.items():
                (root/name).write_bytes(payload)
            seal = dict(blocks=1, markets=320000, source="synthetic",
                        checkpoint_sha256=[digest(line+history)],
                        sha256={name: digest(value) for name, value in files.items()})
            path = root/"training-lock.json"
            path.write_text(json.dumps(seal))
            self.assertEqual(list(archive(root, 1, "synthetic")), [(data, history)])
            with self.assertRaisesRegex(ValueError, "seal"):
                list(archive(root, 1, "other"))
            seal["checkpoint_sha256"][0] = digest(history+line)
            path.write_text(json.dumps(seal))
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                list(archive(root, 1, "synthetic"))
