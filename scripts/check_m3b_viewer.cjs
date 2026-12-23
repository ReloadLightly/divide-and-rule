// Verify the numerical engine actually shipped inside the offline reader.
// Recreate every JSONL line from its block ID and compare its complete bytes.
// This tests the viewer against the seal. It reuses the viewer's learner.
// The independent Python implementation lives in check_m3b.py.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const {createHash} = require("node:crypto");
const {createGunzip} = require("node:zlib");
const {pipeline} = require("node:stream/promises");
const {parseArgs} = require("node:util");
const {Worker, isMainThread, parentPort, workerData} = require("node:worker_threads");

const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const shardName = first => "raw/"+String(first).padStart(4,"0")+".jsonl.gz";

function loadEngine(html) {
  const matches = Array.from(html.matchAll(/<script id="engine">([\s\S]*?)<\/script>/g));
  assert.equal(matches.length, 1, "expected one embedded M3b engine");
  // In a fresh JS realm the browser path sees neither module nor require.
  const realm = vm.createContext(vm.constants?.DONT_CONTEXTIFY);
  const api = vm.runInContext(matches[0][1]+"\n;api3b", realm, {filename:"explorer.html/engine"});
  assert.equal(typeof api.trainPair, "function");
  const design = fs.readFileSync(join(__dirname, "../configs/m3b.json"), "utf8");
  assert.deepEqual(JSON.parse(JSON.stringify(api.cfg)), JSON.parse(design), "embedded configuration");
  return api;
}

function reconstruct(api, block, source, dev) {
  const pairs = Array.from({length:8}, (_, i) => api.trainPair(block, i, dev, sha));
  const panel = pairs.map(pair => pair.panelChoice);
  return Buffer.from(JSON.stringify({source, block, pairs, panel})+"\n");
}

async function verifyShard(root, lock, api, first, dev=false) {
  const name = shardName(first);
  const compressed = createHash("sha256");
  const last = Math.min(first+50, lock.blocks);
  let b = first;
  await pipeline(
    fs.createReadStream(join(root, name)),
    async function* hash(stream) {
      for await (const bytes of stream) {
        compressed.update(bytes);
        yield bytes;
      }
    },
    createGunzip(),
    async function lines(stream) {
      // Keep at most one partial block. Preserve the exact LF in each digest.
      let parts = [];
      for await (const bytes of stream) {
        let start = 0;
        while (start < bytes.length) {
          const end = bytes.indexOf(10, start);
          if (end < 0) {
            parts.push(bytes.subarray(start));
            break;
          }
          parts.push(bytes.subarray(start, end+1));
          const line = Buffer.concat(parts);
          parts = [];
          start = end+1;
          assert.ok(b < last, "extra block in "+name);
          assert.equal(sha(line), lock.checkpoint_sha256[b], "changed checkpoint "+b);
          const rebuilt = reconstruct(api, b, lock.source, dev);
          if (!line.equals(rebuilt)) {
            let j = 0;
            while (j < line.length && line[j] === rebuilt[j]) j++;
            throw Error("Viewer mismatch in block "+b+" at byte "+j);
          }
          b++;
        }
      }
      assert.equal(parts.length, 0, "partial block in "+name);
    });
  assert.equal(compressed.digest("hex"), lock.sha256[name], "compressed archive "+name);
  assert.equal(b, last, "missing blocks in "+name);
  return last-first;
}

async function worker({root, lock, html, starts}) {
  const api = loadEngine(html);
  for (const first of starts) {
    parentPort.postMessage(await verifyShard(root, lock, api, first));
  }
}

async function main() {
  const {values, positionals} = parseArgs({
    options:{root:{type:"string"}, workers:{type:"string", default:"2"}},
    allowPositionals:true
  });
  assert.ok(positionals.length <= 1 && !(values.root && positionals.length), "unexpected archive path");
  const root = values.root || positionals[0] || "results/m3b";
  const count = Number(values.workers);
  assert.ok(Number.isInteger(count) && count >= 1 && count <= 16, "use 1 to 16 workers");
  const html = fs.readFileSync(join(root, "explorer.html"), "utf8");
  const lock = JSON.parse(fs.readFileSync(join(root, "training-lock.json")));
  const source = fs.readFileSync(join(__dirname, "../configs/m3b-lock.json"));
  assert.equal(lock.source, sha(source), "protocol digest");
  assert.equal(lock.blocks, 800);
  assert.equal(lock.markets, 960000000);
  assert.equal(lock.checkpoint_sha256.length, 800);
  const shards = Array.from({length:16}, (_, i) => 50*i);
  assert.deepEqual(Object.keys(lock.sha256).sort(), shards.map(shardName));
  const t0 = Date.now();
  let verified = 0;
  const pool = Array.from({length:count}, (_, i) => {
    const starts = shards.filter((_, j) => j%count === i);
    return new Worker(__filename, {workerData:{root, lock, html, starts}});
  });
  try {
    await Promise.all(pool.map(w => new Promise((resolve, reject) => {
      w.on("message", n => {
        verified += n;
        console.log("Viewer verified "+verified+"/800 blocks in "+Math.round((Date.now()-t0)/1000)+"s");
      });
      w.once("error", reject);
      w.once("exit", code => code ? reject(Error("Viewer worker exit "+code)) : resolve());
    })));
  } finally {
    await Promise.all(pool.map(w => w.terminate()));
  }
  assert.equal(verified, 800);
  console.log("All 6,400 pairs matched byte for byte, including 38,400 schedule digests, "+
              "115,200 branches, live and donor histories, checkpoints, trajectories and panels.");
}

if (require.main === module) {
  (isMainThread ? main() : worker(workerData)).catch(error => {
    console.error(error);
    process.exitCode = 1;
  });
}
module.exports = {loadEngine, verifyShard};
