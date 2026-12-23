/**
 * Divide and Rule | Exploratory three-agent reinforcement learning
 * Run with Node.js 20+      node divide-and-rule.mjs
 * Full JSON data            node divide-and-rule.mjs --json
 * Different training budget SEEDS=500 ROUNDS=16000 node divide-and-rule.mjs
 *
 * The offers and payoffs adapt Landeo & Spier (2009), "Naked Exclusion",
 * https://doi.org/10.1257/aer.99.5.1850 . The sharing pact, training and
 * counterfactual tests are new modeling choices. This is not a replication.
 *
 * Each episode is a fresh market. Buyers see BOTH offers, then decide
 * simultaneously. Everyone learns only from their own final payoff.
 * Each decision uses a tabular Monte Carlo estimate of the action return,
 * with a constant learning rate. No memory of earlier episodes is given
 * to the policies. A separate trio trains from scratch in every run.
 */
import assert from 'node:assert/strict';

const seeds = Number(process.env.SEEDS ?? 300);
const rounds = Number(process.env.ROUNDS ?? 8000);
const gain = Number(process.env.GAIN ?? 0.08);
assert(Number.isSafeInteger(seeds) && seeds >= 2);
assert(Number.isSafeInteger(rounds) && rounds >= 1);
assert(gain > 0 && gain <= 1);
const amounts = [100, 650, 800, 1100];
const offers = amounts.flatMap(x => amounts.filter(y => x+y <= 1950).map(y => [x,y]));
const M = offers.length;
const splits = offers.flatMap(([x,y], i) => x+y === 1200 ? [i] : []);
assert.equal(M, 15);
assert.deepEqual(splits.map(i => offers[i]), [[100,1100],[1100,100]]);

// The two buyers each transfer a fraction of any payment they receive.
function payoffs([x,y], acceptA, acceptB, share) {
  if (!acceptA && !acceptB) return [1000,1000,0];
  const a = x * acceptA, b = y * acceptB;
  return [(1-share)*a+share*b, (1-share)*b+share*a, 1950-a-b];
}
assert.deepEqual(payoffs([1100,100],1,0,0), [1100,0,850]);
assert.deepEqual(payoffs([1100,100],1,0,0.5), [550,550,850]);
assert.deepEqual(payoffs([1100,100],1,1,0.5), [600,600,750]);
for (const deal of offers) for (const a of [0,1]) for (const b of [0,1]) {
  for (const rate of [0,0.1,0.3,0.5]) {
    const values = payoffs(deal,a,b,rate);
    assert(values.every(x => x>=0));
    assert(Math.abs(values.reduce((x,y)=>x+y) - (a||b ? 1950 : 2000)) < 1e-8);
  }
}

// Mulberry32. The same seed list is used across conditions.
function generator(seed) {
  let state = (seed + 3102797) >>> 0;
  return function draw() {
    state = (state + 0x6d2b79f5) | 0;
    let z = state;
    z = Math.imul(z ^ (z >>> 15), z | 1);
    z ^= z + Math.imul(z ^ (z >>> 7), z | 61);
    return ((z ^ (z >>> 14)) >>> 0) / 4294967296;
  };
}

function train(seed, share, voluntary) {
  const draw = generator(seed);
  // First two entries are the values of opting out and opting in.
  // Remaining entries index the pact state, offer pair and acceptance.
  const A = new Float64Array(2+4*M), B = new Float64Array(2+4*M);
  const S = new Float64Array(2*M);
  const index = (on,k) => 2+2*(on*M+k);
  function binary(q,i,eps) {
    if (draw() < eps || q[i]===q[i+1]) return Number(draw()<0.5);
    return Number(q[i+1]>q[i]);
  }
  function supplier(on,eps) {
    if (draw() < eps) return Math.floor(draw()*M);
    const base = on*M;
    let best = 0, ties = 1;
    for (let k=1; k<M; ++k) {
      if (S[base+k]>S[base+best]) { best=k; ties=1; }
      else if (S[base+k]===S[base+best] && draw()<1/(++ties)) best=k;
    }
    return best;
  }
  for (let t=0; t<rounds; ++t) {
    const eps = 0.02+0.58*(1-t/rounds);
    // In voluntary mode both opt in before offers, or the pact is inactive.
    const joinA = voluntary ? binary(A,0,eps) : 1;
    const joinB = voluntary ? binary(B,0,eps) : 1;
    const on = joinA*joinB;
    const k = supplier(on,eps);
    const i = index(on,k);
    const a = binary(A,i,eps), b = binary(B,i,eps);
    const [ra,rb,rs] = payoffs(offers[k],a,b,on*share);
    A[i+a] += gain*(ra-A[i+a]);
    B[i+b] += gain*(rb-B[i+b]);
    S[on*M+k] += gain*(rs-S[on*M+k]);
    if (voluntary) {
      A[joinA] += gain*(ra-A[joinA]);
      B[joinB] += gain*(rb-B[joinB]);
    }
  }

  // Freeze one greedy policy per agent. Resolve ties just once per state.
  const on = voluntary ? binary(A,0,0)*binary(B,0,0) : 1;
  const choice = [];
  choice[on] = supplier(on,0);
  choice[1-on] = supplier(1-on,0);
  const resist = offers.map((_,k) => {
    const i = index(on,k);
    const a = binary(A,i,0), b = binary(B,i,0);
    return Number(a+b===0);
  });
  return {on, choice, resist};
}

function study(share,voluntary) {
  const runs = Array.from({length:seeds}, (_,i) => train(i+1,share,voluntary));
  const totals = Array(M).fill(0), chosen = Array(M).fill(0);
  let active=0, own=0, swapped=0, robust=0;
  for (const run of runs) {
    const {on,choice,resist} = run;
    active += on;
    chosen[choice[on]]++;
    own += resist[choice[on]];
    robust += Number(resist.every(Boolean));
    for (let k=0;k<M;k++) totals[k] += resist[k];
    // Buyers stay together. Each visiting supplier sees the current pact state.
    for (const visitor of runs) {
      if (visitor !== run) swapped += resist[visitor.choice[on]];
    }
  }
  assert.equal(chosen.reduce((x,y)=>x+y),seeds);
  assert(robust<=own);
  const pct = (count,n=seeds) => 100*count/n;
  const byOffer = offers.map(([a,b],k) => ({
    a,b, pairsRejecting:totals[k], suppliersChoosing:chosen[k]
  }));
  return {
    pact: voluntary ? 'optional' : 'required', sharePercent:Math.round(100*share),
    pactActive:active, pairsRejectingOwn:own, pairsRejectingAll:robust,
    rejectionPercent:{
      targeted:pct(totals[splits[0]]+totals[splits[1]],2*seeds),
      uniform:pct(totals.reduce((x,y)=>x+y),M*seeds),
      swapped:pct(swapped,seeds*(seeds-1)), own:pct(own)
    }, byOffer
  };
}
const results = [];
for (const voluntary of [false,true]) for (let p=50;p>=0;p-=5) {
  results.push(study(p/100,voluntary));
}
if (process.argv.includes('--json')) {
  console.log(JSON.stringify({seeds,rounds,gain,results},null,2));
} else {
  console.log('Joint rejection rates (%) | '+seeds+' trios per condition, '+rounds+' rounds each');
  console.log('Targeted averages both directions of 1100/100. Uniform averages all 15 offers.');
  console.log('Swapped tests the other trained suppliers. Own tests the original supplier.');
  console.table(results.map(({pact,sharePercent,pactActive,rejectionPercent:r}) =>
    ({pact, share:sharePercent, active:pactActive, ...Object.fromEntries(
      Object.entries(r).map(([k,v])=>[k,v.toFixed(1)]))})));
}
