import csv
import json
import struct
import subprocess
import unittest
from pathlib import Path

from divide_rule.allocation import seeds
from divide_rule.h3_explorer import pack


class ViewerTest(unittest.TestCase):
    def test_browser_rotation_hashes(self):
        # Exercise all 51.2 million supplier assignments, independent of the agents.
        script = """
        const schedule = require('./divide_rule/h3_schedule.js');
        const {createHash} = require('node:crypto');
        const seeds = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
        for (let b=0;b<800;b++) {
          console.log(createHash('sha256').update(seeds[b]).update(schedule(b)).digest('hex'));
        }
        """
        maps = [json.dumps(seeds(i), sort_keys=True, separators=(",", ":")) for i in range(800)]
        output = subprocess.check_output(["node", "-e", script], input=json.dumps(maps), text=True)
        with Path("configs/h3-allocations.csv").open() as f:
            self.assertEqual(output.splitlines(), [r["sha256"] for r in csv.DictReader(f)])

    def test_policy_layout(self):
        arm = dict(a=[[i%2]*15 for i in range(8)], b=[[1]+[0]*14]*8,
                   visits=[[7900,100]+[0]*13]*8, recent=[[700,100]+[0]*13]*8,
                   choices=list(range(8)))
        data = pack({"arms": dict.fromkeys("ABCDH", arm)})
        self.assertEqual(len(data), 2088)
        for j in range(4):
            for i in range(8):
                k = 16+j*520+i*64
                a, b, *counts = struct.unpack_from("<32H",data,k)
                self.assertEqual((a,b), (32767*(i%2),1))
                self.assertEqual(counts,arm["visits"][i]+arm["recent"][i])
