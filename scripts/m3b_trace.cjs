// Regenerate the three main counterfactual histories for selected illustrations.
const engine=require("../divide_rule/m3b_engine.js");
const crypto=require("node:crypto");
const rl=require("node:readline").createInterface({input:process.stdin});
rl.on("line",line=>{
  const {b,i,k,dev}=JSON.parse(line), prefix=[];
  const setup=engine.setup(b,i,dev,r=>{ if (r.round<=1000 && r.k===k) prefix.push(r); });
  const branches={};
  for (const name of ["C","E","L"]) {
    const tape=setup.paths[k][name], visits=prefix.slice();
    const out=engine.branch(setup.live.checkpoint,tape,k,setup.bank,"",r=>{
      if (r.k===k) visits.push(r);
    });
    const digest=crypto.createHash("sha256").update(tape).digest("hex");
    branches[name]={out,digest,visits};
  }
  console.log(JSON.stringify({checkpoint:setup.live.checkpoint,branches}));
});
