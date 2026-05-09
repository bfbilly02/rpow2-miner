const fs = require('fs');
const data = fs.readFileSync('worker.js', 'utf8');

// Find var _="sha256",$="..."
const match = data.match(/var _="sha256",\$="([A-Za-z0-9+/=\s]+)";/);
if (match) {
  const b64 = match[1].replace(/\s/g, '');
  console.log('Base64 length:', b64.length);
  console.log('First 50:', b64.slice(0, 50));
  console.log('Last 50:', b64.slice(-50));
  
  const buf = Buffer.from(b64, 'base64');
  fs.writeFileSync('hash.wasm', buf);
  console.log('WASM saved:', buf.length, 'bytes, magic:', buf.slice(0,4).toString('hex'));
  fs.writeFileSync('hash.wasm.b64', b64);
} else {
  console.log('Pattern not found');
  const idx = data.indexOf('$="');
  console.log('$=" at', idx);
  console.log(data.slice(idx, idx + 300));
}