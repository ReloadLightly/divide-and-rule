"""Independent offline learner and round-by-round reader on disjoint streams."""
import base64
import json
import subprocess
import unittest

from divide_rule.m3_design import seeds, rotations
from divide_rule.m3_train import train_block, population, play


class TestViewer(unittest.TestCase):
    def test_browser_reconstruction(self):
        b = 27
        record, tape = train_block(b, development=True)
        events = []
        def trace(t,i,j,k,a,c,ra,rb,rs,qa,qb,qs):
            if i == 5 and t % 13 == 0:
                events.append([j,k,a,c,ra,rb,rs,*qa[2*k:2*k+2],*qb[2*k:2*k+2],qs[k]])
        play(population(seeds(b,True),"B"), rotations(b,True), trace=trace)
        script = """
        const verify=require("./scripts/check_m3_viewer.cjs");
        const assert=require("node:assert/strict");
        const {record,tape,events}=JSON.parse(require('node:fs').readFileSync(0,"utf8"));
        verify(record,Buffer.from(tape,"base64"),true);
        const run=require("./divide_rule/m3_engine.js").reconstruct(record.block,"B",5,30000000);
        const results=run.rows.filter((_,t)=>t%13===0).map(({j,k,live,qs})=>
          [j,k,live.action>>1,live.action%2,live.buyer,live.buyer,live.profit,...live.values,qs]);
        assert.deepEqual(results,events);
        """
        subprocess.run(["node","-e",script], text=True, check=True,
                       input=json.dumps(dict(record=record, tape=base64.b64encode(tape).decode(),
                                             events=events)))
