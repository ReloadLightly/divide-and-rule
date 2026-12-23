"use strict";
const reader=(()=>{
  const labels={},details={};
  const meaning=["Never","Late only","Middle only","Middle and late","Early only",
    "Early and late","Early and middle","Always"];
  for(const g of ["F","R"])for(let m=0;m<8;m++){
    const mask=m.toString(2).padStart(3,"0"),name=g+mask;
    labels[name]=(g==="F"?"Fixed":"Rotation")+" · "+meaning[m];
    details[name]=mask+" · A 1 links your cohort to supplier updates. Epochs end at rounds 1,552, 5,552 and 8,000.";
  }
  return {
    title:"When does feedback help?",
    subtitle:"Two pairs see each offer. Actions and buyer rewards are yours. Supplier S0–S7 learns the displayed profit from your pair (Own) or its counterpart (Peer).",
    labels,details,start:1553,focus:i=>m5.focus(i),
    presets:[["Middle vs edges","F010","F101"],["Full vs none","F111","F000"],
      ["Early vs late","F100","F001"],["Add middle","F111","F101"],
      ["Rotate","R010","R101"],["All linked","F111","R111"],["Replay","F000","R000"]],
    simulate(cfg,b,i,dev,name,k,collect){
      const z=m5.setup(cfg,b,dev);
      const row=m5.single(z,i,name,null,(t,lane,seller,h,x,y,p,q,leftDrives,u)=>{
        if(lane!==i%8)return;
        const own=leftDrives===(i<8), code=i<8?x:y, pair=u.buyers[i];
        const v=[pair.x[2*k],pair.x[2*k+1],pair.y[2*k],pair.y[2*k+1],u.sellers[seller][k]];
        collect(t+1,h,code>>1,code&1,leftDrives?p:q,v,simulation.eps(t),
                "S"+seller+" · "+(own?"Own":"Peer"));
      });
      return row.policy;
    }
  };
})();
if(typeof document!=="undefined"){
  const help=document.createElement("p");
  help.textContent="Pair slots 0–7 have counterparts 8–15 in the same order. For the counterpart on the identical offers, switch all three bits too. The supplier value follows the current supplier, which can change at every round under rotation. The initial tracked offer is a display choice. CSV assignment labels give the supplier and source of its profit.";
  document.querySelector("footer details").insertBefore(help,document.getElementById("source"));
}
