"""The robot's core: decide one "change of payout address" request. Pure function, no network of its own.

    result = verify_request(request_text, created_at, chains, data, existing_rows)

`request_text`  the JSON of the request exactly as submitted (a string — it is DATA and is never executed,
                interpolated into a shell or echoed back);
`created_at`    Unix time the request was created (the issue's creation time as GitHub reports it);
`chains`        the pool of independent readers of Ethereum mainnet (see rpc.py; tests pass fakes);
`data`          register, eligible pairs and settings (load_data());
`existing_rows` rows already accepted (redirects/requests.jsonl).

Order of checks — the cheap ones that need no network first, so junk never costs a chain read:
  1 format  2 address 1 is a payee  3 the pair is in the eligible list  4 two signatures over the rebuilt text:
  one by the key of address 1, one by the key of address 2  5 the same pair already recorded -> no-op
  6 the evidence transfer, re-read from the chain  7 the block named in the text: real, the same for the
  readers that answer (at least two must agree, none may contradict), fresh.
The robot never accepts free text: the signed line is rebuilt here from (address 1, address 2, block, hash).

Every valid request is recorded. What it means for the payout is derived from the whole list (outcomes()):
one address 2 named for an address 1 -> the payout goes there; TWO DIFFERENT REQUESTS -> THE PAYOUT IS NOT ISSUED
(it stays listed). So a thief holding the key of address 1 gains nothing by a second request, and an owner whose
signature was obtained by deceit can stop the redirect with a request of their own.
"""
from __future__ import annotations

import base64
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import purecrypto

try:                                    # the robot requires it; a bare Python can still re-check the file
    from eth_account import Account
    from eth_account.messages import encode_defunct
    ENGINE = "eth-account + independent pure-Python check"
except ImportError:                     # pragma: no cover - exercised by running without the dependency
    Account = None
    ENGINE = "pure Python only (eth-account is not installed)"

CANONICAL = ("Gonka WGNK bridge compensation. I control the address {a1} and ask that the compensation calculated "
             "for it be sent to {a2}. This is not a transaction: it moves no funds and gives no approvals. "
             "Ethereum block {n}, hash {h}.")
KEYS = ("v", "address_1", "address_2", "block_number", "block_hash", "signature_1", "signature_2", "evidence_tx",
        "contact_enc")
KEYS_V1 = {"v", "address_1", "address_2", "block_number", "block_hash", "signature", "evidence_tx", "contact_enc"}
MAX_REQUEST_CHARS = 4096
MAX_BODY_CHARS = 16384
RE_ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}")
RE_HASH = re.compile(r"0x[0-9a-f]{64}")
RE_SIGNATURE = re.compile(r"0x[0-9a-fA-F]{130}")
RE_CONTACT = re.compile(r"[A-Za-z0-9+/]{683}=")          # base64 of exactly 512 bytes (RSA-4096 ciphertext)
RE_FENCE = re.compile(r"```json[ \t]*\n(.*?)\n[ \t]*```", re.S)
TOPIC_TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SELECTOR_TRANSFER = "0xa9059cbb"                          # transfer(address,uint256)
ZERO = "0x" + "0" * 40
RETRY_PAUSES = (2, 5)                                     # seconds before a chain question is asked again
TRACE: list[str] = []                                     # what the readers answered, for the run log (see _note)
EIP7702_PREFIX = "0xef0100"                               # a key address that delegates to code (EIP-7702)

# code -> {"en", "ru"}: the robot's replies. One file for the robot and for the page ("Check a request"), so both
# say the same. The texts are fixed: nothing a requester typed is ever inserted into them.
REPO = Path(__file__).resolve().parents[2]       # the repository root: docs/ (the page and its data), redirects/
MESSAGES = json.loads((REPO / "docs/data/messages.json").read_text(encoding="utf-8"))


class ChainError(Exception):
    """A reader failed, or the readers of the pool did not agree: nothing can be decided now."""


@dataclass
class Data:
    config: dict
    payees: dict            # lower-case address -> payout record
    pairs: dict             # lower-case address 1 -> list of eligible pairs


@dataclass
class Result:
    status: str                                 # accepted | duplicate | rejected | retry
    code: str
    row: int | None = None                      # row of the accepted request / of the same pair recorded earlier
    record: dict = field(default_factory=dict)  # the normalised request (accepted only)
    params: dict = field(default_factory=dict)
    state: str = ""                             # accepted, duplicate: what now holds for address 1 (see outcomes)
    earlier: list = field(default_factory=list)  # accepted: rows recorded earlier for the same address 1

    def text(self, lang: str = "en") -> str:
        return MESSAGES[self.code][lang].format(row=self.row, **self.params)


def load_data(root: Path) -> Data:
    site = Path(root) / "docs"
    read = lambda p: json.loads((site / p).read_text(encoding="utf-8"))
    return Data(read("config.json"), read("data/payouts.json")["payees"], read("data/eligible_pairs.json")["pairs"])


def canonical_text(a1: str, a2: str, block_number: int, block_hash: str) -> str:
    return CANONICAL.format(a1=a1, a2=a2, n=block_number, h=block_hash)


def extract_request(body) -> str | None:
    """The one fenced json block of an issue body, or None. The body is untrusted text."""
    if not isinstance(body, str) or len(body) > MAX_BODY_CHARS:
        return None
    body = body.replace("\r\n", "\n")
    found = RE_FENCE.findall(body)
    return found[0] if len(found) == 1 and body.count("```") == 2 else None


def _reject(code: str, **params) -> Result:
    return Result("rejected", code, params=params)


def parse_signature(sig: str) -> tuple[int, int, int] | None:
    """(r, s, recovery bit) with s in the lower half, or None. Accepts v = 0/1/27/28 and a high s: the mirrored
    twin of a signature is the same statement by the same key, and a request is identified by its two addresses,
    not by the signature bytes."""
    if type(sig) is not str or not RE_SIGNATURE.fullmatch(sig):
        return None
    raw = bytes.fromhex(sig[2:])
    r, s, v = int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:64], "big"), raw[64]
    if v not in (0, 1, 27, 28) or not (0 < r < purecrypto.N and 0 < s < purecrypto.N):
        return None
    rec = v % 27
    if s > purecrypto.N // 2:
        s, rec = purecrypto.N - s, rec ^ 1
    return r, s, rec


def recover_signer(text: str, r: int, s: int, rec: int) -> str | None:
    """Lower-case address that signed `text` with personal_sign, or None. Two implementations must agree."""
    try:
        pure = purecrypto.recover_address(text, r, s, rec)
    except ValueError:
        pure = None
    if Account is not None:
        try:
            lib = Account.recover_message(encode_defunct(text=text), vrs=(27 + rec, r, s)).lower()
        except Exception:               # eth-keys raises its own error types for an unrecoverable signature
            lib = None
        if lib != pure:
            raise RuntimeError("the two signature implementations disagree — refusing to decide")
    return pure


def parse_request(text) -> Result | dict:
    """Strict format check. Returns the request with normalised signatures, or a rejection."""
    if not isinstance(text, str) or len(text) > MAX_REQUEST_CHARS:
        return _reject("too_long")
    if any(not (" " <= c <= "~" or c in "\n\r\t") for c in text):
        return _reject("not_ascii")
    try:
        req = json.loads(text)
    except (ValueError, RecursionError):
        return _reject("not_json")
    if type(req) is not dict:
        return _reject("not_json")
    if set(req) == KEYS_V1:
        return _reject("old_format")
    if set(req) != set(KEYS):
        return _reject("bad_keys")
    if type(req["v"]) is not int or req["v"] != 2:
        return _reject("bad_version")
    for n in ("1", "2"):
        a = req["address_" + n]
        if type(a) is not str or not RE_ADDRESS.fullmatch(a):
            return _reject("bad_address_" + n)
        if purecrypto.to_checksum(a) != a:
            return _reject("bad_checksum_" + n)
    if type(req["block_number"]) is not int or not 0 < req["block_number"] < 2 ** 53:
        return _reject("bad_block_number")
    if type(req["block_hash"]) is not str or not RE_HASH.fullmatch(req["block_hash"]):
        return _reject("bad_block_hash")
    if type(req["evidence_tx"]) is not str or not RE_HASH.fullmatch(req["evidence_tx"]):
        return _reject("bad_evidence_tx")
    rsv = {n: parse_signature(req["signature_" + n]) for n in ("1", "2")}
    for n in ("1", "2"):
        if rsv[n] is None:
            return _reject("bad_signature_" + n)
    contact = req["contact_enc"]
    if type(contact) is not str or (contact and not _is_contact(contact)):
        return _reject("bad_contact")
    # Plain form only: with the fields valid, the text minus white space must be exactly what a JSON writer
    # produces from them. This rules out a repeated key, escape sequences and numbers written as 1.0 or 1e0 —
    # everything two JSON readers (this one and the page's) could understand differently.
    if json.dumps(req, separators=(",", ":")) != "".join(text.split()):
        return _reject("not_plain_json")
    normal = {"signature_" + n: "0x" + r.to_bytes(32, "big").hex() + s.to_bytes(32, "big").hex() + "%02x" % (27 + rec)
              for n, (r, s, rec) in rsv.items()}
    return dict(req, **normal, _rsv=rsv)


def _is_contact(c: str) -> bool:
    if not RE_CONTACT.fullmatch(c):
        return False
    try:
        return len(base64.b64decode(c, validate=True)) == 512
    except ValueError:
        return False


def check_offline(text, data: Data, existing: list[dict]) -> Result | dict:
    """Checks 1–5: everything that needs no network. Returns the parsed request or a final result."""
    req = parse_request(text)
    if isinstance(req, Result):
        return req
    a1, a2 = req["address_1"].lower(), req["address_2"].lower()
    if a1 not in data.payees:
        return _reject("a1_not_in_register")
    if a1 == a2:
        return _reject("same_address")
    pair = next((p for p in data.pairs.get(a1, []) if p["a2"] == a2), None)
    if pair is None or a2 in (ZERO, data.config["token_contract"]):
        return _reject("pair_not_eligible")
    if req["evidence_tx"] != pair["evidence_tx"]:
        return _reject("evidence_mismatch")
    text_signed = canonical_text(req["address_1"], req["address_2"], req["block_number"], req["block_hash"])
    signers = [recover_signer(text_signed, *req["_rsv"][n]) for n in ("1", "2")]     # both sign the very same line
    if signers == [a2, a1]:
        return _reject("signatures_swapped")
    if signers[0] != a1:
        return _reject("signature_1_other_key")
    if signers[1] != a2:
        return _reject("signature_2_other_key")
    same_a1 = [row for row in existing if row["address_1"].lower() == a1]
    twin = next((row for row in same_a1 if row["address_2"].lower() == a2), None)
    if twin is not None:
        return Result("duplicate", "duplicate", row=twin["request_no"], state=_state(same_a1))
    return req


def _state(rows: list[dict]) -> str:
    """For the accepted requests of ONE address 1: one address 2 named -> the payout goes there ("redirect");
    two different requests -> the payout is not issued ("not_issued")."""
    return "redirect" if len({row["address_2"].lower() for row in rows}) == 1 else "not_issued"


def outcomes(rows: list[dict]) -> list[dict]:
    """What the whole list of accepted requests means, per address 1 (the content of redirects/status.csv)."""
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["address_1"].lower(), []).append(row)
    return [{"address_1": g[0]["address_1"], "state": _state(g), "address_2": g[0]["address_2"] if _state(g) == "redirect" else "",
             "request_nos": " ".join(str(row["request_no"]) for row in g)} for g in groups.values()]


def _note(chain, method: str, what: str) -> None:
    """One line for the run log: which reader answered what. Never an address of a reader, never a requester's text."""
    if len(TRACE) < 400:
        TRACE.append(f"{getattr(chain, 'label', 'reader')}: {method}: {what}")


def _agree(chains, method: str, *args, need: int = 2):
    """The same question to every reader of the pool; the answer is taken by agreement, not from one reader.

    Public nodes sit behind load balancers: one can be down, limit the rate, or answer "not found" for something
    that exists (seen from GitHub's servers: a public node had no receipt of a transaction that other nodes
    returned). So no single reader is required, and no single reader is believed:
      * "found" is taken when at least `need` readers give the same answer, at least one of them a public node,
        and no reader gives a different answer. Readers that failed or said "not found" do not block it.
      * two different answers decide nothing (ChainError -> the request waits and is asked again);
      * "not found" is taken only in the last round, when no reader found anything and at least
        max(need, min(3, number of readers)) readers said so;
      * anything else is asked again after a pause, then decides nothing."""
    if len(chains) < 2:
        raise ChainError("two independent chain readers are required")
    need_absent = max(need, min(3, len(chains)))
    for pause in (*RETRY_PAUSES, None):
        found, absent = [], 0
        for c in chains:
            try:
                a = getattr(c, method)(*args)
            except ChainError as e:
                _note(c, method, f"failed ({e})")
                continue
            if a is None:
                absent += 1
                _note(c, method, "not found")
            else:
                found.append((c, a))
        values = []
        for _, a in found:
            if a not in values:
                values.append(a)
        if len(values) == 1 and len(found) >= need and any(getattr(c, "public", True) for c, _ in found):
            return values[0]
        if not values and absent >= need_absent and pause is None:
            return None
        if pause is None:
            why = "readers disagree" if len(values) > 1 else f"{len(found)} found, {absent} not found, of {len(chains)}"
            TRACE.append(f"pool: {method}: UNDECIDED ({why})")
            raise ChainError(f"chain readers do not agree on {method}: {why}")
        time.sleep(pause)


def check_evidence(a1: str, a2: str, tx_hash: str, chains, config: dict) -> Result | None:
    """Check 6: address 1 itself sent WGNK to address 2 by a direct transfer, not later than the boundary block."""
    token, need = config["token_contract"], int(config.get("rpc_min_agree", 2))
    tx = _agree(chains, "transaction", tx_hash, need=need)
    receipt = _agree(chains, "receipt", tx_hash, need=need)
    if tx is None or receipt is None:
        return _reject("evidence_not_found")
    if receipt["status"] != 1:
        return _reject("evidence_failed_tx")
    if tx["block_number"] != receipt["block_number"]:
        raise ChainError("transaction and receipt name different blocks")
    if receipt["block_number"] > config["boundary_block"]:
        return _reject("evidence_after_boundary")
    if tx["from"] != a1:
        return _reject("evidence_not_sent_by_a1")
    call = tx["input"]
    if tx["to"] != token or not call.startswith(SELECTOR_TRANSFER) or len(call) < 138 or call[10:74] != _topic(a2)[2:]:
        return _reject("evidence_not_direct")
    sent = any(lg["address"] == token and len(lg["topics"]) == 3 and lg["topics"][0] == TOPIC_TRANSFER
               and lg["topics"][1] == _topic(a1) and lg["topics"][2] == _topic(a2)
               and int(lg["data"], 16) >= int(config["min_transfer_units"]) for lg in receipt["logs"])
    if not sent:
        return _reject("evidence_no_transfer")
    code = _agree(chains, "code", a2, need=need)
    if code != "0x" and not (code.startswith(EIP7702_PREFIX) and len(code) == 48):
        return _reject("a2_is_contract")
    return None


def _topic(addr: str) -> str:
    return "0x" + "0" * 24 + addr[2:]


def check_block(number: int, block_hash: str, created_at: int, chains, config: dict) -> Result | None:
    """Check 7: the block is real, has this hash on every endpoint, and is not older than the allowed age."""
    block = _agree(chains, "block", number, need=int(config.get("rpc_min_agree", 2)))
    if block is None:
        return _reject("block_not_found")
    if block["hash"] != block_hash:
        return _reject("block_hash_mismatch")
    hours = config["max_block_age_hours"]
    if block["timestamp"] < created_at - hours * 3600:
        return _reject("block_too_old", hours=hours)
    if block["timestamp"] > created_at + config["future_tolerance_seconds"]:
        return _reject("block_after_request")
    return None


def check_chain(req: dict, created_at: int, chains, data: Data) -> Result | None:
    """Checks 6 and 7. None means the chain facts hold; `retry` means the readers failed or disagreed."""
    try:
        return (check_evidence(req["address_1"].lower(), req["address_2"].lower(), req["evidence_tx"], chains, data.config)
                or check_block(req["block_number"], req["block_hash"], created_at, chains, data.config))
    except ChainError:
        return Result("retry", "chain_unavailable")


def verify_request(text, created_at: int, chains, data: Data, existing: list[dict]) -> Result:
    req = check_offline(text, data, existing)
    if isinstance(req, Result):
        return req
    bad = check_chain(req, created_at, chains, data)
    if bad is not None:
        return bad
    record = {k: req[k] for k in KEYS if k != "v"}
    same_a1 = [row for row in existing if row["address_1"].lower() == record["address_1"].lower()]
    return Result("accepted", "accepted", row=max((r["request_no"] for r in existing), default=0) + 1, record=record,
                  state=_state(same_a1 + [record]), earlier=[row["request_no"] for row in same_a1])
