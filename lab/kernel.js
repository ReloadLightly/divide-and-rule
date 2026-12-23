// Shared by Node training workers and the offline reader. Binary64 throughout.
"use strict";
const simulation = (() => {
  const {Stream: RNG, menu: offers} = typeof module === "undefined" ? {Stream, menu}
    : require("../divide_rule/m3_engine.js");
  const T=8000, gain=.08;
  const eps=t=>.02+(.60-.02)*(1-t/T);
  const zero=n=>new Float64Array(n);
  const state=()=>({x:zero(30),y:zero(30),s:zero(15)});
  const clone=q=>({x:q.x.slice(),y:q.y.slice(),s:q.s.slice()});
  function assert(test,why) { if(!test) throw new Error(why); }
  function greedy(q,i,u) { return +(q[i]===q[i+1] ? u<.5 : q[i+1]>q[i]); }
  function historical(q,i,e,r) {
    return r.draw()<e || q[i]===q[i+1] ? +(r.draw()<.5) : +(q[i+1]>q[i]);
  }
  function originalSeller(q,e,r) {
    if(r.draw()<e) return Math.floor(15*r.draw());
    let best=0,n=1;
    for(let i=1;i<15;i++) {
      if(q[i]>q[best]) {best=i;n=1;}
      else if(q[i]===q[best] && r.draw()<1/(++n)) best=i;
    }
    return best;
  }
  function update(q,i,r) { q[i]+=gain*(r-q[i]); }
  function paid(k,a,b) { return offers[k][0]*a+offers[k][1]*b; }
  function trade(q,k,a,b,credit=true) {
    const p=paid(k,a,b), r=p?p/2:1000, profit=p?1950-p:0;
    update(q.x,2*k+a,r); update(q.y,2*k+b,r);
    if(credit) update(q.s,k,profit);
    return profit;
  }
  // Exact historical conditional draw order, including the freeze gate.
  function original(seed,trace) {
    const l=new RNG(seed),r=new RNG(seed+1),s=new RNG(seed+2),q=state();
    for(let t=0;t<T;t++) {
      const e=eps(t),k=originalSeller(q.s,e,s);
      const a=historical(q.x,2*k,e,l), b=historical(q.y,2*k,e,r);
      const profit=trade(q,k,a,b);
      if(trace) trace(t,k,a,b,profit,q);
    }
    const choice=originalSeller(q.s,0,s);
    const policy=offers.map((_,k)=>2*historical(q.x,2*k,0,l)+historical(q.y,2*k,0,r)).join("");
    return {choice,policy,q};
  }
  // Each tape is a prefix of an infinite stream, extended on demand. Four
  // independent columns per row. The uniform action also resolves a greedy tie.
  class Tape {
    constructor(seed) { this.stream=new RNG(seed); this.data=zero(64); this.used=0; }
    at(j) {
      if(j>=this.data.length) {
        const buf=zero(Math.max(j+1,this.data.length*2));
        buf.set(this.data); this.data=buf;
      }
      while(this.used<=j) this.data[this.used++]=this.stream.draw();
      return this.data[j];
    }
  }
  const tapes=(seed,n)=>Array.from({length:n},(_,i)=>new Tape(seed+i));
  function bank(seed) {
    return {buyers:tapes(seed,60),supplier:tapes(seed+60,16),ties:tapes(seed+76,3)};
  }
  function act(q,k,e,w,j) {
    return w[4*k].at(j)<e ? +(w[4*k+1].at(j)<.5) :
      greedy(q,k*2,w[4*k+1].at(j));
  }
  function second(q,k,e,w,j) {
    return w[4*k+2].at(j)<e ? +(w[4*k+3].at(j)<.5) :
      greedy(q,k*2,w[4*k+3].at(j));
  }
  function sell(q,e,w,t) {
    if(w[0].at(t)<e) return Math.floor(15*w[1].at(t));
    let best=0,n=1;
    for(let i=1;i<15;i++) {
      if(q[i]>q[best]) {best=i;n=1;}
      else if(q[i]===q[best] && w[i+1].at(t)<1/(++n)) best=i;
    }
    return best;
  }
  function frozen(q,w) {
    return offers.map((_,k)=>2*greedy(q.x,k*2,w.ties[0].at(k))+
      greedy(q.y,k*2,w.ties[1].at(k))).join("");
  }
  function values(q,k) {
    return [q.x[2*k],q.x[2*k+1],q.y[2*k],q.y[2*k+1],q.s[k]];
  }
  function pref(v) {
    return v[0]===v[1]||v[2]===v[3] ? -1 : 2*(v[1]>v[0])+(v[3]>v[2]);
  }
  function shuffle(list,r) {
    for(let n=list.length;n>1;n--) {
      const i=Math.floor(r.draw()*n);
      [list[n-1],list[i]]=[list[i],list[n-1]];
    }
    return list;
  }
  function equal(a,b) { return a.length===b.length && a.every((v,i)=>v===b[i]); }
  const key=(cfg,b,i,dev)=>cfg.seed+(dev?100000000:0)+8192*b+256*i;
  return {RNG,T,offers,eps,state,clone,assert,original,bank,act,second,sell,trade,
          paid,update,frozen,values,pref,shuffle,equal,key,originalSeller,historical,tapes,greedy};
})();
if(typeof module!=="undefined") module.exports=simulation;
