#!/usr/bin/env python3
"""v0.4 (C-24): who held the WGNK that two token bridges of other networks kept on Ethereum at the snapshot.

    python tools/collect_bridged_wgnk.py            # writes data/raw/bridges/bridged_wgnk.json.gz

A bridge of another network locks WGNK on Ethereum and issues a wrapped token on the other network; the holders of that
wrapped token are the bridge's own record of whose the locked WGNK is. The script reads, at the moment of the snapshot
(Ethereum block 26,443,612; on another network — the last block not later than that block's time):

  Ethereum   the bridge's WGNK balance and its own accounting of it (Wormhole: outstandingBridged; deBridge: locked balance
             and collected fees);
  Arbitrum   the wrapped WGNK of the Wormhole Token Bridge: supply, every holder (rebuilt from Transfer logs), what each
             holder is (key address or contract). For the Uniswap v4 PoolManager among the holders: the pools with this
             token, every liquidity position in them and its owner, and the protocol fees accrued in the token;
  HyperEVM   the wrapped WGNK of deBridge: supply, every holder, what each holder is;
  Solana     the wrapped WGNK of the Wormhole Token Bridge: supply and the largest token accounts with their owners (the
             present state; the script also counts the transactions of each account after the snapshot time).

Needs network and nodes that serve historic state and logs. The nodes are taken from the environment (ETH_RPC, ARB_RPC,
HYPER_RPC, SOL_RPC); the defaults are public nodes, which may refuse historic queries. The raw answers are stored; the shares
of registers/contract_beneficiaries.csv are derived from them by hand and checked by tools/check_payee_addresses.py.
Standard library only.
"""
from __future__ import annotations

import argparse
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
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
RPC = {"eth": os.environ.get("ETH_RPC", "https://rpc.mevblocker.io"), "arb": os.environ.get("ARB_RPC", "https://arbitrum.gateway.tenderly.co"),
       "hyper": os.environ.get("HYPER_RPC", "https://rpc.hyperliquid.xyz/evm"), "sol": os.environ.get("SOL_RPC", "https://api.mainnet-beta.solana.com")}
WORMHOLE_ETH = "0x3ee18b2214aff97000d974cf647e7c347e8fa585"       # Wormhole Token Bridge on Ethereum
WORMHOLE_ARB = "0x0b2402144bb366a632d14b83f244d2e0e21bd39c"       # Wormhole Token Bridge on Arbitrum
DEBRIDGE_GATE = "0x43de2d77bf8027e25dbd179b491e8d64f38398aa"      # DeBridgeGate, the same address on Ethereum and HyperEVM
V4_POOL_MANAGER_ARB = "0x360e68faccca8ca495c1b759fd9eee466db9fb32"
V4_POSITION_MANAGER_ARB = "0xd88f38f930b7952f2db2432cb002e7abbf3dd869"
SOL_WRAPPED_MINT = "69BfE1WXH7vtzg4qbyQuWeaEm2JteuBDAT3SFbXS25pb"   # Wormhole-wrapped WGNK on Solana (mint authority checked below)
SOL_WORMHOLE_MINT_AUTHORITY = "BCD75RNBHrJJpW4dXVagL5mPjzRLnVZq4YirJdjEYMV7"
ZERO = "0x" + "0" * 40


def topic(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()


def sel(sig: str) -> str:
    return topic(sig)[:10]


T_TRANSFER = topic("Transfer(address,address,uint256)")
T_INIT = topic("Initialize(bytes32,address,address,uint24,int24,address,uint160,int24)")
T_MODIFY = topic("ModifyLiquidity(bytes32,address,int24,int24,int256,bytes32)")


def _safe(s: str) -> str:
    for u in RPC.values():                                                       # a node address may carry a key: never print it
        s = s.replace(u, "<node>")
    return s


def rpc(net: str, method: str, params: list, soft: bool = False):
    err = None
    for i in range(6):
        try:
            req = urllib.request.Request(RPC[net], data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                         headers={"Content-Type": "application/json", "User-Agent": "research-client"})
            r = json.load(urllib.request.urlopen(req, timeout=90))
            if "error" in r:
                if soft:
                    return {"error": _safe(str(r["error"]))[:200]}
                raise RuntimeError(_safe(str(r["error"]))[:200])
            return r["result"]
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            time.sleep(2 + 3 * i)
        except Exception as e:                                                   # noqa: BLE001
            err = _safe(str(e))[:200]
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"{net} {method} failed: {err}")


def call(net: str, to: str, data: str, block) -> str | None:
    r = rpc(net, "eth_call", [{"to": to, "data": data}, block if isinstance(block, str) else hex(block)], soft=True)
    return None if isinstance(r, dict) else r


def uint(net, to, data, block):
    w = call(net, to, data, block)
    return int(w, 16) if w and w != "0x" else None


def pad(a: str) -> str:
    return a[2:].lower().rjust(64, "0")


def addr(word: str) -> str:
    return "0x" + word[-40:]


def code_bytes(net: str, a: str, block="latest") -> int:
    c = rpc(net, "eth_getCode", [a, block if isinstance(block, str) else hex(block)])
    return (len(c) - 2) // 2


def kind(net: str, a: str, block="latest") -> str:
    c = rpc(net, "eth_getCode", [a, block if isinstance(block, str) else hex(block)])
    return "key address" if c == "0x" else ("key address with EIP-7702 delegation" if c.startswith("0xef0100") else "contract")


def block_at(net: str, ts: int) -> int:
    """The last block of the network with a timestamp not later than ts (binary search)."""
    lo, hi = 1, int(rpc(net, "eth_blockNumber", []), 16)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if int(rpc(net, "eth_getBlockByNumber", [hex(mid), False])["timestamp"], 16) <= ts:
            lo = mid
        else:
            hi = mid - 1
    return lo


def first_block_with_code(net: str, a: str, hi: int) -> int:
    lo = 1
    while lo < hi:
        mid = (lo + hi) // 2
        if code_bytes(net, a, mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def logs(net: str, address: str, topics: list, lo: int, hi: int) -> list:
    """eth_getLogs over [lo, hi] with a range that shrinks when the node refuses it."""
    out, step, b = [], 2_000_000, lo
    while b <= hi:
        e = min(b + step - 1, hi)
        r = rpc(net, "eth_getLogs", [{"address": address, "topics": topics, "fromBlock": hex(b), "toBlock": hex(e)}], soft=True)
        if isinstance(r, dict):
            if step <= 500:
                raise RuntimeError(f"{net}: eth_getLogs refused even a range of {step} blocks: {r['error']}")
            step //= 4
            continue
        out += r
        b = e + 1
    return out


def holders(net: str, token: str, lo: int, hi: int) -> tuple[dict, int]:
    bal, lg = {}, logs(net, token, [T_TRANSFER], lo, hi)
    for x in lg:
        f, t, v = addr(x["topics"][1]), addr(x["topics"][2]), int(x["data"], 16)
        bal[f] = bal.get(f, 0) - v
        bal[t] = bal.get(t, 0) + v
    return {k: v for k, v in bal.items() if v > 0 and k != ZERO}, len(lg)


def int24(word: str) -> int:
    v = int(word, 16) & 0xFFFFFF
    return v - (1 << 24) if v >> 23 else v


def int256(word: str) -> int:
    v = int(word, 16)
    return v - (1 << 256) if v >> 255 else v


def ethereum(ts: int) -> dict:
    bal = lambda a: uint("eth", WGNK, sel("balanceOf(address)") + pad(a), SNAP_BLOCK)   # noqa: E731
    did = call("eth", DEBRIDGE_GATE, sel("getDebridgeId(uint256,address)") + f"{1:064x}" + pad(WGNK), SNAP_BLOCK)
    info = call("eth", DEBRIDGE_GATE, sel("getDebridge(bytes32)") + did[2:], SNAP_BLOCK)
    fee = call("eth", DEBRIDGE_GATE, sel("getDebridgeFeeInfo(bytes32)") + did[2:], SNAP_BLOCK)
    return {"snapshot_block": SNAP_BLOCK, "snapshot_time": ts,
            "wormhole": {"bridge": WORMHOLE_ETH, "wgnk_balance_units": str(bal(WORMHOLE_ETH)),
                         "outstandingBridged_8_decimals": str(uint("eth", WORMHOLE_ETH, sel("outstandingBridged(address)") + pad(WGNK), SNAP_BLOCK))},
            "debridge": {"gate": DEBRIDGE_GATE, "wgnk_balance_units": str(bal(DEBRIDGE_GATE)), "debridge_id": did,
                         "locked_balance_units": str(int(info[2 + 64 * 2:2 + 64 * 3], 16)), "token_in_record": addr(info[2 + 64 * 4:2 + 64 * 5]),
                         "collected_fees_units": str(int(fee[2:66], 16)), "withdrawn_fees_units": str(int(fee[66:130], 16))}}


def arbitrum(ts: int) -> dict:
    blk = block_at("arb", ts)
    tok = addr(call("arb", WORMHOLE_ARB, sel("wrappedAsset(uint16,bytes32)") + f"{2:064x}" + pad(WGNK), "latest"))
    first = first_block_with_code("arb", tok, blk)
    hold, n = holders("arb", tok, first, blk)
    out = {"network": "Arbitrum One", "wrapped_token": tok, "decimals": uint("arb", tok, sel("decimals()"), blk), "block_at_snapshot_time": blk,
           "token_first_block": first, "total_supply_units": str(uint("arb", tok, sel("totalSupply()"), blk)), "transfer_events": n, "holders": []}
    for a, v in sorted(hold.items(), key=lambda x: -x[1]):
        out["holders"].append({"address": a, "units": str(v), "balance_of_at_block": str(uint("arb", tok, sel("balanceOf(address)") + pad(a), blk)),
                               "kind_on_arbitrum": kind("arb", a, blk), "kind_on_ethereum_now": kind("eth", a), "transactions_sent_on_ethereum": int(rpc("eth", "eth_getTransactionCount", [a, "latest"]), 16)})
    out["sum_of_holders_units"] = str(sum(hold.values()))
    # Uniswap v4: the pools of the PoolManager that hold this token, and every liquidity position in them
    pm = {"pool_manager": V4_POOL_MANAGER_ARB, "position_manager": V4_POSITION_MANAGER_ARB,
          "token_balance_units": str(hold.get(V4_POOL_MANAGER_ARB, 0)),
          "protocol_fees_accrued_units": str(uint("arb", V4_POOL_MANAGER_ARB, sel("protocolFeesAccrued(address)") + pad(tok), blk)), "pools": []}
    inits = logs("arb", V4_POOL_MANAGER_ARB, [T_INIT, None, "0x" + pad(tok)], first, blk) + logs("arb", V4_POOL_MANAGER_ARB, [T_INIT, None, None, "0x" + pad(tok)], first, blk)
    for x in inits:
        pid, d = x["topics"][1], x["data"][2:]
        pool = {"pool_id": pid, "currency0": addr(x["topics"][2]), "currency1": addr(x["topics"][3]), "fee": int(d[0:64], 16), "tick_spacing": int24(d[64:128]),
                "hooks": addr(d[128:192]), "initialized_block": int(x["blockNumber"], 16), "positions": {}}
        for m in logs("arb", V4_POOL_MANAGER_ARB, [T_MODIFY, pid], pool["initialized_block"], blk):
            dd = m["data"][2:]
            key = f"{addr(m['topics'][2])}:{int24(dd[0:64])}:{int24(dd[64:128])}:0x{dd[192:256]}"
            p = pool["positions"].setdefault(key, {"sender": addr(m["topics"][2]), "tick_lower": int24(dd[0:64]), "tick_upper": int24(dd[64:128]), "salt": "0x" + dd[192:256],
                                                   "liquidity": 0, "events": 0})
            p["liquidity"] += int256(dd[128:192])
            p["events"] += 1
        for p in pool["positions"].values():
            p["liquidity"] = str(p["liquidity"])
            if p["sender"] == V4_POSITION_MANAGER_ARB:                           # a position held through the PositionManager: the salt is the NFT id
                tid = int(p["salt"], 16)
                w = call("arb", V4_POSITION_MANAGER_ARB, sel("ownerOf(uint256)") + f"{tid:064x}", blk)
                p["nft_id"] = tid
                p["owner_at_block"] = addr(w) if w and w != "0x" else None
                if p["owner_at_block"]:
                    p["owner_kind_on_arbitrum"] = kind("arb", p["owner_at_block"], blk)
                    p["owner_kind_on_ethereum_now"] = kind("eth", p["owner_at_block"])
        pool["positions"] = list(pool["positions"].values())
        pm["pools"].append(pool)
    out["uniswap_v4"] = pm
    return out


def hyperevm(ts: int) -> dict:
    blk = block_at("hyper", ts)
    did = call("hyper", DEBRIDGE_GATE, sel("getDebridgeId(uint256,address)") + f"{1:064x}" + pad(WGNK), "latest")
    info = call("hyper", DEBRIDGE_GATE, sel("getDebridge(bytes32)") + did[2:], blk)
    tok = addr(info[2 + 64 * 4:2 + 64 * 5])
    first = first_block_with_code("hyper", tok, blk)
    hold, n = holders("hyper", tok, first, blk)
    out = {"network": "HyperEVM", "gate": DEBRIDGE_GATE, "debridge_id": did, "wrapped_token": tok, "decimals": uint("hyper", tok, sel("decimals()"), blk),
           "block_at_snapshot_time": blk, "token_first_block": first, "total_supply_units": str(uint("hyper", tok, sel("totalSupply()"), blk)), "transfer_events": n, "holders": []}
    for a, v in sorted(hold.items(), key=lambda x: -x[1]):
        out["holders"].append({"address": a, "units": str(v), "balance_of_at_block": str(uint("hyper", tok, sel("balanceOf(address)") + pad(a), blk)),
                               "kind_on_hyperevm": kind("hyper", a, blk), "kind_on_ethereum_now": kind("eth", a), "transactions_sent_on_ethereum": int(rpc("eth", "eth_getTransactionCount", [a, "latest"]), 16)})
    out["sum_of_holders_units"] = str(sum(hold.values()))
    return out


def solana(ts: int) -> dict:
    m = rpc("sol", "getAccountInfo", [SOL_WRAPPED_MINT, {"encoding": "jsonParsed"}])["value"]["data"]["parsed"]["info"]
    if m.get("mintAuthority") != SOL_WORMHOLE_MINT_AUTHORITY:
        raise SystemExit("the Solana mint is not a Wormhole-wrapped token")
    out = {"network": "Solana", "wrapped_mint": SOL_WRAPPED_MINT, "mint_authority": m["mintAuthority"], "decimals": m["decimals"], "supply_units_now": m["supply"], "accounts": []}
    for x in rpc("sol", "getTokenLargestAccounts", [SOL_WRAPPED_MINT])["value"]:
        info = rpc("sol", "getAccountInfo", [x["address"], {"encoding": "jsonParsed"}])["value"]["data"]["parsed"]["info"]
        sigs = rpc("sol", "getSignaturesForAddress", [x["address"], {"limit": 1000}])
        own = rpc("sol", "getAccountInfo", [info["owner"], {"encoding": "jsonParsed"}])["value"] or {}
        out["accounts"].append({"token_account": x["address"], "owner": info["owner"], "owner_program": own.get("owner"), "units_now": x["amount"],
                                "transactions_read": len(sigs), "transactions_after_snapshot_time": sum(1 for s in sigs if (s.get("blockTime") or 0) > ts),
                                "last_transaction_time": max([(s.get("blockTime") or 0) for s in sigs] or [0])})
        time.sleep(0.3)
    out["sum_of_accounts_units_now"] = str(sum(int(a["units_now"]) for a in out["accounts"]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "data" / "raw" / "bridges" / "bridged_wgnk.json.gz"))
    args = ap.parse_args()
    ts = int(rpc("eth", "eth_getBlockByNumber", [hex(SNAP_BLOCK), False])["timestamp"], 16)
    out = {"collected_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "snapshot_block_ethereum": SNAP_BLOCK, "snapshot_time": ts,
           "method": "state by eth_call / eth_getCode at the block of the snapshot time, holders rebuilt from Transfer logs, Uniswap v4 positions from "
                     "Initialize and ModifyLiquidity logs of the PoolManager; Solana: present state of the mint and its token accounts",
           "ethereum": ethereum(ts)}
    print("ethereum", out["ethereum"], flush=True)
    for name, fn in (("arbitrum", arbitrum), ("hyperevm", hyperevm), ("solana", solana)):
        out[name] = fn(ts)
        print(name, {k: v for k, v in out[name].items() if k not in ("holders", "accounts", "uniswap_v4")}, flush=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(args.out, "wb", mtime=0) as f:
        f.write(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True).encode())
    print("written", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
