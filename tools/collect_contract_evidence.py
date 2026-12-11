#!/usr/bin/env python3
"""v0.3 (C-21): what stands behind every contract among the payees — the evidence the decisions of
registers/contract_payee_notes.csv rest on. Needs network (public Ethereum nodes, Sourcify; no key). Pure Python.

    python tools/collect_contract_evidence.py            # writes data/raw/eth/contract_evidence.json.gz

For every address of registers/contract_payee_notes.csv:
  - the code at the snapshot block and now (is it a contract, how large), from two independent nodes for "now";
  - the name of the published (verified) source code, if there is one, and of the implementation behind a proxy
    (Sourcify; the EIP-1967 implementation / beacon / admin slots are read from storage);
  - who controls it where that can be read by a standard call: owner(), Safe getOwners() / getThreshold().
For the pools listed in SHARE_TOKENS: the holders of the pool's liquidity-share token at the snapshot block, rebuilt from
the token's Transfer events. For every beneficiary of registers/contract_beneficiaries.csv: the code and the number of
transactions sent (a key address has no code and has sent transactions).

What a contract does with a token that arrives by a plain transfer cannot be read by a script; that part of the note is
written by hand from the published source code and from the WGNK transfer history (data/raw/eth/wgnk_transfers.parquet).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eip55 import keccak256                                                      # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SNAP_BLOCK = 26_443_612
RPC_HIST = "https://rpc.mevblocker.io"                                           # serves state at the snapshot block and logs
RPC_NOW = ["https://ethereum-rpc.publicnode.com", "https://rpc.mevblocker.io"]   # two independent nodes for the present state
SOURCIFY = "https://sourcify.dev/server/v2/contract/1/{a}?fields=compilation.name,proxyResolution"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SLOT_IMPL = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
SLOT_BEACON = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
SLOT_ADMIN = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
# pools of other protocols among the payees: the token that represents a share of the pool's liquidity
# (Ammalgam pair WGNK/USDT: tokens(0) = DEPOSIT_L, the liquidity-share token), and the block the pool was created in
SHARE_TOKENS = {"0xd0162a989355b507f696feec3b835f073fe092d3": {"call": ("tokens(uint256)", f"{0:064x}"), "what": "Ammalgam pair: liquidity-share token (DEPOSIT_L)",
                                                              "from_block": 26_300_000}}


def _post(url: str, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", "User-Agent": "research-client"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def rpc(url: str, method: str, params: list):
    err = None
    for i in range(7):
        try:
            r = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if "error" in r:
                raise RuntimeError(str(r["error"])[:160])
            return r["result"]
        except Exception as e:                                                   # noqa: BLE001
            err = e
            time.sleep(3 + 4 * i)
    raise RuntimeError(f"{method} failed: {err}")


def sel(sig: str) -> str:
    return "0x" + keccak256(sig.encode())[:4].hex()


def call(to: str, sig: str, args: str = "", block="latest") -> str | None:
    """eth_call; None if the contract reverts or has no such function (an answer of the node, not a network failure — not retried)."""
    payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": to, "data": sel(sig) + args}, block if block == "latest" else hex(block)]}
    err = None
    for i in range(7):
        try:
            r = _post(RPC_HIST, payload)
            return None if "error" in r else r["result"]
        except Exception as e:                                                   # noqa: BLE001
            err = e
            time.sleep(3 + 4 * i)                                               # public nodes answer 429 under load: back off
    raise RuntimeError(f"eth_call failed: {err}")


def addr_of(word: str | None) -> str | None:
    if not word or len(word) < 66 or int(word, 16) == 0 or int(word, 16) >> 160:
        return None
    return "0x" + word[-40:]


def code_size(url: str, a: str, block) -> int:
    c = rpc(url, "eth_getCode", [a, block if block == "latest" else hex(block)])
    return (len(c) - 2) // 2


def sourcify(a: str) -> dict:
    """Name of the published source code; HTTP 404 means "not published" (kept apart from "the service did not answer")."""
    for i in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(SOURCIFY.format(a=a), headers={"User-Agent": "research-client"}), timeout=30))
            return {"match": r.get("match"), "name": (r.get("compilation") or {}).get("name")}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"match": None, "name": None, "status": "not published (HTTP 404)"}
            time.sleep(1.5 + i)
        except Exception:                                                        # noqa: BLE001
            time.sleep(1.5 + i)
    return {"match": None, "name": None, "status": "no answer"}


def holders_at_snapshot(token: str, lo: int) -> dict:
    bal, n, first = {}, 0, None
    b = lo
    while b <= SNAP_BLOCK:
        e = min(b + 9_999, SNAP_BLOCK)
        for lg in rpc(RPC_HIST, "eth_getLogs", [{"address": token, "fromBlock": hex(b), "toBlock": hex(e), "topics": [TRANSFER]}]):
            f, t, v = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:], int(lg["data"], 16)
            bal[f] = bal.get(f, 0) - v
            bal[t] = bal.get(t, 0) + v
            n += 1
            first = first or int(lg["blockNumber"], 16)
        b = e + 1
        time.sleep(0.2)
    hold = {k: v for k, v in bal.items() if v > 0 and int(k, 16) != 0}
    supply = int(call(token, "totalSupply()", block=SNAP_BLOCK) or "0x0", 16)
    return {"token": token, "transfer_events_to_snapshot": n, "first_event_block": first, "total_supply_at_snapshot": str(supply),
            "holders_at_snapshot": {k: str(v) for k, v in sorted(hold.items(), key=lambda x: -x[1])}, "sum_of_holders": str(sum(hold.values()))}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "data" / "raw" / "eth" / "contract_evidence.json.gz"))
    args = ap.parse_args()
    notes = list(csv.DictReader(open(REPO / "registers" / "contract_payee_notes.csv")))
    ben_path = REPO / "registers" / "contract_beneficiaries.csv"
    bens = sorted({r["beneficiary_eth_address"] for r in csv.DictReader(open(ben_path))}) if ben_path.exists() else []
    head = rpc(RPC_NOW[0], "eth_getBlockByNumber", ["latest", False])
    now = int(head["number"], 16) - 12                                           # a block both nodes surely have
    out = {"read_at_block": now, "snapshot_block": SNAP_BLOCK, "collected_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
           "method": "eth_getCode at the snapshot block and at read_at_block (two nodes), eth_getStorageAt for EIP-1967 slots, eth_call owner()/getOwners()/"
                     "getThreshold(), Sourcify v2 for the names of published source code, Transfer logs of pool share tokens up to the snapshot block",
           "nodes": {"history_and_logs": RPC_HIST, "now": RPC_NOW}, "contracts": {}, "share_tokens": {}, "beneficiaries": {}}
    for r in notes:
        a = r["payee_eth_address"]
        sizes = [code_size(u, a, now) for u in RPC_NOW]
        if len(set(sizes)) != 1:
            raise SystemExit(f"{a}: the two nodes disagree about the code size: {sizes}")
        rd = lambda blk: {k: addr_of(rpc(RPC_HIST, "eth_getStorageAt", [a, s, hex(blk)])) for k, s in (("implementation", SLOT_IMPL), ("beacon", SLOT_BEACON), ("admin", SLOT_ADMIN))}
        slots, slots_snap = rd(now), rd(SNAP_BLOCK)
        impl = slots["implementation"] or (addr_of(call(slots["beacon"], "implementation()", block=now)) if slots["beacon"] else None)
        code_now = rpc(RPC_NOW[0], "eth_getCode", [a, hex(now)])
        if not impl and code_now.startswith("0x363d3d373d3d3d363d73") and len(code_now) == 92:      # EIP-1167 minimal proxy: the target is in the code
            impl = "0x" + code_now[22:62]
        src = sourcify(a)
        rec = {"code_bytes_at_snapshot": code_size(RPC_HIST, a, SNAP_BLOCK), "code_bytes_now": sizes[0], "published_source": src, "eip1967": slots, "eip1967_at_snapshot": slots_snap,
               "implementation": impl, "implementation_source": sourcify(impl) if impl else None, "owner": addr_of(call(a, "owner()", block=now)),
               "owner_at_snapshot": addr_of(call(a, "owner()", block=SNAP_BLOCK))}
        own = call(a, "getOwners()", block=now)
        if own and len(own) > 130:                                               # Safe: dynamic array of owners
            k = int(own[66:130], 16)
            rec["safe_owners"] = ["0x" + own[130 + 64 * i + 24:130 + 64 * (i + 1)] for i in range(k)]
            rec["safe_threshold"] = int(call(a, "getThreshold()", block=now) or "0x0", 16)
        out["contracts"][a] = rec
        print(a, rec["code_bytes_at_snapshot"], rec["code_bytes_now"], src.get("name"), "->", (rec["implementation_source"] or {}).get("name"), "| owner", rec["owner"], flush=True)
        time.sleep(0.8)
    for pool, cfg in SHARE_TOKENS.items():
        token = addr_of(call(pool, *cfg["call"]))
        if not token:
            raise SystemExit(f"{pool}: the share token cannot be read")
        out["share_tokens"][pool] = {"what": cfg["what"], **holders_at_snapshot(token, cfg["from_block"])}
        print(pool, "share token", token, "holders", len(out["share_tokens"][pool]["holders_at_snapshot"]), flush=True)
    holders = {h for st in out["share_tokens"].values() for h in st["holders_at_snapshot"]}
    for a in sorted(set(bens) | holders):
        out["beneficiaries"][a] = {"code_bytes_at_snapshot": code_size(RPC_HIST, a, SNAP_BLOCK), "code_bytes_now": code_size(RPC_NOW[0], a, now),
                                   "transactions_sent_now": int(rpc(RPC_NOW[0], "eth_getTransactionCount", [a, hex(now)]), 16)}
        time.sleep(0.2)
    with gzip.GzipFile(args.out, "wb", mtime=0) as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True).encode())
    print(json.dumps({"contracts": len(out["contracts"]), "pools_with_share_tokens": len(out["share_tokens"]), "beneficiaries": len(out["beneficiaries"]),
                      "read_at_block": now}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
