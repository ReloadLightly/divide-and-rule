"""Small checks on retrospective M3 reconstruction and conditional aggregation."""
import csv
import random
import unittest

import numpy as np

from divide_rule.m3_retrospective import FOCAL, OUT, TIMES, classify, learner
from divide_rule.m3_retrospective_tables import bootstrap, weights
from divide_rule.m3_design import N, T, seeds
from divide_rule.m3_train import play, population


class Retrospective(unittest.TestCase):
    def test_strict_classification(self):
        self.assertEqual(classify(2,3,4,3), "AR")
        self.assertEqual(classify(1,0,2,3), "RA")
        self.assertEqual(classify(1,0,2,1), "RR")
        self.assertEqual(classify(1,2,3,4), "AA")
        self.assertEqual(classify(1,1,1,0), "tie")
        self.assertEqual(classify(2,1,3,3), "tie")

    def test_instrumentation_matches_original_learner(self):
        streams = seeds(4,development=True)
        rng = random.Random(streams["assignment"])
        tape = bytes(rng.randrange(15) for _ in range(N*T))
        expected = []
        def observe(t,i,j,k,a,b,ra,rb,rs,qa,qb,qs):
            if i == 3 and t+1 in TIMES:
                expected.append((qa.copy(),qb.copy()))
        arm, _ = play(population(streams,"C"), None, replay=tape, trace=observe)
        actual, frozen = learner(tape[3::N],streams["replay_A"][3],streams["replay_B"][3])
        self.assertEqual(actual,expected)
        self.assertEqual(frozen,[arm[role][3] for role in ("a","b")])

    def test_whole_block_ratios_and_empty_strata(self):
        # Two singleton blocks. Repeated indices duplicate the whole block.
        w = weights(200,2,98)
        x, y = [np.array(m) for m in ([[1,1],[0,0]],[[1,1],[8,0]])]
        valid, sparse = bootstrap(w,x,y)
        idx = np.random.default_rng(98).integers(2,size=(200,2))
        r = x[idx].sum(axis=1)[:,0] / y[idx].sum(axis=1)[:,0]
        np.testing.assert_array_equal([valid["lo"],valid["hi"]],np.quantile(r,[.025,.975]))
        self.assertEqual(sparse["empty_draws"],int((idx==1).all(axis=1).sum()))
        self.assertEqual(sparse["lo"],"")

    def test_published_transition_totals(self):
        with (OUT/"transitions.csv").open() as f:
            selected = {(r["arm"],r["initial"],r["final"]):(int(r["n"]),int(r["count"]))
                        for r in csv.DictReader(f)
                        if (r["offer"],r["start"],r["end"]) == ("pooled","1000","8000")}
        self.assertEqual([selected[label,"AA","RR"] for label in "ABCD"],
                         [(4228,2522),(4542,586),(4427,739),(4668,503)])
        self.assertEqual(selected["A","RR","AA"],(8471,0))
        self.assertEqual(FOCAL,(6,9))
