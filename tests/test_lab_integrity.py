"""Cross-generation parity and adversarial checks. Never run a production allocation."""
from hashlib import sha256
from fractions import Fraction
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from divide_rule import m3_train
from divide_rule.game import OFFERS, payoffs
from lab import archive, audit, reference


class HistoricalOrder(unittest.TestCase):
    def test_unequal_sharing_counterexample(self):
        gain = Fraction(2, 25)
        for share in map(lambda j: Fraction(j, 100), range(51)):
            for offer in OFFERS:
                x, y = offer
                a, b, _ = payoffs(offer, 1, 0, share)
                c, d, _ = payoffs(offer, 0, 1, share)
                self.assertEqual(gain*(a-b), gain*(1-2*share)*x)
                self.assertEqual(gain*(d-c), gain*(1-2*share)*y)
                after = [gain*v for v in (c, a, b, d)]
                if x == y:
                    self.assertEqual(reference.preference(after), 3 if share < .5 else -1)
                if share == .5:
                    self.assertNotEqual(reference.preference(after), 3)

    def test_joint_experience_is_necessary_under_equal_sharing(self):
        # Exhaust all histories up to eight visits with one joint profile
        # absent. Compare each signing entry to the OTHER buyer's refusal.
        for rewards in reference.REWARDS:
            for missing in (0, 3):
                states = [(0., 0., 0., 0.)]
                for _ in range(8):
                    following = []
                    for q in states:
                        for code in sorted({0, 1, 2, 3}-{missing}):
                            a, b = divmod(code, 2)
                            r, _ = rewards[code]
                            z = list(q)
                            for j in [a, 2+b]:
                                z[j] = .92*z[j]+.08*r
                            if missing == 0:
                                self.assertTrue(z[1] >= z[2] and z[3] >= z[0])
                            else:
                                self.assertTrue(z[1] <= z[2] and z[3] <= z[0])
                            self.assertNotEqual(reference.preference(z), missing)
                            following.append(z)
                    states = following

    def test_m3_untouched_and_node_every_update(self):
        # An entire development panel. The historical program advances in
        # round-major order. In the new one each trio is simulated separately.
        keys = [400000000+256*i for i in range(24, 32)]
        streams = {name: [key+j for key in keys]
                   for j, name in enumerate(("A", "B", "supplier"))}
        played = [sha256() for _ in keys]

        def collect(t, i, j, k, a, b, ra, rb, p, x, y, seller):
            self.assertEqual(i, j)
            self.assertEqual(ra, rb)
            played[i].update(struct.pack("<3B5d", k, a, b, ra, p, x[2*k+a], y[2*k+b], seller[k]))

        f, _ = m3_train.play(m3_train.population(streams, "A"), m3_train.FIXED, trace=collect)
        node = json.loads(subprocess.check_output(["node", "-e", """
          const c=require('./lab/kernel.js'), hash=require('./lab/worker.js'),
            {createHash}=require('node:crypto'), keys=JSON.parse(process.argv[1]);
          console.log(JSON.stringify(keys.map(seed=>{
            const history=createHash('sha256'), buf=Buffer.alloc(43);
            const {q,choice,policy}=c.original(seed,(t,k,a,b,p,q)=>{
              const paid=c.paid(k,a,b);
              buf[0]=k;buf[1]=a;buf[2]=b;
              [paid?paid/2:1000,p,q.x[2*k+a],q.y[2*k+b],q.s[k]].forEach(
                (v,j)=>buf.writeDoubleLE(v,3+j*8));
              history.update(buf);
            });
            return [history.digest("hex"),{choice,policy,digest:hash(q)}];
          })));
        """, json.dumps(keys)]))
        for i, key in enumerate(keys):
            self.assertEqual(played[i].hexdigest(), node[i][0])
            policy = "".join(str(2*a+b) for a, b in zip(f["a"][i], f["b"][i], strict=True))
            state = reference.digest(f["qa"][i], f["qb"][i], f["qs"][i])
            expected = dict(digest=state, policy=policy, choice=f["choices"][i])
            self.assertEqual(node[i][1], expected)
            self.assertEqual(reference.original(key), expected)


class RecordIntegrity(unittest.TestCase):
    def test_global_reservations(self):
        occupied = [(0, 200000000)]
        for p in sorted(Path("configs/lab").glob("m*.lock.json")):
            record = json.loads(p.read_bytes())
            c = archive.config(record["study"])
            self.assertEqual(archive.source(c), audit.fingerprint(p))
            reserved = []
            for s in [c["seed"], c["seed"]+10**8]:
                reserved.append([s, s+8192*c["blocks"]])
            reserved.append([c["bootstrap"], c["bootstrap"]+1])
            self.assertEqual(record["reserved"], reserved)
            for a, b in reserved:
                self.assertTrue(0 <= a < b <= 2**32)
                self.assertTrue(all(x >= b or y <= a for x, y in occupied))
                occupied.append((a, b))
            self.assertTrue(0 < c["pairs"] <= 24 and c["panel"] == 8)

    def test_damaged_seal_shard_or_receipt_fails_closed(self):
        c = archive.config("m4")
        published = Path("results/lab/m4")
        raw = (published/"seal.json").read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            records = lambda: next(archive.records(c, out))
            with self.assertRaises(FileNotFoundError):
                records()
            seal = out/"seal.json"
            info = json.loads(raw)
            info["hashes"].pop()
            seal.write_bytes(archive.encode(info))
            with self.assertRaisesRegex(ValueError, "invalid seal"):
                records()
            seal.write_bytes(raw)
            first = out/next(iter(info["shards"]))
            first.parent.mkdir()
            first.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "shard corruption"):
                records()
            first.write_bytes((published/first.relative_to(out)).read_bytes())
            self.assertEqual(records()["block"], 0)
            receipt = out/"receipt"
            receipt.write_text("token-from-earlier-implementation")
            with self.assertRaisesRegex(ValueError, "invalid audit checkpoint"):
                audit.replay(("m4", records(), receipt, "changed"))
            self.assertEqual(receipt.read_text(), "token-from-earlier-implementation")


if __name__ == "__main__":
    unittest.main()
