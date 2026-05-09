const crypto = require('crypto');
const fs = require('fs');

// Benchmark
const prefix = Buffer.from('test_prefix', 'utf8');

function countTZ(buf) {
  for (let i = buf.length - 1; i >= 0; i--) {
    if (buf[i] === 0) continue;
    let tz = 0;
    while ((buf[i] & (1 << tz)) === 0) tz++;
    return i * 8 + tz;
  }
  return buf.length * 8;
}

// Benchmark: 1M hashes
const limit = 1000000;
const start = Date.now();
let d = 0n;
let hashes = 0;

while (hashes < limit) {
  const buf = Buffer.alloc(prefix.length + 8);
  prefix.copy(buf);
  let o = d;
  for (let j = 0; j < 8; j++) {
    buf[prefix.length + j] = Number(o & 0xffn);
    o >>= 8n;
  }
  
  const h = crypto.createHash('sha256').update(buf).digest();
  const tz = countTZ(h);
  d++;
  hashes++;
}

const elapsed = Date.now() - start;
console.log(`${limit} hashes in ${elapsed}ms = ${(limit/elapsed*1000/1e6).toFixed(2)} MH/s`);
console.log(`WASM file: ${fs.readFileSync('hash.wasm').length} bytes`);
console.log(`WASM b64: ${fs.readFileSync('hash.wasm.b64', 'utf8').length} chars`);