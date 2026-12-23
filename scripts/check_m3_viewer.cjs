// Cross-language validation after the seal. Independently reconstruct entire
// offer streams and terminal action values, without using stored actions as inputs.
"use strict";
const {readFileSync}=require("node:fs"), {gunzipSync}=require("node:zlib");
const {join}=require("node:path");
const {createHash}=require("node:crypto");
const {reconstruct}=require("../divide_rule/m3_engine.js");

function check(ok, where) {
  if (!ok) throw Error("M3 viewer mismatch at "+where);
}
function equal(a,b) {
  return a.length===b.length && a.every((x,i)=>x===b[i]);
}

function verify(data,tapes,dev=false) {
  const b=data.block;
  for (const id of "ABH") {
    const run=reconstruct(b,id,-1,dev ? 30000000 : 20000000);
    const src=data.arms[id];
    if (id!=="H") {
      const start=id==="A" ? 0 : 64000;
      check(equal(run.history,tapes.subarray(start,start+64000)), [b,id,"chronology"]);
    }
    check(equal(run.choices,src.choices),[b,id,"suppliers"]);
    run.sellers.forEach((s,i)=>check(equal(s.q,src.qs[i]),[b,id,i,"profit Q"]));
    function compare(arm,pairs,codes) {
      const frozen=data.arms[arm];
      pairs.forEach((p,i)=>{
        check(equal(p.left.q,frozen.qa[i]) && equal(p.right.q,frozen.qb[i]),[b,arm,i,"buyer Q"]);
        check(codes[i].every((v,k)=>v===2*frozen.a[i][k]+frozen.b[i][k]),[b,arm,i,"freeze"]);
      });
    }
    compare(id,run.live,run.donor);
    if (run.replay) compare(id==="A" ? "C" : "D",run.replay,run.recipient);
  }
}

function main(root) {
  const read=name=>readFileSync(join(root,name));
  const lock=JSON.parse(read("training-lock.json"));
  check(lock.blocks===800 && lock.markets===256000000,"training seal");
  function load(name) {
    const bytes=read(name);
    check(createHash("sha256").update(bytes).digest("hex")===lock.sha256[name],name);
    return gunzipSync(bytes);
  }
  const policies=load("policies.jsonl.gz");
  let start=0, tape;
  for (let b=0;b<800;b++) {
    if (b%100===0) {
      tape=load("histories/"+String(b).padStart(4,"0")+".bin.gz");
      check(tape.length===12800000,b);
    }
    const end=policies.indexOf(10,start), data=JSON.parse(policies.subarray(start,end));
    check(b===data.block,b);
    start=end+1;
    verify(data,tape.subarray(b%100*128000,(b%100+1)*128000));
    if ((b+1)%100===0) console.log("Reconstructed "+(b+1)+" of 800 blocks");
  }
  check(start===policies.length,"record count");
  console.log("Exactly matched all 102,400,000 chronological offers, terminal Q tables and frozen decisions.");
}

if (require.main===module) main(process.argv[2]||"results/m3");
module.exports=verify;
