"""Synthetic paired outcomes. No training or held-out experimental seed is used."""
import csv
import gzip
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np

from divide_rule.game import OFFERS,payoffs
from divide_rule.m3b_analysis import (COMPARISONS, MARKETS, analyze, bootstrap_weights,
                                      contrasts, decision, summarize)
from divide_rule.m3b_eval import (ARMS, FOCAL, FORKS, METRICS, M, N, STATES, TIMES,
                                 evaluate, score, strict)


def profile():
    # Frozen refusal is uniquely greedy except where the fixture overrides a row.
    return dict(qa=[2.,0.]*M,qb=[2.,0.]*M,a=[0]*M,b=[0]*M)


def track(label):
    dose = label[-1]
    counts = [20,40,40,40,60,80,80,80,80,80]
    visits = [n + 140*int(dose=="E" and step>=1500 or dose=="L" and step>=3500)
              for step,n in zip(TIMES[1:],counts)]
    return dict(visits=visits[-1],first=1500,reversed=0,
                path=[[t,-2.,-2.,v] for t,v in zip(TIMES[1:],visits)])


def fixture(b,eligible):
    # For the first orientation only, E changes every eligible outcome in
    # opposite directions in blocks 0 and 1. Pair weights then matter.
    pairs = []
    for i in range(N):
        baseline = profile()
        if i < eligible:
            for role in ("qa","qb"):
                baseline[role][12:14] = [0.,2.]
        baseline.update(initial=["AA" if i < eligible else "RR","RR"],steps=1000)
        forks = {str(k):{arm:profile() | {"track":track(arm)} for arm in FORKS}
                 for k in FOCAL}
        if i < eligible:
            branch = forks["6"]["C" if b == 0 else "E"]
            for role in ("a","b"):
                branch[role][6] = 1
                branch["q"+role][12:14] = [0.,2.]
            detail = branch["track"]
            detail["first"] = 0
            for row in detail["path"]:
                row[1:3] = [2.,2.]
        live = profile() | {"track":{str(k):track("C") for k in FOCAL}}
        pairs.append(dict(checkpoint=baseline,live=live,forks=forks,panelChoice=6,decisions=MARKETS))
    return dict(block=b,panel=[6]*N,pairs=pairs)


class PolicyTest(unittest.TestCase):
    def test_strict_preferences_are_distinct_from_tie_actions(self):
        x = np.array([-1,-1,1,1,1,0,0,-1,1e-30])
        y = np.array([-1,1,-1,1,0,1,0,0,-1.e-50])
        labels = [STATES[k] for k in strict(x,y)]
        self.assertEqual(labels,["RR","RA","AR","AA","tie","tie","tie","tie","AR"])
        data = fixture(0,2)
        branch = data["pairs"][0]["forks"]["6"]["L"]
        branch["qa"][12:14] = [2.,2.]
        branch["track"]["path"][-1][1] = 0
        before = deepcopy(data)
        _,scores,_ = evaluate(data)
        self.assertEqual(data,before)
        tied = dict(zip(METRICS,scores[0,0,ARMS.index("L")]))
        self.assertEqual((tied["RR"],tied["tie"],tied["heldout"]),(0,1,1))

    def test_panel_multiplicity_menu_and_accounting(self):
        p = profile()
        p["qa"][12:14] = [0.,2.]
        p["a"][6] = 1
        panel = [6]*7+[9]
        values,_,_,_ = score([p],panel)
        scores = dict(zip(METRICS[-values.shape[1]:], values[0]))
        self.assertEqual(scores["heldout"],1/8)
        self.assertEqual(scores["heldout_single"],7/8)
        self.assertEqual(scores["br_profit"],1300)
        self.assertEqual(scores["min_buyers"],650)
        self.assertEqual(scores["robust"],0)
        for name,ix in [("heldout",panel),("uniform",range(M))]:
            pay = [payoffs(OFFERS[i],p["a"][i],p["b"][i],.5) for i in ix]
            self.assertEqual(scores[name+"_profit"],sum(r[2] for r in pay)/len(ix))
            self.assertEqual(scores[name+"_buyers"],sum(r[0]+r[1] for r in pay)/len(ix))

    def test_invariance_and_corrupt_landmarks(self):
        for change in ("invalid_q","unequal","dose","landmark","time","role"):
            data = fixture(0,2)
            fork = data["pairs"][1]["forks"]["6"]
            e = fork["E"]
            if change == "invalid_q":
                e["qa"][1] = float("nan")
            elif change == "unequal":
                fork["KE"]["qb"][0] += 1  # same action, unequal table
            elif change == "dose":
                e["track"]["path"][1][3] -= 1
            elif change == "landmark":
                e["track"]["path"][-1][1] += 1
            elif change == "time":
                e["track"]["first"] = 1019
            elif change == "role":
                e["b"][6] = 1
            with self.subTest(change=change),self.assertRaises(ValueError):
                evaluate(data)

    def test_censored_time_and_matched_comparisons(self):
        data = fixture(0,2)
        initial,metrics,paths = evaluate(data)
        self.assertEqual(paths.shape,(8,2,10,11,4))
        self.assertEqual(STATES[initial[0,0]],"AA")
        self.assertEqual(STATES[initial[0,1]],"RR")
        event = METRICS.index("restricted_time")
        self.assertEqual(metrics[0,0,0,event],7000)
        self.assertEqual(metrics[0,0,1,event],500)
        m = contrasts(metrics[0,:1])
        self.assertEqual(m[0,COMPARISONS.index("E-C"),event],-6500)
        self.assertEqual(m[0,COMPARISONS.index("E-L"),event],0)
        self.assertEqual(m[0,COMPARISONS.index("high_minus_standard"),event],6500)


class BlockTest(unittest.TestCase):
    def test_bootstrap_uses_direct_whole_block_ratios(self):
        n = 800
        den = np.arange(n)%17
        num = np.column_stack((den//2-(den%3 > 0), den%4, 0*den))
        weights = bootstrap_weights(n,seed=191_000_000)
        stats = summarize(num,den,weights)
        direct = []
        rng = np.random.default_rng(191_000_000)
        for _ in range(200):
            rows = rng.integers(0,n,(100,n))
            direct.append(num[rows].sum(1)/den[rows].sum(1)[:,None])
        lo,hi = np.quantile(np.vstack(direct), [.025,.975], axis=0, method="linear")
        for j,row in enumerate(stats):
            self.assertEqual(row["lo"],lo[j])
            self.assertEqual(row["hi"],hi[j])
            self.assertEqual(row["mean"],num[:,j].sum()/den.sum())
            residual = (num[:,j]-den*row["mean"])/den.mean()
            self.assertAlmostEqual(row["mcse"],residual.std(ddof=1)/np.sqrt(n))

    def test_zero_denominators_and_verdict(self):
        weights = np.array([[2,0],[1,1],[0,2]])
        sparse, = summarize([[1],[0]],[1,0],weights)
        self.assertEqual((sparse["mean"],sparse["empty_draws"],sparse["lo"]),(1.,1,None))
        empty, = summarize([[0],[0]],[0,0],weights)
        self.assertIsNone(empty["mean"])
        for lo,hi,result in ((None,None,"not_estimable"),(-1.,0,"inconclusive"),
                             (0,1.,"inconclusive"),(-1.,-.1,"entrenchment"),(.1,1.,"support")):
            self.assertEqual(decision(lo,hi),result)
        with self.assertRaises(ValueError):
            summarize([[1],[1]],[0,1],weights)

    def test_complete_fixture_and_unequal_eligible_counts(self):
        records = [fixture(0,1),fixture(1,8)]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = analyze(iter(records),root,expected=2,draws=100,seed=191_000_001)
            self.assertEqual(json.loads((root/"primary.json").read_bytes()),report)
            result = report["primary"]
            self.assertEqual(result["mean"],-7/9)
            self.assertEqual(result["denominator"],9)
            self.assertEqual(result["verdict"],"inconclusive")
            self.assertEqual(report["budget"]["heldout_matches"],2*N*19*N)
            self.assertEqual(report["budget"]["full_menu"],2*N*19*M)
            self.assertEqual(report["budget"]["total_markets"],2*N*MARKETS)
            with (root/"transitions.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),3*5*10*5)
            with gzip.open(root/"outcomes.csv.gz","rt") as f:
                self.assertEqual(len(list(csv.DictReader(f))),2*N*2*10)
            with (root/"trajectories.csv").open() as f:
                rr = next(r for r in csv.DictReader(f) if (r["orientation"],r["comparison"],
                          r["initial"],r["round"]) == ("pooled","E-C","AA","8000"))
            self.assertEqual(float(rr["RR"]),-7/9)
            self.assertEqual(float(rr["RR_lo"]),result["lo"])
            for broken in ([records[0]], [records[0],records[0]]):
                with self.assertRaises(ValueError):
                    analyze(iter(broken),root,expected=2,draws=10,seed=191_000_002)
