#!/usr/bin/env node
/**
 * RPOW2 Miner Worker
 * Usage: node miner.js <nonce_prefix> <difficulty_bits>
 * Output: JSON on stdout, PROGRESS to stderr
 */

const crypto = require('crypto');
const [,, prefixB64, bitsStr] = process.argv;

if (!prefixB64 || !bitsStr) {
  console.error("Usage: node miner.js <prefix_b64> <difficulty_bits>");
  process.exit(1);
}

const prefix = Buffer.from(prefixB64, 'base64').toString('utf8');
const E = parseInt(bitsStr, 10);

function countTrailingZeros(arr) {
  for (let i = arr.length - 1; i >= 0; i--) {
    let byte = arr[i];
    if (byte === 0) { continue; }
    let tz = 0;
    while ((byte & (1 << tz)) === 0) tz++;
    return i * 8 + tz;
  }
  return arr.length * 8;
}

const prefixBytes = Buffer.from(prefix, 'utf8');
let d = 0n;
let a = 0n;
const start = Date.now();
let lastReport = start;
let lastProgress = 0;

while (true) {
  const buf = Buffer.alloc(prefixBytes.length + 8);
  prefixBytes.copy(buf);
  let o = d;
  for (let j = 0; j < 8; j++) {
    buf[prefixBytes.length + j] = Number(o & 0xffn);
    o >>= 8n;
  }

  const hash = crypto.createHash('sha256').update(buf).digest();
  const arr = Uint8Array.from(hash);

  let tz = 0;
  for (let i = arr.length - 1; i >= 0; i--) {
    let byte = arr[i];
    if (byte === 0) { tz += 8; continue; }
    let c = 0;
    while ((byte & (1 << c)) === 0) c++;
    tz += c;
    break;
  }

  if (tz >= E) {
    const elapsed = Date.now() - start;
    const result = { nonce: d.toString(), hashes: a.toString(), elapsed_ms: elapsed, rate_mhs: (Number(a) / elapsed * 1000).toFixed(2) };
    process.stdout.write(JSON.stringify(result) + '\n');
    process.exit(0);
  }

  d++;
  a++;

  if ((a & 0x3ffffn) === 0n) {
    const now = Date.now();
    if (now - lastReport > 1000) {
      const rate = (Number(a) / (now - start) / 1000).toFixed(2);
      process.stderr.write(`PROGRESS:hashes=${a}&rate=${rate}\n`);
      lastReport = now;
    }
  }
}