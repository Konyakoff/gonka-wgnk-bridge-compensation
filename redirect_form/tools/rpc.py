"""Read-only Ethereum JSON-RPC reader over plain urllib (no dependencies, no keys).

One `Rpc` per endpoint. Answers are cut down to the few fields the checks use and normalised to lower case,
so that the answers of two independent endpoints can be compared with `==`. An endpoint is not trusted:
anything that does not look like the expected answer raises ChainError ("cannot decide now").
"""
from __future__ import annotations

import json
import re
import time
import urllib.request

from verify_request import ChainError

RE_HEX = re.compile(r"0x[0-9a-f]*")


def _hex(x, exact: int | None = None) -> str:
    if not isinstance(x, str) or not RE_HEX.fullmatch(x.lower()) or (exact is not None and len(x) != 2 + exact):
        raise ChainError("unexpected value in an RPC answer")
    return x.lower()


class Rpc:
    def __init__(self, url: str, timeout: int = 20):
        self.url, self.timeout = url, timeout

    def call(self, method: str, params: list):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json", "User-Agent": "redirect-form-robot"})
        for pause in (1, 4, None):                  # public nodes limit the request rate: two polite retries
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    answer = json.loads(resp.read(8_000_000))
                break
            except (OSError, ValueError) as e:
                if pause is None:
                    raise ChainError(f"{self.url}: {type(e).__name__}") from None
                time.sleep(pause)
        if not isinstance(answer, dict) or "result" not in answer or answer.get("error"):
            raise ChainError(f"{self.url}: error answer to {method}")
        return answer["result"]

    def block(self, number: int) -> dict | None:
        b = self.call("eth_getBlockByNumber", [hex(number), False])
        if b is None:
            return None
        if not isinstance(b, dict) or int(_hex(b.get("number")), 16) != number:
            raise ChainError("unexpected block answer")
        return {"hash": _hex(b.get("hash"), 64), "timestamp": int(_hex(b.get("timestamp")), 16)}

    def transaction(self, tx_hash: str) -> dict | None:
        t = self.call("eth_getTransactionByHash", [tx_hash])
        if t is None or (isinstance(t, dict) and t.get("blockNumber") is None):
            return None
        if not isinstance(t, dict) or _hex(t.get("hash"), 64) != tx_hash:
            raise ChainError("unexpected transaction answer")
        return {"from": _hex(t.get("from"), 40), "to": _hex(t["to"], 40) if t.get("to") else None,
                "input": _hex(t.get("input")), "block_number": int(_hex(t.get("blockNumber")), 16)}

    def receipt(self, tx_hash: str) -> dict | None:
        r = self.call("eth_getTransactionReceipt", [tx_hash])
        if r is None:
            return None
        if not isinstance(r, dict) or _hex(r.get("transactionHash"), 64) != tx_hash or not isinstance(r.get("logs"), list):
            raise ChainError("unexpected receipt answer")
        logs = [{"address": _hex(lg.get("address"), 40), "topics": [_hex(t, 64) for t in lg.get("topics") or []],
                 "data": _hex(lg.get("data"))} for lg in r["logs"] if isinstance(lg, dict)]
        return {"status": int(_hex(r.get("status")), 16), "block_number": int(_hex(r.get("blockNumber")), 16), "logs": logs}

    def code(self, address: str) -> str:
        return _hex(self.call("eth_getCode", [address, "latest"]))
