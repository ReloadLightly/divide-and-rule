// Same numerical kernel in the offline reader and the training workers.
// During production Node receives one block job at a time. No panel scoring here.
"use strict";
const api3b = (() => {
  const node = typeof module !== "undefined";
  const {Stream: RNG, menu: offers} = node ? require("./m3_engine.js") : {Stream, menu};
  const cfg = node ? require("../configs/m3b.json") : /*DESIGN*/null;
  const {checkpoint: cut, rounds: T, gain, focal} = cfg;
  const saveAt = new Set(cfg.landmarks);
  const bits = x=>Array.from(x);
  function check(ok, why) { if (!ok) throw Error(why); }
  function allocation(b,i,dev=false) {
    check(Number.isInteger(b) && b>=0 && b<cfg.blocks && Number.isInteger(i) && i>=0 && i<8, "identity");
    const j = 8*b+i, extra = dev ? cfg.development_offset : 0;
    return [cfg.live_seed+extra+64*j, cfg.donor_seed+extra+64*j,
            cfg.panel_seed+extra+64*j, cfg.fork_seed+extra+128*j];
  }
  function epsilon(t,schedule="") {
    if (schedule==="K") return cfg.constant;
    const [start,floor] = schedule==="H" ? cfg.high : cfg.standard;
    return floor+(start-floor)*(1-t/T);
  }
  function state(qa,qb,k) {
    const a=qa[k*2+1]-qa[2*k], b=qb[2*k+1]-qb[2*k];
    if (a===0 || b===0) return "tie";
    return (a>0?"A":"R")+(b>0?"A":"R");
  }
  class Track {
    constructor(k) {
      this.k=k; this.visits=0; this.streak=0; this.first=0; this.reversed=0; this.path=[];
    }
    observe(t,deal,x,y) {
      if (this.k===deal) {
        ++this.visits;
        const s=state(x,y,deal);
        this.streak=s==="RR" ? this.streak+1 : 0;
        if (!this.first && this.streak>=cfg.sustained) this.first=t+1;
        if (this.first && s==="AA") this.reversed=1;
      }
      if (saveAt.has(t+1)) {
        const u=2*this.k;
        this.path.push([t+1,x[u+1]-x[u],y[u+1]-y[u],this.visits]);
      }
    }
    record() {
      return {visits:this.visits,first:this.first,reversed:this.reversed,path:this.path};
    }
  }

  // Cursor plus initial seed is a lossless, resumable encoding of the RNG state.
  class Learner {
    constructor(seed,n) {
      this.seed=seed; this.stream=new RNG(seed); this.draws=0; this.q=new Float64Array(n);
    }
    draw() { ++this.draws; return this.stream.draw(); }
    buy(k,e) {
      if (this.draw()<e || this.q[k]===this.q[k+1]) return +(this.draw()<.5);
      return +(this.q[k+1]>this.q[k]);
    }
    sell(e) {
      if (this.draw()<e) return Math.floor(15*this.draw());
      let best=0, ties=1;
      for (let k=1;k<15;k++) {
        if (this.q[k]>this.q[best]) { best=k; ties=1; }
        else if (this.q[k]===this.q[best] && this.draw()<1/(++ties)) best=k;
      }
      return best;
    }
  }
  function settle(x,y,q,k,a,b) {
    const paid=offers[k][0]*a+offers[k][1]*b;
    const r=paid ? paid*cfg.sharing : 1000;
    const profit=paid ? 1950-paid : 0;
    x[2*k+a]+=gain*(r-x[2*k+a]);
    y[2*k+b]+=gain*(r-y[2*k+b]);
    if (q) q[k]+=gain*(profit-q[k]);
    return r;
  }
  function observe(hook,t,k,a,b,r,x,y,e,q) {
    const u=2*k, paid=offers[k][0]*a+offers[k][1]*b;
    hook({round:t+1,k,a,b,r,profit:paid ? 1950-paid : 0,epsilon:e,
          qa:[x[u],x[u+1]],qb:[y[u],y[u+1]],qs:q ? q[k] : null});
  }
  function trio(seed,kind,hook) {
    const left=new Learner(seed,30), right=new Learner(seed+1,30), seller=new Learner(seed+2,15);
    const x=left.q, y=right.q, q=seller.q, live=kind==="live";
    const tape=new Uint8Array(T), tracks=focal.map(k=>new Track(k));
    let checkpoint;
    for (let t=0;t<T;t++) {
      const e=epsilon(t), k=seller.sell(e);
      const a=left.buy(2*k,e), b=right.buy(2*k,e);
      const r=settle(x,y,q,k,a,b);
      tape[t]=k;
      if (hook) observe(hook,t,k,a,b,r,x,y,e,q);
      if (live && t+1===cut) {
        checkpoint={steps:cut,qa:bits(x),qb:bits(y),qs:bits(q),
                    cursors:[left,right,seller].map(z=>[z.seed,z.draws]),
                    initial:focal.map(k=>state(x,y,k))};
      }
      if (live && t>=cut) for (const track of tracks) track.observe(t,k,x,y);
    }
    const choice=seller.sell(0);
    if (!live) return {tape,choice,qs:bits(q)};
    const out={qa:bits(x),qb:bits(y),qs:bits(q),choice,
               a:offers.map((_,k)=>left.buy(2*k,0)), b:offers.map((_,k)=>right.buy(2*k,0)),
               track:Object.fromEntries(tracks.map(tr=>[tr.k,tr.record()]))};
    return {tape,checkpoint,out};
  }

  // Identical randomized positions in the two orientation experiments.
  // Convertibles have the same replacement vector in both windows.
  function permute(seed,first,last) {
    const rng=new RNG(seed), times=Array.from({length:last-first+1},(_,j)=>first-1+j);
    for (let n=times.length;n>1;n--) {
      const i=Math.floor(rng.draw()*n), temp=times[n-1];
      times[n-1]=times[i]; times[i]=temp;
    }
    return times;
  }
  function other(rng,k) {
    const v=Math.floor(14*rng.draw());
    return v+(v>=k);
  }
  function schedules(donor,seed,k) {
    const ori=focal.indexOf(k), fill=new RNG(seed+5+ori), repl=new RNG(seed+7+ori);
    const [base,more]=[cfg.doses.C[0],cfg.doses.E[0]];
    const substitutes=Array.from({length:more-base},()=>other(repl,k));
    const C=donor.slice(cut), E=C.slice(), L=C.slice();
    for (let w=0;w<2;w++) {
      const times=permute(seed+3+w,...cfg.windows[w]);
      for (let j=0;j<times.length;j++) {
        const t=times[j]-cut;
        let value=C[t];
        if (j<base) value=k;
        else if (j<more) value=substitutes[j-base];
        else if (value===k) value=other(fill,k);
        C[t]=value;
        E[t]=j<cfg.doses.E[w] ? k : value;
        L[t]=j<cfg.doses.L[w] ? k : value;
      }
    }
    return {C,E,L};
  }
  function counts(tape) {
    const n=Array(15).fill(0);
    for (const k of tape) ++n[k];
    return n;
  }
  function same(a,b) { return a.length===b.length && a.every((v,i)=>v===b[i]); }
  function verifySchedules(s,k,donor) {
    const {C,E,L}=s;
    check(C.length===T-cut && E.length===C.length && L.length===C.length,"length");
    check(same(counts(E),counts(L)),"unmatched menu");
    for (const [w,[first,last]] of cfg.windows.entries()) {
      for (const tag of ["C","E","L"]) {
        const series=s[tag].subarray(first-1-cut,last-cut);
        check(counts(series)[k]===cfg.doses[tag][w],"dose");
      }
    }
    for (let u=0;u<C.length;u++) {
      if (u<1000) check(L[u]===C[u] && (E[u]===C[u] || E[u]===k),"early");
      else if (2000<=u && u<3000) check(E[u]===C[u] && (L[u]===C[u] || L[u]===k),"late");
      else check(E[u]===L[u] && L[u]===C[u] && C[u]===donor[cut+u],"background");
    }
  }
  // Purpose 0 gates exploration, 1 chooses the random action, 2 resolves
  // a training tie, 3 resolves a terminal tie. Index by post-fork visit.
  function draws(seed,cap) {
    const out=[];
    for (let k=0;k<15;k++) {
      const table=[];
      for (let buyer=0;buyer<2;buyer++) {
        const start=seed+4*(15*buyer+k);
        const columns=[];
        for (let purpose=0;purpose<4;purpose++) {
          const rng=new RNG(start+purpose);
          const column=new Float64Array(purpose===3 ? 1 : cap[k]);
          for (let j=0;j<column.length;j++) column[j]=rng.draw();
          columns.push(column);
        }
        table.push(columns);
      }
      out.push(table);
    }
    return out;
  }
  function decide(x,u,e,d,j) {
    if (d[0][j]<e) return +(d[1][j]<.5);
    if (x[u]===x[u+1]) return +(d[2][j]<.5);
    return +(x[u+1]>x[u]);
  }
  function branch(start,tape,k,bank,mode,hook) {
    const x=Float64Array.from(start.qa), y=Float64Array.from(start.qb);
    const tracker=new Track(k), n=Array(15).fill(0);
    for (let u=0;u<tape.length;u++) {
      const t=cut+u, v=tape[u], j=n[v]++, e=epsilon(t,mode), d=bank[v];
      const a=decide(x,2*v,e,d[0],j), b=decide(y,2*v,e,d[1],j);
      const r=settle(x,y,null,v,a,b);
      tracker.observe(t,v,x,y);
      if (hook) observe(hook,t,v,a,b,r,x,y,e,null);
    }
    for (let j=0;j<15;j++) check(n[j]<=bank[j][0][0].length,"random bank exhausted");
    const freeze=(q,p)=>offers.map((_,v)=>q[2*v]===q[2*v+1] ?
        +(bank[v][p][3][0]<.5) : +(q[2*v+1]>q[2*v]));
    return {qa:bits(x),qb:bits(y),a:freeze(x,0),b:freeze(y,1),track:tracker.record()};
  }

  function setup(b,i,dev,hook) {
    const keys=allocation(b,i,dev);
    const live=trio(keys[0],"live",hook), donor=trio(keys[1],"donor");
    const paths={}, cap=Array(15).fill(0);
    for (const k of focal) {
      const tapes=schedules(donor.tape,keys[0],k);
      verifySchedules(tapes,k,donor.tape);
      paths[k]=tapes;
      for (const tape of Object.values(tapes)) counts(tape).forEach((n,j)=>cap[j]=Math.max(n,cap[j]));
    }
    return {keys,live,donor,paths,bank:draws(keys[3],cap)};
  }
  function hex(tape) { return Array.from(tape,k=>k.toString(16)).join(""); }
  function trainPair(b,i,dev,hash) {
    const {keys,live,donor,paths,bank}=setup(b,i,dev);
    const panel=trio(keys[2],"panel");
    const forks={}, schedulesMeta={};
    for (const k of focal) {
      const outcomes={}, meta={};
      for (const [tag,tape] of Object.entries(paths[k])) {
        meta[tag]={counts:counts(tape),digest:hash(tape)};
        for (const mode of ["","K","H"]) outcomes[mode+tag]=branch(live.checkpoint,tape,k,bank,mode);
      }
      for (const key of ["qa","qb","a","b"]) check(same(outcomes.KE[key],outcomes.KL[key]),"constant invariance");
      forks[k]=outcomes; schedulesMeta[k]=meta;
    }
    return {keys,checkpoint:live.checkpoint,live:live.out,history:hex(live.tape),
            donor:hex(donor.tape),donorChoice:donor.choice,panelChoice:panel.choice,
            panelValues:panel.qs,forks,schedules:schedulesMeta,decisions:3*T+18*(T-cut)};
  }
  return {cfg,allocation,state,setup,branch,counts,schedules,draws,trainPair,trio,epsilon,verifySchedules};
})();
if (typeof module!=="undefined") {
  module.exports=api3b;
  if (require.main===module) {
    const readline=require("node:readline"), crypto=require("node:crypto");
    const digest=bytes=>crypto.createHash("sha256").update(bytes).digest("hex");
    const jobs=readline.createInterface({input:process.stdin});
    jobs.on("line",line=>{
      const {block,dev,source}=JSON.parse(line);
      const pairs=Array.from({length:8},(_,i)=>api3b.trainPair(block,i,dev,digest));
      process.stdout.write(JSON.stringify({source,block,pairs,panel:pairs.map(p=>p.panelChoice)})+"\n");
    });
  }
}
