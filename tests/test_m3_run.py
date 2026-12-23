"""Only the assignment test uses experimental IDs. All training is disjoint."""
import csv
import gzip
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from divide_rule import allocation, h3_train
from scripts.check_m3 import audit
from divide_rule.m3_analysis import analyze
from divide_rule.m3_design import M3, allocation as commitment, seeds, rotations, digest
from divide_rule.m3_dynamics import analyze as cases, describe
from divide_rule.m3_run import (allocation_hashes, checkpoint, path_for, run_jobs, seal, read_release,
                                shard, WIDTH, MARKETS)


class Execution(unittest.TestCase):
    def test_streams_and_h3_schedules(self):
        used = {M3["bootstrap_seed"]}
        hashes = allocation_hashes()
        for b in range(800):
            for dev in (False, True):
                roles = seeds(b, dev)
                numbers = {v for key, seq in roles.items() if key != "assignment" for v in seq}
                numbers.add(roles["assignment"])
                self.assertEqual(len(numbers), 65)
                self.assertGreaterEqual(min(numbers), 20_000_000)
                self.assertTrue(used.isdisjoint(numbers))
                used.update(numbers)
            rotation = rotations(b)
            h3_train.check_rotation(rotation)
            self.assertEqual(hashes[b], digest(seeds(b), rotation))
            if b in (0,400,799):
                with patch.object(allocation, "seeds", side_effect=seeds):
                    self.assertEqual(rotation, tuple(allocation.rotations(b)))

    def test_persistence_and_changes(self):
        rows = [dict(a=int(i<19 or i>38), b=int(i<19 or i>38), round=10*i+1,
                     preference="AA" if i<19 or i>38 else "RR") for i in range(59)]
        state = describe(rows, "AA")
        self.assertEqual(state["first_rr"], 381)
        self.assertEqual(state["first_aa"], 581)
        self.assertEqual(state["switches"], 2)
        rows[-1]["a"] = rows[-2]["a"] = rows[-3]["a"] = 0
        self.assertIsNone(describe(rows, "AA")["first_aa"])

    def test_recovery_worker_invariance_and_seal(self):
        source, hashes = "dev", [commitment(i,True) for i in range(2)]
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            partial, parallel = Path(tmp)/"one", Path(tmp)/"two"
            checkpoint((partial, 0, source, hashes[0], True))
            stamp = path_for(partial,0).stat().st_mtime_ns
            with self.assertRaises(FileNotFoundError):
                seal(partial,partial,source,hashes)
            self.assertFalse((partial/"training-lock.json").exists())
            for workers, loc in enumerate([partial, parallel], 1):
                run_jobs(loc, source, hashes, workers, development=True)
                seal(loc, loc, source, hashes)
            self.assertEqual(path_for(partial,0).stat().st_mtime_ns, stamp)
            for name in ("training-lock.json","policies.jsonl.gz", shard(0)):
                self.assertEqual((partial/name).read_bytes(), (parallel/name).read_bytes())
            data = list(read_release(partial, source, hashes))
            self.assertEqual(len(data[1][1]), WIDTH)
            report = analyze(iter(data), partial, expected=2, draws=100)
            audit(partial, expected=2, draws=100, source=source)
            self.assertEqual(report["budget"]["total_markets"], 2*MARKETS)
            cases(iter(data), partial, development=True)
            with gzip.open(partial/"supplier_visits.csv.gz","rt") as f:
                self.assertEqual(sum(1 for _ in csv.DictReader(f)),16000)
            with gzip.open(partial/"case_visits.csv.gz","rt") as f:
                for row in csv.DictReader(f):
                    offset = 64000*int(row["arm"] in "BD")
                    tape = data[int(row["block"])][1]
                    self.assertEqual(tape[offset+8*(int(row["round"])-1)+int(row["pair"])],
                                     int(row["offer"]))
            with self.assertRaises(ValueError):
                run_jobs(partial,"wrong",hashes,1,development=True)
            (partial/shard(0)).write_bytes(b"broken")
            with self.assertRaises(ValueError):
                list(read_release(partial, source, hashes))
