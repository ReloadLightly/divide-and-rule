// Deterministic viewer for the existing Python 3.10 assignment generator.
// One-word positive integer seeds, MT19937 and random.sample(range(8), 8).
function schedule(block) {
  const seed = 1000000 + 64 * block + 48;
  const state = new Uint32Array(624);
  const mix = (v, k) => Math.imul(v ^ (v >>> 30), k);
  state[0] = 19650218;
  for (let i = 1; i < 624; i++) state[i] = mix(state[i-1], 1812433253) + i;
  let pos = 1;
  for (const [times, factor] of [[624, 1664525], [623, 1566083941]]) {
    for (let j = 0; j < times; j++) {
      state[pos] = (state[pos] ^ mix(state[pos-1], factor)) + (times === 624 ? seed : -pos);
      if (++pos === 624) {
        state[0] = state[623];
        pos = 1;
      }
    }
  }
  state[0] = 0x80000000;
  pos = 624;
  function draw() {
    if (pos === 624) {
      for (let i = 0; i < 624; i++) {
        const v = (state[i] & 0x80000000) | (state[(i+1)%624] & 0x7fffffff);
        state[i] = state[(i+397)%624] ^ (v >>> 1) ^ ((v & 1) ? 0x9908b0df : 0);
      }
      pos = 0;
    }
    let v = state[pos++];
    v ^= v >>> 11;
    v ^= (v << 7) & 0x9d2c5680;
    v ^= (v << 15) & 0xefc60000;
    return v ^ (v >>> 18);
  }
  function sample() {
    const pool = [0,1,2,3,4,5,6,7], perm = [];
    for (let n = 8; n > 0; n--) {
      let index;
      do { index = draw() >>> Math.clz32(n); } while (index >= n);
      perm.push(pool[index]);
      pool[index] = pool[n-1];
    }
    return perm;
  }
  const rows = new Uint8Array(64000);
  let offset = 0;
  for (let cycle = 0; cycle < 1000; cycle++) {
    const buyers = sample(), suppliers = sample(), shifts = sample();
    for (const shift of shifts) {
      for (const i of buyers) rows[offset++] = suppliers[(i+shift)%8];
    }
  }
  return rows;
}
if (typeof module !== "undefined") module.exports = schedule;
