// Logic of the form without any page code: addresses, the signed text, signature recovery, request checks.
// The same file runs in the browser and under Node (redirect_form/tests/js/). The robot
// (redirect_form/tools/verify_request.py) repeats
// every check on its own; nothing here is trusted by it.
import { keccak_256 } from './vendor/noble-hashes-2.5.0/sha3.js';
import { Point, recoverPublicKey } from './vendor/noble-secp256k1-3.3.0/index.js';

const N = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141n;   // order of secp256k1
const KEYS = ['v', 'address_1', 'address_2', 'block_number', 'block_hash', 'signature_1', 'signature_2', 'evidence_tx',
  'contact_enc'];
const KEYS_V1 = ['v', 'address_1', 'address_2', 'block_number', 'block_hash', 'signature', 'evidence_tx', 'contact_enc'];
const enc = new TextEncoder();

export const toHex = (bytes) => Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
export const fromHex = (hex) => Uint8Array.from(hex.match(/../g) || [], (h) => parseInt(h, 16));
export const utf8Hex = (text) => '0x' + toHex(enc.encode(text));

export function toChecksum(address) {
  const h = address.slice(2).toLowerCase();
  const k = toHex(keccak_256(enc.encode(h)));
  return '0x' + Array.from(h, (c, i) => (parseInt(k[i], 16) >= 8 ? c.toUpperCase() : c)).join('');
}

// What a person typed -> { address } in EIP-55 form, or { error: 'format' | 'checksum' }.
// All-lower-case and all-upper-case input carries no checksum and is accepted; mixed case must match.
export function checkAddress(input) {
  const s = String(input).trim();
  if (!/^0x[0-9a-fA-F]{40}$/.test(s)) return { error: 'format' };
  const body = s.slice(2);
  const sum = toChecksum(s);
  if (body !== body.toLowerCase() && body !== body.toUpperCase() && s !== sum) return { error: 'checksum' };
  return { address: sum };
}

export function canonicalText(a1, a2, blockNumber, blockHash) {
  return `Gonka WGNK bridge compensation. I control the address ${a1} and ask that the compensation calculated ` +
    `for it be sent to ${a2}. This is not a transaction: it moves no funds and gives no approvals. ` +
    `Ethereum block ${blockNumber}, hash ${blockHash}.`;
}

// Hash that personal_sign signs (EIP-191): keccak256("\x19Ethereum Signed Message:\n" + byte length + message).
export function eip191Hash(text) {
  const m = enc.encode(text);
  const prefix = enc.encode('\x19Ethereum Signed Message:\n' + m.length);
  const all = new Uint8Array(prefix.length + m.length);
  all.set(prefix);
  all.set(m, prefix.length);
  return keccak_256(all);
}

// '0x' + 130 hex -> { r, s, rec, normalized } or { error: 'format' | 'values' }.
// v may be 0/1/27/28. A high s is mirrored to the low half: the twin is the same statement by the same key,
// and a request is identified by its two addresses, not by the signature bytes.
export function parseSignature(input) {
  let sig = String(input).replace(/\s+/g, '');
  if (/^[0-9a-fA-F]{130}$/.test(sig)) sig = '0x' + sig;
  if (!/^0x[0-9a-fA-F]{130}$/.test(sig)) return { error: 'format' };
  const r = BigInt('0x' + sig.slice(2, 66));
  let s = BigInt('0x' + sig.slice(66, 130));
  const v = parseInt(sig.slice(130), 16);
  if (![0, 1, 27, 28].includes(v) || r <= 0n || r >= N || s <= 0n || s >= N) return { error: 'values' };
  let rec = v % 27;
  if (s > N / 2n) { s = N - s; rec ^= 1; }
  const h64 = (x) => x.toString(16).padStart(64, '0');
  return { r, s, rec, normalized: '0x' + h64(r) + h64(s) + (27 + rec).toString(16) };
}

// Lower-case address of the key that signed `text` with personal_sign, or null.
export function recoverSigner(text, signature) {
  const p = parseSignature(signature);
  if (p.error) return null;
  try {
    const sig65 = fromHex((p.rec ? '01' : '00') + p.normalized.slice(2, 130));
    const pub = Point.fromBytes(recoverPublicKey(sig65, eip191Hash(text), { prehash: false })).toBytes(false);
    return '0x' + toHex(keccak_256(pub.slice(1)).slice(12));
  } catch {
    return null;
  }
}

// If a signature does not match the text, was it made over a near miss? Returns a hint code or null.
export function diagnoseSignature(text, signature, address) {
  const tries = { trailing_newline: text + '\n', trailing_crlf: text + '\r\n', hex_as_text: utf8Hex(text),
    hex_as_text_no_prefix: utf8Hex(text).slice(2) };
  for (const [hint, variant] of Object.entries(tries)) {
    if (recoverSigner(variant, signature) === address.toLowerCase()) return hint;
  }
  return null;
}

export function findPair(data, a1, a2) {
  return (data.pairs[a1.toLowerCase()] || []).find((p) => p.a2 === a2.toLowerCase()) || null;
}

// The offline part of the robot's checks, same order and same codes as tools/verify_request.py.
// `data` = { payees, pairs }. Returns { ok: true, request } or { ok: false, code }.
export function checkRequest(text, data) {
  if (typeof text !== 'string' || text.length > 4096) return { ok: false, code: 'too_long' };
  if (/[^\x20-\x7e\n\r\t]/.test(text)) return { ok: false, code: 'not_ascii' };
  let req;
  try { req = JSON.parse(text); } catch { return { ok: false, code: 'not_json' }; }
  if (req === null || typeof req !== 'object' || Array.isArray(req)) return { ok: false, code: 'not_json' };
  const keys = Object.keys(req);
  const exactly = (names) => keys.length === names.length && names.every((k) => keys.includes(k));
  if (exactly(KEYS_V1)) return { ok: false, code: 'old_format' };
  if (!exactly(KEYS)) return { ok: false, code: 'bad_keys' };
  if (req.v !== 2) return { ok: false, code: 'bad_version' };
  for (const n of ['1', '2']) {
    const a = req['address_' + n];
    if (typeof a !== 'string' || !/^0x[0-9a-fA-F]{40}$/.test(a)) return { ok: false, code: 'bad_address_' + n };
    if (toChecksum(a) !== a) return { ok: false, code: 'bad_checksum_' + n };
  }
  if (!Number.isSafeInteger(req.block_number) || req.block_number <= 0) return { ok: false, code: 'bad_block_number' };
  if (typeof req.block_hash !== 'string' || !/^0x[0-9a-f]{64}$/.test(req.block_hash)) return { ok: false, code: 'bad_block_hash' };
  if (typeof req.evidence_tx !== 'string' || !/^0x[0-9a-f]{64}$/.test(req.evidence_tx)) return { ok: false, code: 'bad_evidence_tx' };
  for (const n of ['1', '2']) {
    const sig = req['signature_' + n];
    if (typeof sig !== 'string' || !/^0x[0-9a-fA-F]{130}$/.test(sig) || parseSignature(sig).error) {
      return { ok: false, code: 'bad_signature_' + n };
    }
  }
  if (typeof req.contact_enc !== 'string' || (req.contact_enc !== '' && !/^[A-Za-z0-9+/]{683}=$/.test(req.contact_enc))) {
    return { ok: false, code: 'bad_contact' };
  }
  // Plain form only (the robot has the same rule): no repeated key, no escapes, no 1.0 or 1e0.
  if (JSON.stringify(req) !== text.replace(/[ \n\r\t]+/g, '')) return { ok: false, code: 'not_plain_json' };
  const a1 = req.address_1.toLowerCase();
  const a2 = req.address_2.toLowerCase();
  if (!data.payees[a1]) return { ok: false, code: 'a1_not_in_register' };
  if (a1 === a2) return { ok: false, code: 'same_address' };
  const pair = findPair(data, a1, a2);
  if (!pair) return { ok: false, code: 'pair_not_eligible' };
  if (pair.evidence_tx !== req.evidence_tx) return { ok: false, code: 'evidence_mismatch' };
  const text191 = canonicalText(req.address_1, req.address_2, req.block_number, req.block_hash);
  const signer1 = recoverSigner(text191, req.signature_1);          // both addresses sign the very same line
  const signer2 = recoverSigner(text191, req.signature_2);
  if (signer1 === a2 && signer2 === a1) return { ok: false, code: 'signatures_swapped' };
  if (signer1 !== a1) return { ok: false, code: 'signature_1_other_key' };
  if (signer2 !== a2) return { ok: false, code: 'signature_2_other_key' };
  return { ok: true, request: req, pair, text: text191 };
}
