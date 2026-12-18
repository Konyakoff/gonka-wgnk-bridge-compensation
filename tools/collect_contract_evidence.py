#!/usr/bin/env python3
"""What stands behind every contract among the payees (v0.3: C-21; v0.4: C-22) — the evidence the decisions of
registers/contract_payee_notes.csv rest on. Needs network (public Ethereum nodes, Sourcify; no key). Pure Python.

    python tools/collect_contract_evidence.py            # writes data/raw/eth/contract_evidence.json.gz

For every address of registers/contract_payee_notes.csv:
  - the code at the snapshot block and now (is it a contract, how large), from two independent nodes for "now";
  - the name of the published (verified) source code, if there is one, and of the implementation behind a proxy
    (Sourcify; the EIP-1967 implementation / beacon / admin slots are read from storage);
  - who controls it where that can be read by a standard call: owner(), Safe getOwners() / getThreshold().
For the pools listed in SHARE_TOKENS: the holders of the pool's liquidity-share token at the snapshot block, rebuilt from
the token's Transfer events; since v0.4 also the holders of its liquidity-debt token and the supply of the pool's other
accounting tokens (the split is by the net position: shares minus debt). Since v0.4, `ledgers`: the offers of the order-book
market (who the maker of each offer is and what it holds in escrow) and the accounts of the fee vault (what the vault's own
books give to each account named in registers/contract_beneficiaries.csv and contract_amounts_not_issued.csv, and its total). For every beneficiary of registers/contract_beneficiaries.csv: the code and the number of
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
import os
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
RPC_HIST = os.environ.get("ETH_RPC_HIST", "https://rpc.mevblocker.io")           # serves state at the snapshot block and logs; may be given in the environment
RPC_NOW = ["https://ethereum-rpc.publicnode.com", "https://rpc.mevblocker.io"]   # two independent nodes for the present state
SOURCIFY = "https://sourcify.dev/server/v2/contract/1/{a}?fields=compilation.name,proxyResolution"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SLOT_IMPL = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
SLOT_BEACON = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
SLOT_ADMIN = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
# pools of other protocols among the payees: the token that represents a share of the pool's liquidity
# (Ammalgam pair WGNK/USDT: tokens(0) = DEPOSIT_L, the liquidity-share token), and the block the pool was created in
SHARE_TOKENS = {"0xd0162a989355b507f696feec3b835f073fe092d3": {"call": ("tokens(uint256)", f"{0:064x}"), "what": "Ammalgam pair: liquidity-share token (DEPOSIT_L)",
                                                              "from_block": 26_300_000,
                                                              "debt_call": ("tokens(uint256)", f"{3:064x}"), "debt_what": "Ammalgam pair: liquidity-debt token (BORROW_L)",
                                                              "other_tokens": {"DEPOSIT_X": 1, "DEPOSIT_Y": 2, "BORROW_X": 4, "BORROW_Y": 5}}}
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
MARKET = "0xa1e16bc461142117207382f02f365407722bfca7"            # GonkaMarketV2: offers(id) → maker, …, escrow
FEE_VAULT = "0x00700052c0608f670705380a4900e0a8080010cc"         # AugustusFeeVault: getBalance(token, account), allocatedFees(token)


def pad(a: str) -> str:
    return a[2:].lower().rjust(64, "0")


def ledgers() -> dict:
    """v0.4: the contract's own record of whose tokens it holds, at the snapshot block."""
    out = {}
    n = int(call(MARKET, "count()", block=SNAP_BLOCK) or "0x0", 16)
    offers = {}
    for i in range(1, n + 1):
        w = call(MARKET, "offers(uint256)", f"{i:064x}", SNAP_BLOCK)
        f = [w[2 + 64 * k:66 + 64 * k] for k in range(11)]
        offers[str(i)] = {"maker": "0x" + f[0][24:], "quote": "0x" + f[1][24:], "sells": bool(int(f[2], 16)), "status": int(f[4], 16), "remaining": str(int(f[6], 16)),
                          "escrow": str(int(f[8], 16)), "proceeds": str(int(f[9], 16))}
    out["market_offers"] = {"contract": MARKET, "count": n, "offers": offers, "wgnk_balance": str(int(call(WGNK, "balanceOf(address)", pad(MARKET), SNAP_BLOCK), 16)),
                            "wgnk_in_escrow_of_sell_offers": str(sum(int(o["escrow"]) for o in offers.values() if o["sells"] and o["status"] == 0))}
    accounts = set()
    for name, col in (("contract_beneficiaries.csv", "beneficiary_eth_address"),):
        for r in csv.DictReader(open(REPO / "registers" / name)):
            if r["contract_eth_address"] == FEE_VAULT:
                accounts.add(r[col])
    ni = REPO / "registers" / "contract_amounts_not_issued.csv"
    if ni.exists():
        for r in csv.DictReader(open(ni)):
            if r["contract_eth_address"] == FEE_VAULT:
                accounts |= {w for w in r["part"].split() if w.startswith("0x") and len(w) == 42}
    acc = {a: str(int(call(FEE_VAULT, "getBalance(address,address)", pad(WGNK) + pad(a), SNAP_BLOCK) or "0x0", 16)) for a in sorted(accounts)}
    out["fee_vault_accounts"] = {"contract": FEE_VAULT, "accounts": acc, "sum_of_accounts": str(sum(int(v) for v in acc.values())),
                                 "allocatedFees": str(int(call(FEE_VAULT, "allocatedFees(address)", pad(WGNK), SNAP_BLOCK) or "0x0", 16)),
                                 "wgnk_balance": str(int(call(WGNK, "balanceOf(address)", pad(FEE_VAULT), SNAP_BLOCK), 16))}
    return out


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
                     "getThreshold(), Sourcify v2 for the names of published source code, Transfer logs of pool share and debt tokens up to the snapshot block, "
                     "eth_call of the market's offers() and of the fee vault's getBalance() / allocatedFees() at the snapshot block",
           # the address of a node given in the environment may carry a key: it is never written into the data
           "nodes": {"history_and_logs": RPC_HIST if "ETH_RPC_HIST" not in os.environ else "a node given in the environment, address not recorded", "now": RPC_NOW}, "contracts": {}, "share_tokens": {}, "beneficiaries": {}}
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
        if cfg.get("debt_call"):                                                 # v0.4: the debt token of the same pool, and its other accounting tokens
            debt = addr_of(call(pool, *cfg["debt_call"], block=SNAP_BLOCK))
            out["share_tokens"][pool]["debt_token"] = {"what": cfg["debt_what"], **holders_at_snapshot(debt, cfg["from_block"])}
            out["share_tokens"][pool]["other_tokens_supply_at_snapshot"] = {
                name: str(int(call(addr_of(call(pool, "tokens(uint256)", f"{i:064x}", SNAP_BLOCK)), "totalSupply()", block=SNAP_BLOCK) or "0x0", 16)) for name, i in cfg["other_tokens"].items()}
            print(pool, "debt token", debt, "holders", len(out["share_tokens"][pool]["debt_token"]["holders_at_snapshot"]), flush=True)
    out["ledgers"] = ledgers()
    print("ledgers", {k: {kk: vv for kk, vv in v.items() if kk != "offers"} for k, v in out["ledgers"].items()}, flush=True)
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
