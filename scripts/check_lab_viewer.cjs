// Verify the embedded reader itself, without importing its Node source.
"use strict";
const fs=require("node:fs"),zlib=require("node:zlib"),vm=require("node:vm");
const assert=require("node:assert/strict"),{createHash}=require("node:crypto");
const sid=process.argv[2], dev=process.argv.includes("--development");
const root=(dev?".lab-work/dev-":"results/lab/")+sid;
const html=fs.readFileSync(root+"/explorer.html","utf8");
const script=html.split("<script>")[1].split("</script>")[0];
const ctx=vm.createContext({atob});
vm.runInContext(script+"\nglobalThis.api={trajectories,reader,labRecord};",ctx,{timeout:10000});
const {trajectories,reader,labRecord}=ctx.api,{cfg}=labRecord;
const sha=x=>createHash("sha256").update(x).digest("hex");
assert.equal(cfg.id,sid);assert.equal(labRecord.development,dev);
assert.equal(labRecord.source,sha(fs.readFileSync("configs/lab/"+sid+".lock.json")));
const packed=Buffer.from(labRecord.packed,"base64");
let offset=0,n=0,seen=0;
const deep=process.argv.includes("--all"), first={};
const seal=dev?null:JSON.parse(fs.readFileSync(root+"/seal.json"));
function* blocks(){
  if(dev) {
    const line=zlib.gunzipSync(fs.readFileSync(root+"/00000.gz")).toString().trim().split("\n")[1];
    yield JSON.parse(line);return;
  }
  for(const [name,digest] of Object.entries(seal.shards)) {
    const buf=fs.readFileSync(root+"/"+name);
    assert.equal(sha(buf),digest);
    for(const line of zlib.gunzipSync(buf).toString().trim().split("\n"))yield JSON.parse(line);
  }
}
for(const record of blocks()){
  const b=record.block;assert.equal(b,seen++);
  if(sid==="m4") for(const [i,pair] of record.data.entries()){
    if(pair.k===5)continue;
    const state=name=>{
      const [r,a,s,h]=pair.a[name].v;
      return a>r&&h>s?"AA":a<r&&h<s?"RR":"other";
    };
    const x=state("active"),y=state("blind");
    if(x!==y&&x!=="other"&&y!=="other")first[x+" with credit"]??=[b,i];
  }
  for(const agent of record.panel) assert.equal(packed[offset++],agent.choice);
  for(const [i,row] of record.data.entries()) for(const name of cfg.arms) {
    const data=row.a[name],k=reader.focus(i,b);
    assert.equal(packed.readUInt32LE(offset).toString(4).padStart(15,"0"),data.policy);
    offset+=4;
    const example=Object.values(labRecord.examples).some(([z,q])=>z===b&&q===i);
    if(!deep && !example && !(b===0||b===cfg.blocks-1||b===Math.floor(cfg.blocks/2)))continue;
    if(!deep && !example && ![0,Math.floor(cfg.pairs/2),cfg.pairs-1].includes(i))continue;
    const result=trajectories.replay(b,i,name,k);
    assert.equal(result.policy,data.policy);
    assert.equal(result.score,record.panel.filter(p=>data.policy[p.choice]==="0").length);
    assert.equal(result.visits.length,data.n[k]);
    const last=result.all.at(-1);
    assert.equal(last.t,8000);assert.equal(last.n,data.n[k]);
    assert.deepEqual(Array.from(last.v.slice(0,4)),data.v.slice(0,4));
    if(last.v[4]!=null)assert.equal(last.v[4],data.v[4]);
    if(sid==="m4"){
      const sums=new Array(15).fill(0);
      let profit=0;
      for(const frame of result.all) {
        const {action,h}=frame,offers=[100,650,800,1100];
        const paid=(action>>1)*offers[h>>2]+(action&1)*offers[h%4];
        assert.equal(frame.reward,paid?paid/2:1000);
        assert.equal(frame.profit,paid?1950-paid:0);
        ++sums[h];profit+=frame.profit;
      }
      assert.deepEqual(sums,data.n);assert.equal(profit,data.profit);
      for(const [j,t] of cfg.landmarks.entries()){
        const f=result.all[t-1], [a,d,c,e]=f.v;
        const s=a===d||c===e?-1:2*(d>a)+(e>c);
        assert.deepEqual([f.n,s],data.path[j]);
      }
    }
    if(sid==="m5"){
      const opposite=name[0]+(7-parseInt(name.slice(1),2)).toString(2).padStart(3,"0");
      const peer=record.data[(i+8)%16].a[opposite];
      assert.equal(sha(Buffer.from(result.all.map(f=>f.h))),data.offerDigest);
      assert.equal(sha(Buffer.from(result.all.map(f=>f.action))),data.actionDigest);
      for(const [stage,[a,z]] of [[0,1552],[1552,5552],[5552,8000]].entries()){
        const own=name[stage+1]==="1";
        const linked=(own?data:peer).path[stage];
        const values=result.all.slice(a,z);
        const counts=Array(15).fill(0);
        let paid=0;
        for(const f of values) {
          ++counts[f.h];
          assert.ok(f.flag.endsWith(own?"Own":"Peer"));
          const offers=[100,650,800,1100],d=(f.action>>1)*offers[f.h>>2]+(f.action&1)*offers[f.h%4];
          assert.equal(f.reward,d?d/2:1000);
          paid+=d?1950-d:0;
          if(own)assert.equal(f.profit,d?1950-d:0);
        }
        assert.deepEqual(counts,data.path[stage].counts);
        assert.equal(paid,data.path[stage].profit);
        assert.equal(values.reduce((v,f)=>v+f.profit,0),linked.profit);
        const [x,y,r,s]=values.at(-1).v;
        assert.equal(String(x===y||r===s?4:2*(x<y)+(r<s)),data.path[stage].pref[k]);
      }
    }
    n++;
  }
}
assert.equal(seen,cfg.blocks);assert.equal(packed.length,offset);
if(sid==="m4") assert.deepEqual(JSON.parse(JSON.stringify(labRecord.examples)),first);
console.log(sid,seen,"panels and",seen*cfg.pairs*cfg.arms.length,"policies verified,",n,"viewer trajectories checked");
