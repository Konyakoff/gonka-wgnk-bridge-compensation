"""Test tools: a throw-away signer in plain Python (RFC 6979), a fake chain and a ready-made small world.

Keys here are made up for the tests (sha256 of a label). Never use them for anything else.
"""
from __future__ import annotations

import hashlib
import hmac
import json

import purecrypto as pc
import verify_request as V

TOKEN = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
CONFIG = {"repo": "example/example", "token_contract": TOKEN, "min_transfer_units": "1000000000", "boundary_block": 26476573,
          "boundary_time": 1795421711, "max_block_age_hours": 24, "future_tolerance_seconds": 300,
          "rpc_endpoints": ["http://127.0.0.1:1/a", "http://127.0.0.1:1/b"]}
CREATED = 1797400000                     # "now" of the tests: the moment the issue was created
BLOCK = 26640000
BLOCK_HASH = "0x" + hashlib.sha256(b"fresh block").hexdigest()
EVIDENCE = "0x" + hashlib.sha256(b"evidence tx").hexdigest()


def key(label: str) -> int:
    return int.from_bytes(hashlib.sha256(("TEST ONLY " + label).encode()).digest(), "big") % (pc.N - 1) + 1


def address(priv: int) -> str:
    return pc.to_checksum(pc.pubkey_to_address(pc._mul(priv, pc.G)))


def sign_hash(h: bytes, priv: int) -> tuple[int, int, int]:
    """(r, s, recovery bit), deterministic nonce (RFC 6979), low s."""
    x, v, k = priv.to_bytes(32, "big"), b"\x01" * 32, b"\x00" * 32
    k = hmac.new(k, v + b"\x00" + x + h, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    k = hmac.new(k, v + b"\x01" + x + h, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    while True:
        v = hmac.new(k, v, hashlib.sha256).digest()
        nonce = int.from_bytes(v, "big")
        if 0 < nonce < pc.N:
            rx, ry = pc._mul(nonce, pc.G)
            r = rx % pc.N
            s = pow(nonce, -1, pc.N) * (int.from_bytes(h, "big") + r * priv) % pc.N
            if r and s:
                rec = ry & 1
                return (r, pc.N - s, rec ^ 1) if s > pc.N // 2 else (r, s, rec)
        k = hmac.new(k, v + b"\x00", hashlib.sha256).digest()
        v = hmac.new(k, v, hashlib.sha256).digest()


def sig_hex(r: int, s: int, v: int) -> str:
    return "0x" + r.to_bytes(32, "big").hex() + s.to_bytes(32, "big").hex() + "%02x" % v


def personal_sign(text: str, priv: int) -> str:
    r, s, rec = sign_hash(pc.eip191_hash(text), priv)
    return sig_hex(r, s, 27 + rec)


def topic(addr: str) -> str:
    return "0x" + "0" * 24 + addr[2:].lower()


class FakeChain:
    """Answers like rpc.Rpc, from dictionaries."""

    def __init__(self, blocks=None, txs=None, receipts=None, codes=None, down=False, forgetful=0):
        self.blocks, self.txs, self.receipts, self.codes, self.down = blocks or {}, txs or {}, receipts or {}, codes or {}, down
        self.calls, self.forgetful = 0, forgetful         # forgetful: the first N answers are "not found"

    def _get(self, table, k, default=None):
        self.calls += 1
        if self.down:
            raise V.ChainError("node is down")
        if self.forgetful:
            self.forgetful -= 1
            return None
        return table.get(k, default)

    def block(self, n): return self._get(self.blocks, n)
    def transaction(self, h): return self._get(self.txs, h)
    def receipt(self, h): return self._get(self.receipts, h)
    def code(self, a): return self._get(self.codes, a, "0x")


class World:
    """One payee (address 1) with one eligible address 2, the evidence transfer on chain and a fresh block.
    add_address_2() gives the payee one more eligible address with its own key and evidence transfer."""

    def __init__(self):
        self.k1, self.k_other = key("address 1"), key("someone else")
        self.a1, self.other = address(self.k1), address(self.k_other)
        payout = {"kind": "key address", **{o: {"wgnk_v2": "100", "gnk_native": "0", "usdt": "5", "usdc": "0", "dai": "0", "eth": "0"} for o in "123"}}
        self.data = V.Data(dict(CONFIG), {self.a1.lower(): payout, self.other.lower(): payout}, {self.a1.lower(): []})
        self.keys, self.evidence = {}, {}                     # address 2 -> its key / its evidence transaction
        self.chains = []
        self.a2 = self.add_address_2("address 2", EVIDENCE)
        self.k2 = self.keys[self.a2]

    def add_address_2(self, label: str, evidence: str | None = None) -> str:
        k = key(label)
        a2 = address(k)
        self.keys[a2], self.evidence[a2] = k, evidence or "0x" + hashlib.sha256(label.encode()).hexdigest()
        self.data.pairs[self.a1.lower()].append({
            "a2": a2.lower(), "a2_kind": "key address", "evidence_tx": self.evidence[a2], "block": 26000000,
            "time_utc": "2026-09-01T00:00:00Z", "amount": "25", "sender_checked": True, "transfers": 1, "total": "25"})
        self.chains = [self.chain(), self.chain()]
        return a2

    def chain(self, **changes) -> FakeChain:
        """A node that knows every evidence transfer of this world; `changes` alter the first one and the block."""
        a1, txs, receipts = self.a1.lower(), {}, {}
        for a2, evidence in self.evidence.items():
            txs[evidence] = {"from": a1, "to": TOKEN, "input": "0xa9059cbb" + topic(a2)[2:] + "%064x" % (25 * 10 ** 9), "block_number": 26000000}
            log = {"address": TOKEN, "topics": [V.TOPIC_TRANSFER, topic(a1), topic(a2)], "data": "0x%064x" % (25 * 10 ** 9)}
            receipts[evidence] = {"status": 1, "block_number": 26000000, "logs": [log]}
        block = {"hash": BLOCK_HASH, "timestamp": CREATED - 600}
        txs[EVIDENCE].update(changes.get("tx", {}))
        receipts[EVIDENCE].update(changes.get("receipt", {}))
        block.update(changes.get("block", {}))
        return FakeChain({BLOCK: block}, txs, receipts, changes.get("codes"))

    def request(self, a2=None, priv1=None, priv2=None, block=BLOCK, block_hash=BLOCK_HASH, **fields) -> dict:
        """A valid v2 request for (address 1, a2): both keys sign the same line. Keyword fields override the result."""
        a2 = a2 or self.a2
        text = V.canonical_text(self.a1, a2, block, block_hash)
        req = {"v": 2, "address_1": self.a1, "address_2": a2, "block_number": block, "block_hash": block_hash,
               "signature_1": personal_sign(text, priv1 or self.k1),
               "signature_2": personal_sign(text, priv2 or self.keys.get(a2, self.k_other)),
               "evidence_tx": self.evidence.get(a2, EVIDENCE), "contact_enc": ""}
        req.update(fields)
        return req

    def verify(self, req, existing=(), chains=None, created=CREATED) -> V.Result:
        text = req if isinstance(req, str) else json.dumps(req, indent=2)
        return V.verify_request(text, created, self.chains if chains is None else chains, self.data, list(existing))
