// Independent buyer-only calculation of every intermediate table commitment.
// Use the M3 browser RNG with a separate update loop and explicit binary encoding.
"use strict";
const {createHash}=require("node:crypto");
const {readFileSync}=require("node:fs");
const {gunzipSync}=require("node:zlib");
const {Stream,menu}=require("../divide_rule/m3_engine.js");
const digest=payload=>createHash("sha256").update(payload).digest("hex");
const seal=JSON.parse(readFileSync("results/m3/training-lock.json"));
const times=[400,1000,2000,4000,8000];
const headers="block,"+times.join(",");
const lines=readFileSync("results/m3-retrospective/table_hashes.csv","utf8").trim().split("\n");
if(lines.shift()!==headers || lines.length!==800) throw Error("Incomplete retrospective commitments");

function act(u,q,k,eps) {
  if(u.draw()<eps || q[k]===q[k+1]) return Number(u.draw()<.5);
  return Number(q[k]<q[k+1]);
}

function check(block,history){
  const records=times.map(()=>Buffer.alloc(4*8*60*8));
  let pos=0;
  for(let a=0;a<4;a++){
    const start=20_000_000+block*128+(a>1?24:0);
    const tape=history.subarray((a%2)*64000);
    for(let i=0;i<8;i++){
      const u=new Stream(start+i), v=new Stream(start+i+8);
      const x=new Float64Array(30), y=new Float64Array(30);
      let t=0;
      for(let j=0;j<times.length;j++){
        for(;t<times[j];t++){
          const k=tape[t*8+i], z=2*k, eps=.02+(.60-.02)*(1-t/8000);
          const left=act(u,x,z,eps), right=act(v,y,z,eps);
          const r=(left*menu[k][0]+right*menu[k][1])/2 || 1000;
          x[z+left]+=.08*(r-x[z+left]);
          y[z+right]+=.08*(r-y[z+right]);
        }
        for(let k=0;k<30;k++){
          records[j].writeDoubleLE(x[k],pos+8*k);
          records[j].writeDoubleLE(y[k],pos+8*(k+30));
        }
      }
      pos+=60*8;
    }
  }
  if(lines[block]!==[block,...records.map(digest)].join(","))throw Error("Table mismatch at "+block);
}

for(let b=0;b<800;b+=100){
  const fname="histories/"+String(b).padStart(4,"0")+".bin.gz";
  const file=readFileSync("results/m3/"+fname);
  if(digest(file)!==seal.sha256[fname])throw Error("Unsealed M3 tape");
  const shard=gunzipSync(file);
  for(let i=0;i<100;i++)check(b+i,shard.subarray(i*128000,(i+1)*128000));
  console.log("Verified tables through block "+(b+99));
}
console.log("All 4,000 table digests match the independent reconstruction.");
