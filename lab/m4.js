// Tied first decisions, then adaptive or response-independent exposure.
"use strict";
const m4 = (() => {
  const c=typeof module==="undefined"?simulation:require("./kernel.js");
  const {T,RNG,key,assert,shuffle,equal}=c;
  const focal=i=>i<8?6:i<16?9:5;
  function paths(seed,k) {
    const r=new RNG(seed+81), common=new Uint8Array(T);
    common[0]=k;
    for(let t=1;t<T;t++) common[t]=Math.floor(15*r.draw());
    const ranks=new RNG(seed+82), fill=new RNG(seed+83);
    const other=()=>{ const m=Math.floor(14*fill.draw());return m+(m>=k); };
    const swaps=Array.from({length:140},other), positions=[];
    for(const offset of [1,3001]) {
      const idx=shuffle(Array.from({length:1000},(_,i)=>offset+i),ranks);
      positions.push(idx.slice(40,180));
      for(let j=0;j<1000;j++) {
        const t=idx[j];
        if(j<40) common[t]=k;
        else if(j<180) common[t]=swaps[j-40];
        else if(common[t]===k) common[t]=other();
      }
    }
    const early=common.slice(), late=common.slice();
    for(const t of positions[0]) early[t]=k;
    for(const t of positions[1]) late[t]=k;
    return {base:common,early,late,earlyR:early,lateR:late,flatE:early,flatL:late};
  }
  function setup(cfg,b,i,dev) {
    const seed=key(cfg,b,i,dev), k=focal(i);
    // Clone the complete first-market state. In the blind cells profit goes
    // uncredited at this offer only. Both buyers always get the actual reward.
    const sale=c.state(), refusal=c.state();
    c.trade(sale,k,1,1); c.trade(refusal,k,0,0);
    return {cfg,k,seed,sale,refusal,w:c.bank(seed),schedule:paths(seed,k)};
  }
  function run(z,arm,trace) {
    const {cfg,k,w}=z, path=z.schedule[arm], flat=arm.startsWith("flat");
    const initial=+(arm!=="refusal" && !arm.endsWith("R"));
    const q=c.clone(initial?z.sale:z.refusal), n=Array(15).fill(0);
    const blind=arm.startsWith("blind");
    if(path || blind || arm==="once") q.s[k]=0;
    n[k]=1;
    let profit=initial*(1950-c.paid(k,1,1)), sales=initial, joint=initial;
    let repeated=0, first=0, again=0, streak=1-initial, pos=0;
    const pathStats=[];
    if(trace) trace(1,k,initial,initial,profit,q,1,c.eps(0),true);
    for(let t=1;t<T;t++) {
      const e=flat?.45:c.eps(t);
      const h=path?path[t]:c.sell(q.s,e,w.supplier,t-1);
      const j=n[h]++-(h===k);
      const a=c.act(q.x,h,e,w.buyers,j), b=c.second(q.y,h,e,w.buyers,j);
      const p=c.trade(q,h,a,b,!path && !(blind && t<1000 && h===k));
      profit+=p;
      if(h===k) {
        if(t===1) repeated=1;
        sales+=+(a+b>0); joint+=a*b;
        const pref=c.pref(c.values(q,k));
        streak=pref===0?streak+1:0;
        if(!first && streak===20) first=t+1;
        if(first && pref===3) again=1;
      }
      if(trace) trace(t+1,h,a,b,p,q,n[h],e,false);
      if(t+1===cfg.landmarks[pos]) {
        pathStats.push([n[k],c.pref(c.values(q,k))]); ++pos;
      }
    }
    const choice=path?-1:c.sell(q.s,0,w.supplier,T-1);
    const row={n,policy:c.frozen(q,w),choice,profit,sales,joint,repeated,first,again,
               v:c.values(q,k),path:pathStats};
    return {q,row};
  }
  function pair(cfg,b,i,dev,hash,order=cfg.arms) {
    const z=setup(cfg,b,i,dev), a={}, flat=[];
    for(const arm of order) {
      const {q,row}=run(z,arm);
      a[arm]={...row,digest:hash(q)};
      if(arm.startsWith("flat")) flat.push(q);
    }
    assert(equal(a.early.n,a.late.n) && equal(a.flatE.n,a.flatL.n),"dose");
    assert(equal(flat[0].x,flat[1].x) && equal(flat[0].y,flat[1].y) &&
      a.flatE.policy===a.flatL.policy && a.flatE.profit===a.flatL.profit,"invariance");
    return {k:z.k,a};
  }
  function block(cfg,b,dev,hash) {
    const data=Array.from({length:cfg.pairs},(_,i)=>pair(cfg,b,i,dev,hash));
    const panel=Array.from({length:cfg.panel},(_,i)=>{
      const {choice,q,policy}=c.original(key(cfg,b,24+i,dev));
      return {choice,policy,digest:hash(q)};
    });
    return {data,panel};
  }
  return {setup,run,pair,block,paths,focal};
})();
if(typeof module!=="undefined") module.exports=m4;
