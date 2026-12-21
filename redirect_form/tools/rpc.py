"""Read-only Ethereum JSON-RPC readers over plain urllib (no dependencies).

One `Rpc` per endpoint. Answers are cut down to the few fields the checks use and normalised to lower case,
so that the answers of independent endpoints can be compared with `==`. An endpoint is not trusted:
anything that does not look like the expected answer raises ChainError ("this reader cannot answer now").

The readers are a POOL (make_readers): the public nodes of `rpc_endpoints` and `rpc_endpoints_more` in
docs/config.json (the page itself reads a recent block from `rpc_endpoints` only), plus, for the
robot only, optional reserve nodes from the environment variable REDIRECT_RPC_EXTRA (a repository secret; such a
node may need a key, so its address is never printed — it is called "extra-1"). A public node can be down, limit
the request rate or answer "not found" for something that exists, so no single node is required: see
verify_request._agree for the rule by which the answers of the pool are taken.

usable() keeps, for one run, the readers that return the known hash of the boundary block (a constant of
docs/config.json): a node that is down, lags far behind or follows another chain is left out and named in the log.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from verify_request import ChainError

RE_HEX = re.compile(r"0x[0-9a-f]*")


def _hex(x, exact: int | None = None) -> str:
    if not isinstance(x, str) or not RE_HEX.fullmatch(x.lower()) or (exact is not None and len(x) != 2 + exact):
        raise ChainError("unexpected value in an RPC answer")
    return x.lower()


class Rpc:
    def __init__(self, url: str, timeout: int = 8, label: str | None = None, public: bool = True):
        self.url, self.timeout, self.public = url, timeout, public
        self.label = label or (urllib.parse.urlsplit(url).hostname or "reader")     # what the log calls this reader

    def call(self, method: str, params: list):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json", "User-Agent": "redirect-form-robot"})
        for pause in (1, None):                     # public nodes limit the request rate: one polite retry
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    answer = json.loads(resp.read(8_000_000))
                break
            except urllib.error.HTTPError as e:     # the reason is kept for the log; never the address or the body
                why = f"HTTP {e.code}"
            except (OSError, ValueError) as e:
                why = type(e).__name__
            if pause is None:
                raise ChainError(why) from None
            time.sleep(pause)
        if not isinstance(answer, dict) or "result" not in answer or answer.get("error"):
            raise ChainError(f"error answer to {method}")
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


def make_readers(config: dict, env=None) -> list[Rpc]:
    """The pool: every public node of the configuration, then the reserve nodes of REDIRECT_RPC_EXTRA (if set)."""
    env = os.environ if env is None else env
    readers = [Rpc(u) for u in [*config["rpc_endpoints"], *config.get("rpc_endpoints_more", [])]]
    extra = [u for u in re.split(r"[\s,]+", env.get("REDIRECT_RPC_EXTRA") or "") if u.startswith("https://")]
    return readers + [Rpc(u, label=f"extra-{i}", public=False) for i, u in enumerate(extra, 1)]


def usable(readers: list, config: dict, say=print) -> list:
    """The readers that can be asked in this run: each must return the known hash of the boundary block."""
    want, good = config.get("boundary_block_hash"), []
    for r in readers:
        try:
            b = r.block(config["boundary_block"])
            why = ("boundary block not found" if b is None else
                   "ok" if want is None or b["hash"] == want else "another hash for the boundary block")
        except ChainError as e:
            why = str(e)
        say(f"reader {getattr(r, 'label', 'reader')}: {why}")
        if why == "ok":
            good.append(r)
    return good
