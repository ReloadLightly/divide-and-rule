"use strict";
const reader = {
  title:"After the first sale",
  subtitle:"The buyers start with the same empty tables. Follow the profit update that changes which offers they see next.",
  labels:{
    active:"All profits credited",blind:"Focal credit masked",once:"First sale omitted",
    refusal:"First refusal",blindR:"First refusal · masked",
    base:"Base dose",early:"Early dose",late:"Late dose",earlyR:"Early · first refusal",
    lateR:"Late · first refusal",flatE:"Early · flat exploration",flatL:"Late · flat exploration"
  },
  details:{
    active:"Both sign first. The supplier learns from every market.",
    blind:"Both sign first. Focal supplier updates are skipped through round 1,000.",
    once:"The supplier skips just the first profit update after joint signing.",
    refusal:"Both refuse first. The supplier learns from every market.",
    blindR:"Both refuse first. Focal supplier updates are skipped through round 1,000.",
    base:"40 focal visits in each window, after the first sale.",
    early:"180 then 40 focal visits after the first sale.",
    late:"40 then 180 focal visits after the first sale.",
    earlyR:"180 then 40 focal visits after the initial refusal.",
    lateR:"40 then 180 focal visits after the initial refusal.",
    flatE:"Early schedule after the first sale. Exploration stays at 45%.",
    flatL:"Late schedule after the first sale. Exploration stays at 45%."
  },
  presets:[["Credit","active","blind"],["First event","active","refusal"],["Timing","early","late"],
           ["Flat clock","flatE","flatL"],["After refusal","earlyR","lateR"]],
  start:1000,
  focus:(i)=>m4.focal(i),
  simulate(cfg,b,i,dev,name,k,collect) {
    const z=m4.setup(cfg,b,i,dev);
    const {row}=m4.run(z,name,(t,h,a,d,p,q,n,e,forced)=>{
      const v=simulation.values(q,k);
      if(z.schedule[name]) v[4]=null;
      collect(t,h,a,d,p,v,e,forced?"Assigned":"");
    });
    return row.policy;
  }
};
