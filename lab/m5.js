// Two populations see each market. Exactly one supplies the realized profit.
// A mask is in the recipient's coordinates, e.g. 010 is linked in epoch 2.
"use strict";
const m5 = (() => {
  const c=typeof module==="undefined"?simulation:require("./kernel.js");
  const {T,eps,tapes,state,clone,assert,key,sell,act,second,trade,update,values}=c;
  const indices=n=>Array.from({length:n},(_,i)=>i);
  const focus=i=>(i%8<4?6:9); // Used for presentation only.
  const binary=n=>n.toString(2).padStart(3,"0");
  function rotation(seed) {
    const w=new c.RNG(seed), out=new Uint8Array(8*T);
    let t=0;
    for(let cycle=0;cycle<T/8;cycle++){
      const p=c.shuffle(indices(8),w),labels=c.shuffle(indices(8),w);
      for(const shift of c.shuffle(indices(8),w)){
        for(let i=0;i<8;i++)out[8*t+i]=labels[(p[i]+shift)%8];
        t++;
      }
    }
    return out;
  }
  function setup(cfg,b,dev) {
    const base=i=>key(cfg,b,i,dev);
    const buyers=indices(16).map(i=>({buyers:tapes(base(i),60),ties:tapes(base(i)+76,2)}));
    const sellers=indices(8).map(j=>tapes(base(16+j)+60,16));
    return {cfg,buyers,sellers,order:rotation(base(16)+80)};
  }
  function empty(){
    return {buyers:indices(16).map(()=>state()),sellers:indices(8).map(()=>new Float64Array(15)),
            n:indices(8).map(()=>Array(15).fill(0)),
            offers:indices(8).map(()=>new Uint8Array(T)),
            actions:indices(16).map(()=>new Uint8Array(T)),past:indices(16).map(()=>[])};
  }
  function fork(u) {
    // Past observations are immutable. Never share value or counter arrays.
    const copy=x=>x.slice();
    return {buyers:u.buyers.map(clone),sellers:u.sellers.map(copy),n:u.n.map(copy),
            offers:u.offers.map(copy),actions:u.actions.map(copy),past:u.past.map(copy)};
  }
  function step(q,w,k,j,e) {
    const a=act(q.x,k,e,w,j), b=second(q.y,k,e,w,j);
    trade(q,k,a,b,false);
    return 2*a+b;
  }
  const earnings=c.offers.map(([x,y])=>[0,1950-y,1950-x,1950-x-y]);
  function prefs(q) {
    return c.offers.map((_,k)=>{
      const a=c.pref(values(q,k));return a<0?4:a;
    }).join("");
  }
  function advance(z,u,regime,epoch,leftDrives,trace) {
    const {buyers,sellers,order}=z, start=z.cfg.cuts[epoch], end=z.cfg.cuts[epoch+1];
    const counts=indices(8).map(()=>Array(15).fill(0));
    const profit=Array(16).fill(0), rr=Array(16).fill(0);
    for(let t=start;t<end;t++){
      const e=eps(t);
      for(let i=0;i<8;i++){
        const j=regime==="F"?i:order[t*8+i], seller=u.sellers[j];
        const k=sell(seller,e,sellers[j],t), visit=u.n[i][k]++;
        u.offers[i][t]=k; counts[i][k]++;
        // The same offer reaches two pairs. Neither observes the other pair.
        const x=step(u.buyers[i],buyers[i].buyers,k,visit,e);
        const y=step(u.buyers[i+8],buyers[i+8].buyers,k,visit,e);
        u.actions[i][t]=x;u.actions[i+8][t]=y;
        const p=earnings[k][x], q=earnings[k][y];
        profit[i]+=p;profit[i+8]+=q;rr[i]+=+(x===0);rr[i+8]+=+(y===0);
        update(seller,k,leftDrives?p:q);
        if(trace)trace(t,i,j,k,x,y,p,q,leftDrives,u);
      }
    }
    for(let i=0;i<16;i++)
      u.past[i].push({counts:counts[i%8],pref:prefs(u.buyers[i]),rr:rr[i],profit:profit[i]});
  }
  function finish(z,u,regime,i,hash) {
    const l=i%8, seller=regime==="F"?l:z.order[8*(T-1)+l];
    const B=u.buyers[i], q={x:B.x,y:B.y,s:u.sellers[seller]};
    const row={n:u.n[l],path:u.past[i],seller,policy:c.frozen(q,z.buyers[i]),
      v:values(q,focus(i)),choice:sell(q.s,0,z.sellers[seller],T)};
    if(hash){
      const blank=new Uint8Array(0),digest=x=>hash({x,y:blank,s:blank});
      Object.assign(row,{digest:hash(q),offerDigest:digest(u.offers[l]),actionDigest:digest(u.actions[i])});
    }
    return row;
  }
  function single(z,i,name,hash,trace) {
    const u=empty(), regime=name[0];
    for(let a=0;a<3;a++)advance(z,u,regime,a,(name[a+1]==="1")===(i<8),trace);
    return finish(z,u,regime,i,hash);
  }
  function population(z,regime,hash,reverse=false){
    const result=indices(16).map(()=>({}));
    function recurse(u,a,mask) {
      if(a===3){
        for(let i=0;i<16;i++)result[i][regime+binary(i<8?mask:7-mask)]=finish(z,u,regime,i,hash);
        return;
      }
      for(const bit of (reverse?[1,0]:[0,1])){
        const next=fork(u);
        advance(z,next,regime,a,bit===1);
        recurse(next,a+1,mask*2+bit);
      }
    }
    recurse(empty(),0,0);
    return result;
  }
  function block(cfg,b,dev,hash){
    const z=setup(cfg,b,dev);
    const f=population(z,"F",hash), r=population(z,"R",hash);
    const data=indices(16).map(i=>({k:focus(i),a:{...f[i],...r[i]}}));
    // Sort by assigned recipient mask for both cohorts.
    for(const row of data)row.a=Object.fromEntries(cfg.arms.map(name=>[name,row.a[name]]));
    const panel=indices(8).map(i=>{
      const {q,choice,policy}=c.original(key(cfg,b,24+i,dev));
      return {choice,policy,digest:hash(q)};
    });
    const blank=new Uint8Array(0);
    return {data,panel,rotation:hash({x:z.order,y:blank,s:blank})};
  }
  return {block,population,setup,empty,advance,fork,focus,single,rotation};
})();
if(typeof module!=="undefined")module.exports=m5;
