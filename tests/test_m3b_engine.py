"""Independent Python oracle on development streams for the browser/worker engine."""
import gzip
import io
import json
import random
import subprocess
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path

from divide_rule.game import payoffs, OFFERS
from divide_rule.learning import binary, supplier, update
from divide_rule.m3b_run import (BLOCKS, CFG, MARKETS, ENGINE, allocations, keys, run_jobs,
                                read_release, checkpoint, seal, shard, sha, validate)


def trio(seed, checkpoint=None):
    rng = [random.Random(seed+i) for i in range(3)]
    x, y, s = [0.]*30, [0.]*30, [0.]*15
    tape = []
    for t in range(8000):
        eps = .02+(.60-.02)*(1-t/8000)
        k = supplier(s,eps,rng[2].random)
        tape.append(k)
        a,b = binary(x,2*k,eps,rng[0].random), binary(y,2*k,eps,rng[1].random)
        left,right,profit = payoffs(OFFERS[k],a,b,.50)
        update(x,2*k+a,left,.08)
        update(y,2*k+b,right,.08)
        update(s,k,profit,.08)
        if t == 999 and checkpoint is not None:
            checkpoint((x,y,s),rng)
    choice = supplier(s,0,rng[2].random)
    return tape,s,choice,x,y,[[binary(q,2*k,0,r.random) for k in range(15)]
                               for q,r in zip([x,y],rng)]


def oracle(start,tape,seed,mode):
    x,y = list(start["qa"]),list(start["qb"])
    groups = [[[random.Random(seed+4*(15*i+k)+purpose) for purpose in range(4)]
               for k in range(15)] for i in range(2)]
    for t,k in enumerate(tape,1000):
        high = mode=="H"
        start_e,floor = (.9,.1) if high else (.6,.02)
        e = .27375 if mode=="K" else floor+(start_e-floor)*(1-t/8000)
        choices = []
        for i,q in enumerate((x,y)):
            gate,act,tie = [r.random() for r in groups[i][k][:3]]
            if gate < e:
                decision = act < .5
            elif q[2*k] == q[2*k+1]:
                decision = tie < .5
            else:
                decision = q[2*k] < q[2*k+1]
            choices.append(int(decision))
        rewards=payoffs(OFFERS[k],*choices,.5)
        for q,a,r in zip([x,y],choices,rewards):
            update(q,2*k+a,r,.08)
    frozen = [[int(groups[i][k][3].random()<.5 if q[2*k]==q[2*k+1] else q[2*k+1]>q[2*k])
               for k in range(15)] for i,q in enumerate((x,y))]
    return x,y,*frozen


class Branching(unittest.TestCase):
    def test_no_seed_collisions(self):
        allocations()
        seen={CFG["bootstrap_seed"]}
        for dev in (False,True):
            for b in range(BLOCKS):
                for i in range(8):
                    a,d,h,f=keys(b,i,dev)
                    for start,n in [(a,9),(d,3),(h,3),(f,120)]:
                        self.assertGreaterEqual(start,40_000_000)
                        self.assertTrue(seen.isdisjoint(range(start,start+n)))
                        seen.update(range(start,start+n))

    def test_all_dynamics_against_python(self):
        script = """
        const engine = require('./divide_rule/m3b_engine.js');
        const crypto = require('node:crypto');
        const pair=engine.trainPair(14,5,true,a=>crypto.createHash('sha256').update(a).digest('hex'));
        const start=engine.setup(14,5,true);
        const raw=JSON.stringify(start.live.checkpoint);
        const tapes={};
        for(const k of [6,9]) {
          tapes[k]={};
          for(const label of ['HL','KL','C','L','E','KE','KC','HE','HC']) {
            const t=label.slice(-1), tape=start.paths[k][t];
            tapes[k][t]=Array.from(tape);
            const branch=engine.branch(start.live.checkpoint,tape,k,start.bank,label.length>1?label[0]:"");
            if (JSON.stringify(branch)!==JSON.stringify(pair.forks[k][label])) throw Error('branch order');
          }
        }
        if (raw!==JSON.stringify(start.live.checkpoint)) throw Error('checkpoint mutated');
        console.log(JSON.stringify({pair,tapes}));
        """
        data=json.loads(subprocess.check_output(["node","-e",script]))
        p=data["pair"]
        cp=p["checkpoint"]
        def compare(qs,streams):
            self.assertEqual(qs,(cp["qa"],cp["qb"],cp["qs"]))
            for (seed,n),stream in zip(cp["cursors"],streams):
                fresh=random.Random(seed)
                for _ in range(n):
                    fresh.random()
                self.assertEqual(fresh.getstate(),stream.getstate())
        live,donor,panel,branch_seed=keys(14,5,True)
        tape,qs,choice,x,y,actions=trio(live,compare)
        self.assertEqual(tape,[int(c,16) for c in p["history"]])
        self.assertEqual((qs,choice,x,y,*actions),tuple(p["live"][name] for name in
                         ("qs","choice","qa","qb","a","b")))
        background=trio(donor)[0]
        self.assertEqual(background,[int(c,16) for c in p["donor"]])
        self.assertEqual(trio(panel)[1:3],(p["panelValues"],p["panelChoice"]))
        for k in (6,9):
            seq=data["tapes"][str(k)]
            self.assertEqual(Counter(seq["E"]),Counter(seq["L"]))
            self.assertEqual(seq["C"][1000:],seq["E"][1000:])
            self.assertEqual(seq["C"][:2000],seq["L"][:2000])
            for tag, schedule in seq.items():
                self.assertEqual(len(schedule),7000)
                self.assertEqual(schedule[3000:],background[4000:])
                self.assertEqual(schedule[1000:2000],background[2000:3000])
                self.assertEqual([schedule[:1000].count(k),schedule[2000:3000].count(k)],
                                 CFG["doses"][tag])
                self.assertEqual(sha(bytes(schedule)),p["schedules"][str(k)][tag]["digest"])
                for mode in ("","K","H"):
                    row=p["forks"][str(k)][mode+tag]
                    expected=oracle(cp,schedule,branch_seed,mode)
                    self.assertEqual(expected,(row["qa"],row["qb"],row["a"],row["b"]))

    def test_resume_and_isolation(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            partial,whole=Path(tmp)/"partial",Path(tmp)/"whole"
            run_jobs(partial,"dev",1,1,dev=True)
            first=checkpoint(partial,0)
            before=first.stat().st_mtime_ns
            with self.assertRaises(FileNotFoundError):
                seal(partial,partial,"dev",2,dev=True)
            self.assertFalse((partial/"training-lock.json").exists())
            for place,workers in ((partial,1),(whole,2)):
                run_jobs(place,"dev",2,workers,dev=True)
                seal(place,place,"dev",2,dev=True)
            self.assertEqual(before,first.stat().st_mtime_ns)
            for name in ("training-lock.json",shard(0)):
                self.assertEqual((whole/name).read_bytes(),(partial/name).read_bytes())
            records=list(read_release(partial,"dev",2,dev=True))
            self.assertEqual(sum(p["decisions"] for r in records for p in r["pairs"]),2*MARKETS)
            with self.assertRaises(ValueError):
                list(read_release(whole,"dev",2,dev=False))
            records[0]["pairs"][0]["forks"]["6"]["KE"]["qa"][0]+=1
            with self.assertRaisesRegex(ValueError,"constant"):
                validate(records[0],"dev",0,True)
            (partial/shard(0)).write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                list(read_release(partial,"dev",2,dev=True))
            first.write_bytes(gzip.compress(b'{}\n'))
            with self.assertRaises((KeyError,ValueError)):
                run_jobs(partial,"dev",2,1,dev=True)
