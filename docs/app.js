// The page: reads what the person types, shows the result of every check, builds the request.
// All logic that can be tested without a browser is in lib.js. Texts are in i18n.js and data/messages.json.
// Anything typed by the person or read from the network is put on the page with textContent only.
import * as L from './lib.js';
import { TEXTS } from './i18n.js';

const $ = (id) => document.getElementById(id);
const ASSETS = ['wgnk_v2', 'gnk_native', 'usdt', 'usdc', 'dai', 'eth'];
const CONTACT_MAX_BYTES = 446;            // RSA-4096 with OAEP/SHA-256 encrypts at most 512 - 2*32 - 2 bytes
const utf8 = new TextEncoder();
// Opened from a local computer (python -m http.server, the tests), not from the published address: say so on the page.
const LOCAL_TEST = ['localhost', '127.0.0.1', '[::1]', ''].includes(location.hostname);

const state = {
  lang: 'en', config: null, data: null, messages: {},
  a1: null, a1Msg: null, a1Shown: null,   // a1: address 1 (EIP-55) once it is a payee with something to name
  a2: null, a2Msg: null, pair: null,
  block: null, blockMsg: null,            // { number, hash, timestamp | null }
  signatures: { 1: null, 2: null },       // normalised signature of address 1 and of address 2 over the same text
  sigMsg: { 1: null, 2: null }, walletMsg: { 1: null, 2: null },
  contactMsg: null, request: null, prepareMsg: null, checkMsg: null, checkText: '',
};

function t(key, vars = {}) {
  const s = TEXTS[state.lang][key] ?? TEXTS.en[key] ?? key;
  return s.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? ''));
}

function robotText(code, vars = {}) {     // a reply of the robot, same wording as in its comments
  const m = state.messages[code];
  return m ? m[state.lang].replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? '')) : code;
}

function show(el, msg) {                  // msg = null | { kind: 'ok' | 'bad' | 'warn' | '', key, vars, robot }
  el.className = 'msg' + (msg && msg.kind ? ' ' + msg.kind : '') + (el.classList.contains('small') ? ' small' : '');
  if (!msg) { el.textContent = ''; return; }
  const vars = { ...msg.vars };
  if (vars.time) vars.date = formatDate(vars.time);
  if (vars.minutes !== undefined) {
    vars.age = vars.minutes < 120 ? t('age_min', { n: vars.minutes }) : t('age_h', { n: Math.round(vars.minutes / 60) });
  }
  el.textContent = msg.robot ? robotText(msg.key, vars) : t(msg.key, vars);
}

function formatDate(iso) {
  const d = new Date(iso);
  const p = (n) => String(n).padStart(2, '0');
  const hm = `${p(d.getUTCHours())}:${p(d.getUTCMinutes())} UTC`;
  if (state.lang === 'ru') return `${p(d.getUTCDate())}.${p(d.getUTCMonth() + 1)}.${d.getUTCFullYear()} ${hm}`;
  const month = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getUTCMonth()];
  return `${d.getUTCDate()} ${month} ${d.getUTCFullYear()} ${hm}`;
}

function currentText() {
  return state.pair && state.block ? L.canonicalText(state.a1, state.a2, state.block.number, state.block.hash) : '';
}

// ── drawing ──────────────────────────────────────────────────────────────────────────────────────────
function render() {
  document.documentElement.lang = state.lang;
  document.title = t('title');
  $('lang-en').classList.toggle('on', state.lang === 'en');
  $('lang-ru').classList.toggle('on', state.lang === 'ru');
  for (const el of document.querySelectorAll('[data-i18n]')) el.textContent = t(el.dataset.i18n);
  lock('step2', !state.a1);
  lock('step3', !state.pair);
  const signed = Boolean(state.signatures[1] && state.signatures[2]);
  lock('step4', !signed);
  lock('step5', !signed);
  if (!state.config) return;
  $('local-test').hidden = !LOCAL_TEST;
  $('link-docs').href = `https://github.com/${state.config.repo}/tree/HEAD/redirect_form`;
  $('link-requests').href = `https://github.com/${state.config.repo}/tree/HEAD/redirects`;
  for (const [id, done] of [['step1', state.a1], ['step2', state.pair], ['step3', signed], ['step5', state.request]]) {
    $(id).classList.toggle('done', Boolean(done));
  }

  renderStep1();
  renderStep2();
  show($('block-line'), state.blockMsg);
  $('text').value = currentText();
  for (const n of [1, 2]) {
    $('signer-' + n).textContent = addressOf(n) ? t('s3_signer', { address: addressOf(n) }) : '';
    $('part' + n).classList.toggle('done', Boolean(state.signatures[n]));
    show($('wallet-msg-' + n), state.walletMsg[n]);
    show($('sig-msg-' + n), state.sigMsg[n]);
  }
  show($('contact-msg'), state.contactMsg);
  show($('prepare-msg'), state.prepareMsg);
  $('submit').hidden = !state.request;
  if (state.request) {
    $('request-json').value = state.request.json;
    $('issue-link').href = state.request.url;
  }
  show($('check-msg'), state.checkMsg);
  $('check-text').hidden = !state.checkText;
  $('check-text').value = state.checkText;
}

function lock(id, locked) {
  $(id).classList.toggle('locked', locked);
  $(id).querySelector('fieldset').disabled = locked;
}

function renderStep1() {
  const msgEl = $('a1-msg');
  show(msgEl, state.a1Msg);
  if (state.a1Msg && state.a1Msg.key === 'a1_not_in_register') {       // add the link to the issue template
    const a = document.createElement('a');
    a.href = `https://github.com/${state.config.repo}/issues/new?template=address-correction.md`;
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    a.textContent = t('a1_report_link');
    msgEl.append(' ', a, '.');
  }
  const payee = state.a1Shown ? state.data.payees[state.a1Shown.toLowerCase()] : null;
  $('payouts').hidden = !payee;
  const table = $('payouts-table');
  table.replaceChildren();
  if (!payee) return;
  const head = table.insertRow();
  head.append(document.createElement('th'), ...['1', '2', '3'].map((n) => th(t('option', { n }))));
  for (const asset of ASSETS) {
    if (['1', '2', '3'].every((n) => payee[n][asset] === '0')) continue;
    const row = table.insertRow();
    row.append(th(t('asset_' + asset)), ...['1', '2', '3'].map((n) => td(payee[n][asset] === '0' ? t('nothing') : payee[n][asset])));
  }
}

const th = (text) => Object.assign(document.createElement('th'), { textContent: text });
const td = (text) => Object.assign(document.createElement('td'), { textContent: text });

function txLink(hash) {
  const a = document.createElement('a');
  a.href = 'https://etherscan.io/tx/' + hash;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.className = 'mono';
  a.textContent = hash;
  return a;
}

function renderStep2() {
  show($('a2-msg'), state.a2Msg);
  const box = $('evidence');
  box.hidden = !state.pair;
  box.replaceChildren();
  if (state.pair) {
    const p = state.pair;
    box.append(t('evidence', { date: formatDate(p.time_utc), amount: p.amount, n: p.transfers, total: p.total }), ' ',
      txLink(p.evidence_tx));
    for (const key of [!p.sender_checked && 'evidence_unchecked', p.a2_kind.includes('7702') && 'a2_kind_7702', 's2_check_twice']) {
      if (key) box.append(Object.assign(document.createElement('p'), { textContent: t(key) }));
    }
  }
  const pairs = state.a1 ? state.data.pairs[state.a1.toLowerCase()] || [] : [];
  $('eligible').hidden = !pairs.length;
  $('eligible-summary').textContent = t('eligible_summary', { n: pairs.length });
  const list = $('eligible-list');
  list.replaceChildren();
  for (const p of pairs) {
    const li = document.createElement('li');
    const use = Object.assign(document.createElement('button'), { type: 'button', className: 'secondary', textContent: t('use') });
    use.addEventListener('click', () => { $('a2').value = L.toChecksum(p.a2); onAddress2(); });
    li.append(Object.assign(document.createElement('span'), { className: 'mono', textContent: L.toChecksum(p.a2) }),
      ` — ${formatDate(p.time_utc)}, ${p.amount} WGNK `, use);
    list.append(li);
  }
}

// ── step 1 and 2: addresses ──────────────────────────────────────────────────────────────────────────
function resetFrom(step) {                 // a change in a step cancels what was built on it
  if (step <= 1) { state.a2 = null; state.a2Msg = null; state.pair = null; $('a2').value = ''; }
  if (step <= 2) {                         // the text changed: both signatures are void
    for (const n of [1, 2]) { state.signatures[n] = null; state.sigMsg[n] = null; state.walletMsg[n] = null; $('sig-' + n).value = ''; }
  }
  state.request = null;
  state.prepareMsg = null;
}

function onAddress1() {
  resetFrom(1);
  state.a1 = null;
  state.a1Shown = null;
  state.a1Msg = null;
  const raw = $('a1').value.trim();
  if (raw) {
    const r = L.checkAddress(raw);
    const payee = r.address && state.data.payees[r.address.toLowerCase()];
    if (r.error) state.a1Msg = { kind: 'bad', key: 'a_' + r.error };
    else if (!payee) state.a1Msg = { kind: 'bad', key: 'a1_not_in_register' };
    else {
      state.a1Shown = r.address;
      if (payee.kind.startsWith('contract')) state.a1Msg = { kind: 'bad', key: 'a1_contract' };
      else if (!(state.data.pairs[r.address.toLowerCase()] || []).length) state.a1Msg = { kind: 'warn', key: 'a1_no_pairs' };
      else { state.a1 = r.address; state.a1Msg = { kind: 'ok', key: 'a1_ok' }; }
    }
  }
  render();
}

function onAddress2() {
  resetFrom(2);
  state.a2 = null;
  state.pair = null;
  state.a2Msg = null;
  const raw = $('a2').value.trim();
  if (raw && state.a1) {
    const r = L.checkAddress(raw);
    const pair = r.address && L.findPair(state.data, state.a1, r.address);
    if (r.error) state.a2Msg = { kind: 'bad', key: 'a_' + r.error };
    else if (r.address === state.a1) state.a2Msg = { kind: 'bad', key: 'a2_same' };
    else if (!pair) state.a2Msg = { kind: 'bad', key: 'a2_not_eligible' };
    else { state.a2 = r.address; state.pair = pair; state.a2Msg = { kind: 'ok', key: 'a2_ok' }; }
  }
  render();
  if (state.pair && !state.block) loadBlock();
}

// ── step 3: the block and the two signatures ──────────────────────────────────────────────────────────────
async function rpc(url, method, params) {
  const resp = await fetch(url, { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }), referrerPolicy: 'no-referrer' });
  const answer = await resp.json();
  if (!answer || answer.error || !answer.result) throw new Error('rpc');
  return answer.result;
}

// A block that will not be reorganised away: the "finalized" one, or 6 blocks behind the head if a node
// does not know that tag.
async function readBlock(url) {
  let b;
  try {
    b = await rpc(url, 'eth_getBlockByNumber', ['finalized', false]);
  } catch {
    const head = await rpc(url, 'eth_getBlockByNumber', ['latest', false]);
    b = await rpc(url, 'eth_getBlockByNumber', ['0x' + (parseInt(head.number, 16) - 6).toString(16), false]);
  }
  const block = { number: parseInt(b.number, 16), hash: String(b.hash).toLowerCase(), timestamp: parseInt(b.timestamp, 16) };
  if (!Number.isSafeInteger(block.number) || !/^0x[0-9a-f]{64}$/.test(block.hash) || !Number.isSafeInteger(block.timestamp)) {
    throw new Error('rpc');
  }
  return block;
}

function setBlock(block, msg) {
  resetFrom(2);
  state.block = block;
  state.blockMsg = msg;
  render();
}

async function loadBlock() {
  setBlock(null, { kind: '', key: 'block_loading' });
  for (const url of state.config.rpc_endpoints) {
    try {
      const block = await readBlock(url);
      const minutes = Math.max(0, Math.round((Date.now() / 1000 - block.timestamp) / 60));
      const vars = { number: block.number, time: block.timestamp * 1000, minutes };
      return setBlock(block, minutes > 60 ? { kind: 'warn', key: 'block_old', vars } : { kind: 'ok', key: 'block_ok', vars });
    } catch { /* try the next node */ }
  }
  setBlock(null, { kind: 'bad', key: 'block_failed' });
}

function applyManualBlock() {
  const number = $('block-number').value.trim();
  const hash = $('block-hash').value.trim().toLowerCase();
  if (!/^[1-9][0-9]{0,11}$/.test(number) || !/^0x[0-9a-f]{64}$/.test(hash)) {
    return setBlock(null, { kind: 'bad', key: 'block_manual_bad' });
  }
  setBlock({ number: Number(number), hash, timestamp: null }, { kind: 'ok', key: 'block_manual_ok', vars: { number } });
}

const addressOf = (n) => (n === 1 ? state.a1 : state.a2);

// Signature number n must be made by address n (1 or 2) over the text shown. Checked here at once.
function checkSignature(n, input) {
  resetFrom(3);
  state.signatures[n] = null;
  const text = currentText();
  const wanted = addressOf(n);
  const parsed = L.parseSignature(input);
  if (!text) state.sigMsg[n] = { kind: 'bad', key: 'block_failed' };
  else if (parsed.error) state.sigMsg[n] = { kind: 'bad', key: 'sig_' + parsed.error, vars: { n } };
  else {
    const signer = L.recoverSigner(text, parsed.normalized);
    const hint = signer === wanted.toLowerCase() ? null : L.diagnoseSignature(text, parsed.normalized, wanted);
    if (signer === wanted.toLowerCase()) {
      state.signatures[n] = parsed.normalized;
      state.sigMsg[n] = { kind: 'ok', key: 'sig_ok', vars: { n } };
    } else if (signer === addressOf(3 - n).toLowerCase()) {
      state.sigMsg[n] = { kind: 'bad', key: 'sig_other_address', vars: { n, m: 3 - n, part: 'ab'[2 - n] } };
    } else if (hint) {
      state.sigMsg[n] = { kind: 'bad', key: hint.startsWith('trailing') ? 'sig_trailing_newline' : 'sig_hex_as_text', vars: { n } };
    } else {
      state.sigMsg[n] = { kind: 'bad', key: 'sig_other_key', vars: { n, wanted, signer: signer ? L.toChecksum(signer) : '?' } };
    }
  }
  render();
}

async function signWithWallet(n) {
  const text = currentText();
  const wanted = addressOf(n);
  const wallet = window.ethereum;
  state.walletMsg[n] = null;
  if (!text) return;
  if (!wallet || typeof wallet.request !== 'function') {
    state.walletMsg[n] = { kind: 'warn', key: 'wallet_none' };
    return render();
  }
  const offers = (accounts) => Array.isArray(accounts) && accounts.some((a) => String(a).toLowerCase() === wanted.toLowerCase());
  try {
    let accounts = await wallet.request({ method: 'eth_requestAccounts' });
    if (!offers(accounts)) {               // the wallet has not shown this account to the page: open its account chooser once
      try {
        await wallet.request({ method: 'wallet_requestPermissions', params: [{ eth_accounts: {} }] });
        accounts = await wallet.request({ method: 'eth_accounts' });
      } catch { /* the wallet does not know this method, or the person closed the window */ }
    }
    if (!offers(accounts)) {
      const first = L.checkAddress(Array.isArray(accounts) ? accounts[0] : '');
      state.walletMsg[n] = { kind: 'bad', key: 'wallet_wrong_account', vars: { n, wanted, account: first.address || '?' } };
      return render();
    }
    state.walletMsg[n] = { kind: '', key: 'wallet_waiting' };
    render();
    // personal_sign: a signature under a text (EIP-191). Never eth_sign, never typed data, never a transaction.
    const signature = await wallet.request({ method: 'personal_sign', params: [L.utf8Hex(text), wanted] });
    state.walletMsg[n] = null;
    $('sig-' + n).value = String(signature);
    checkSignature(n, String(signature));
  } catch {
    state.walletMsg[n] = { kind: 'warn', key: 'wallet_rejected' };
    render();
  }
}

// ── step 4 and 5: contact and the request ────────────────────────────────────────────────────────────
function onContact() {
  state.request = null;
  const bytes = utf8.encode($('contact').value).length;
  const vars = { bytes, max: CONTACT_MAX_BYTES };
  state.contactMsg = bytes > CONTACT_MAX_BYTES ? { kind: 'bad', key: 'contact_too_long', vars }
    : bytes ? { kind: '', key: 'contact_count', vars } : null;
  render();
}

async function encryptContact(text) {
  const der = Uint8Array.from(atob(state.config.contact_public_key_spki_b64), (c) => c.charCodeAt(0));
  const key = await crypto.subtle.importKey('spki', der, { name: 'RSA-OAEP', hash: 'SHA-256' }, false, ['encrypt']);
  const sealed = new Uint8Array(await crypto.subtle.encrypt({ name: 'RSA-OAEP' }, key, utf8.encode(text)));
  return btoa(String.fromCharCode(...sealed));
}

async function prepareRequest() {
  state.request = null;
  state.prepareMsg = null;
  const contact = $('contact').value.trim();
  if (utf8.encode(contact).length > CONTACT_MAX_BYTES) return render();
  let sealed = '';
  if (contact) {
    try {
      sealed = await encryptContact(contact);
    } catch {
      state.prepareMsg = { kind: 'bad', key: 'encrypt_failed' };
      return render();
    }
  }
  const request = { v: 2, address_1: state.a1, address_2: state.a2, block_number: state.block.number,
    block_hash: state.block.hash, signature_1: state.signatures[1], signature_2: state.signatures[2],
    evidence_tx: state.pair.evidence_tx, contact_enc: sealed };
  const json = JSON.stringify(request, null, 2);
  const own = L.checkRequest(json, state.data);            // the page checks its own product the way the robot will
  if (!own.ok) {
    state.prepareMsg = { kind: 'bad', key: own.code, robot: true };
    return render();
  }
  const body = [
    '<!-- Made by the form. Do not edit: the robot reads the JSON block and rebuilds everything else from it. -->',
    `Address 1 (in the register): \`${state.a1}\``,
    `Address 2 (new delivery address): \`${state.a2}\``,
    `Evidence transfer: https://etherscan.io/tx/${state.pair.evidence_tx}`,
    `Signed text: \`${currentText()}\``,
    '',
    '```json',
    json,
    '```',
  ].join('\n');
  const query = new URLSearchParams({ template: 'redirect-request.md', title: 'Redirect request: ' + state.a1, body });
  state.request = { json, url: `https://github.com/${state.config.repo}/issues/new?${query}` };
  render();
}

// ── "Check a request" ────────────────────────────────────────────────────────────────────────────────
function runCheck() {
  const result = L.checkRequest($('check-json').value.trim(), state.data);
  state.checkMsg = result.ok ? { kind: 'ok', key: 'check_ok' } : { kind: 'bad', key: result.code, robot: true };
  state.checkText = result.ok ? result.text : '';
  render();
}

async function copy(sourceId, doneId) {
  let ok = true;
  try { await navigator.clipboard.writeText($(sourceId).value); } catch { ok = false; }
  $(doneId).textContent = t(ok ? 'copied' : 'copy_failed');
}

// ── start ────────────────────────────────────────────────────────────────────────────────────────────
async function start() {
  const saved = new URLSearchParams(location.search).get('lang');
  state.lang = saved === 'ru' || saved === 'en' ? saved : 'en';
  render();
  try {
    const load = async (path) => (await fetch(path, { cache: 'no-cache' })).json();
    const [config, payouts, pairs, messages] = await Promise.all(
      ['config.json', 'data/payouts.json', 'data/eligible_pairs.json', 'data/messages.json'].map(load));
    state.config = config;
    state.data = { payees: payouts.payees, pairs: pairs.pairs };
    state.messages = messages;
  } catch {
    $('a1-msg').className = 'msg bad';
    $('a1-msg').textContent = t('load_failed');
    return;
  }
  for (const lang of ['en', 'ru']) $('lang-' + lang).addEventListener('click', () => { state.lang = lang; render(); });
  $('a1').addEventListener('input', onAddress1);
  $('a2').addEventListener('input', onAddress2);
  $('block-refresh').addEventListener('click', loadBlock);
  $('block-apply').addEventListener('click', applyManualBlock);
  $('copy-text').addEventListener('click', () => copy('text', 'copy-text-done'));
  for (const n of [1, 2]) {
    $('sign-wallet-' + n).addEventListener('click', () => signWithWallet(n));
    $('sig-check-' + n).addEventListener('click', () => checkSignature(n, $('sig-' + n).value));
  }
  $('contact').addEventListener('input', onContact);
  $('prepare').addEventListener('click', prepareRequest);
  $('copy-json').addEventListener('click', () => copy('request-json', 'copy-json-done'));
  $('check-run').addEventListener('click', runCheck);
  render();
  document.body.dataset.ready = '1';
}

start();
