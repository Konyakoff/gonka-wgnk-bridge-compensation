// Runs the page's own logic (docs/lib.js) under Node for the Python tests. JSON in on stdin, JSON out on stdout.
//   { recover: [{ text, signature }], check: [text], data: { payees, pairs }, addresses: [string] }
import { readFileSync } from 'node:fs';
import * as L from '../../../docs/lib.js';

const input = JSON.parse(readFileSync(0, 'utf8'));
const out = {
  recover: (input.recover || []).map(({ text, signature }) => {
    const p = L.parseSignature(signature);
    return { signer: L.recoverSigner(text, signature), normalized: p.normalized || null, error: p.error || null };
  }),
  check: (input.check || []).map((text) => {
    const r = L.checkRequest(text, input.data);
    return { ok: r.ok, code: r.code || null };
  }),
  addresses: (input.addresses || []).map((a) => L.checkAddress(a)),
  hints: (input.hints || []).map(({ text, signature, address }) => L.diagnoseSignature(text, signature, address)),
};
process.stdout.write(JSON.stringify(out));
