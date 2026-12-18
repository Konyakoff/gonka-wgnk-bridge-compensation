// Signs texts with TEST keys using the vendored secp256k1 (the page itself never signs). For the Python tests:
// stdin [{ text, key }] (key = 64 hex), stdout ["0x" + r + s + v].
import { createHash, createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import * as secp from '../../../docs/vendor/noble-secp256k1-3.3.0/index.js';
import { eip191Hash, fromHex, toHex } from '../../../docs/lib.js';

secp.hashes.sha256 = (m) => new Uint8Array(createHash('sha256').update(m).digest());
secp.hashes.hmacSha256 = (k, m) => new Uint8Array(createHmac('sha256', k).update(m).digest());

const out = JSON.parse(readFileSync(0, 'utf8')).map(({ text, key }) => {
  const sig = secp.sign(eip191Hash(text), fromHex(key), { prehash: false, format: 'recovered' });   // rec | r | s
  return '0x' + toHex(sig.slice(1)) + (27 + sig[0]).toString(16);
});
process.stdout.write(JSON.stringify(out));
