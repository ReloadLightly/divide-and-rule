// Independent reconstruction of the published M3 learning histories.
// CPython random.Random for one-word positive integer seeds. As in H3,
// getrandbits and random() consume different numbers of MT outputs.
"use strict";
const amounts = [100, 650, 800, 1100];
const menu = amounts.flatMap(x => amounts.filter(y => x+y <= 1950).map(y => [x,y]));

class Stream {
  constructor(seed) {
    const s = this.s = new Uint32Array(624);
    s[0] = 19650218;
    const mul = (x,k) => Math.imul(x ^ (x >>> 30), k);
    for (let i=1;i<624;i++) s[i] = mul(s[i-1],1812433253)+i;
    let i = 1;
    for (const [n,factor] of [[624,1664525],[623,1566083941]]) {
      for (let j=0;j<n;j++) {
        s[i] = (s[i] ^ mul(s[i-1],factor)) + (n===624 ? seed : -i);
        if (++i===624) { s[0] = s[623]; i = 1; }
      }
    }
    s[0] = 0x80000000;
    this.pos = 624;
  }
  word() {
    if (this.pos===624) {
      const s = this.s;
      for (let i=0;i<624;i++) {
        const v = (s[i]&0x80000000) | (s[(i+1)%624]&0x7fffffff);
        s[i] = s[(i+397)%624] ^ (v>>>1) ^ ((v&1) ? 0x9908b0df : 0);
      }
      this.pos = 0;
    }
    let v = this.s[this.pos++];
    v ^= v>>>11; v ^= (v<<7)&0x9d2c5680; v ^= (v<<15)&0xefc60000;
    return (v ^ (v>>>18))>>>0;
  }
  draw() {
    return ((this.word()>>>5)*67108864+(this.word()>>>6))/9007199254740992;
  }
  sample() {
    const pool=[0,1,2,3,4,5,6,7], out=[];
    for (let n=8;n>0;n--) {
      let j;
      do { j=this.word()>>>Math.clz32(n); } while (j>=n);
      out.push(pool[j]);
      pool[j]=pool[n-1];
    }
    return out;
  }
}

class Agent {
  constructor(seed, length) {
    this.stream = new Stream(seed);
    this.q = new Float64Array(length);
    this.explored = false;
  }
  choose(k, epsilon) {
    this.explored = this.stream.draw()<epsilon;
    if (this.explored || this.q[k]===this.q[k+1]) return +(this.stream.draw()<0.5);
    return +(this.q[k+1]>this.q[k]);
  }
  offer(epsilon) {
    this.explored = this.stream.draw()<epsilon;
    if (this.explored) return Math.floor(15*this.stream.draw());
    let best=0, n=1;
    for (let k=1;k<15;k++) {
      if (this.q[k]>this.q[best]) { best=k; n=1; }
      else if (this.q[k]===this.q[best] && this.stream.draw()<1/(++n)) best=k;
    }
    return best;
  }
  update(k, reward) { this.q[k] += 0.08*(reward-this.q[k]); }
}

function interact(pair,k,epsilon) {
  const a=pair.left.choose(2*k,epsilon), b=pair.right.choose(2*k,epsilon);
  const paid=a*menu[k][0]+b*menu[k][1];
  pair.buyer=paid ? paid/2 : 1000;
  pair.profit=paid ? 1950-paid : 0;
  pair.action=2*a+b;
  pair.left.update(2*k+a,pair.buyer);
  pair.right.update(2*k+b,pair.buyer);
}

function snapshot(pair,k) {
  return {action:pair.action, buyer:pair.buyer, profit:pair.profit,
          explore:[pair.left.explored,pair.right.explored],
          values:[pair.left.q[2*k],pair.left.q[2*k+1],pair.right.q[2*k],pair.right.q[2*k+1]]};
}

function freeze(pairs) {
  return pairs.map(p=>menu.map((_,k)=>2*p.left.choose(2*k,0)+p.right.choose(2*k,0)));
}

// Horizon and schedules are fixed. One id is live fixed (A), rotating (B)
// or the independent panel (H). Replay consumes only offers and its own RNGs.
function reconstruct(block,id,pair=-1,first=20000000) {
  const base=first+128*block, start=base+(id==="H" ? 40 : 0);
  const rng=new Stream(base+64);
  const eight=fn=>Array.from({length:8},(_,i)=>fn(i));
  const buyers=offset=>eight(i=>({left:new Agent(offset+i,30),right:new Agent(offset+8+i,30)}));
  const live=buyers(start), replay=id==="H" ? null : buyers(base+24);
  const sellers=eight(i=>new Agent(start+16+i,15));
  const history=new Uint8Array(64000), assignments=new Uint8Array(64000), rows=[];
  let x,y,z;
  for (let t=0;t<8000;t++) {
    if (id==="B" && t%8===0) { x=rng.sample(); y=rng.sample(); z=rng.sample(); }
    const epsilon=0.02+(0.60-0.02)*(1-t/8000);
    for (let i=0;i<8;i++) {
      const j=id==="B" ? y[(x[i]+z[t%8])%8] : i;
      const seller=sellers[j], k=seller.offer(epsilon);
      history[8*t+i]=k;
      assignments[8*t+i]=j;
      interact(live[i],k,epsilon);
      seller.update(k,live[i].profit);
      if (replay) interact(replay[i],k,epsilon);
      if (i===pair) rows.push({k,j,epsilon,qs:seller.q[k],explore:seller.explored,
                               live:snapshot(live[i],k), replay:replay && snapshot(replay[i],k)});
    }
  }
  return {live,replay,sellers,history,assignments,rows,choices:sellers.map(s=>s.offer(0)),
          donor:freeze(live),recipient:replay && freeze(replay)};
}
if (typeof module!=="undefined") module.exports={reconstruct,menu,Stream};
