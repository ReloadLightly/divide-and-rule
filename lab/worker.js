"use strict";
const crypto=require("node:crypto"),readline=require("node:readline");
function hash(q) {
  const sha=crypto.createHash("sha256");
  for(const x of [q.x,q.y,q.s]) sha.update(Buffer.from(x.buffer,x.byteOffset,x.byteLength));
  return sha.digest("hex");
}
if(require.main===module) {
  const id=process.argv[2];
  if(!/^m[1-9][0-9]*$/.test(id) || require("node:os").endianness()!=="LE") throw Error("study/platform");
  const study=require("./"+id+".js"), cfg=require("../configs/lab/"+id+".json");
  readline.createInterface({input:process.stdin}).on("line",line=>{
    const {block:b,development}=JSON.parse(line);
    process.stdout.write(JSON.stringify({block:b,development,...study.block(cfg,b,development,hash)})+"\n");
  });
}
module.exports=hash;
