#!/usr/bin/env python3
"""Шаг 4 сбора (сеть): обёрнутые WGNK в других сетях — только для сверки утверждений проверяющего о мостах.

Wormhole: обёрнутый токен в Arbitrum (держатели на момент снимка по журналу Transfer, вид каждого держателя) и в Solana
(счета владельца, названного проверяющим; текущий выпуск токена). deBridge: обёрнутый токен в HyperEVM (выпуск на момент
снимка, остатки адресов, названных проверяющим). Результат: 01_raw/bridges/*.json.
"""
from __future__ import annotations

import sys
import time

sys.dont_write_bytecode = True
from lib import SNAP, TRANSFER, WGNK, addr_of, call, etherscan, pad, rpc, save, sel  # noqa: E402

ARB_TB = "0x0b2402144bb366a632d14b83f244d2e0e21bd39c"          # Wormhole Token Bridge в Arbitrum
ETH_TB = "0x3ee18b2214aff97000d974cf647e7c347e8fa585"
DEB_GATE = "0x43de2d77bf8027e25dbd179b491e8d64f38398aa"
SOL_OWNER = "BtLPb8MDCi8JoDNpEuV39GxMfNfMcJKmNqEB3UUCwQsk"
SOL_WORMHOLE_MINT_AUTH = "BCD75RNBHrJJpW4dXVagL5mPjzRLnVZq4YirJdjEYMV7"   # проверяется по ответу сети, а не принимается на веру
SQ_ARB = ["0x824b8734da970f4746ee10248ee2a7b596881139", "0x3e0954d9b32f823aff2f66173ffed5f453dedd93"]
SQ_DEB = ["0x391276932b5105c2db8ee928dfd8872564d6d246", "0x35b3ccaab75fdad1ff1b8e32e4aeb0c17e5bbda4", "0x64eb4bbcf7395232c7330801027cc7d53d72f1da",
          "0x05008c08a20579ca5b9511f4a7b446479863e5e1", "0x3692dea4346c95eb3957d8022c40373ab2a21369", "0xde5ce22a56ed76bf7054121500b23a718399feb7",
          "0x6d7a3177f3500bea64914642a49d0b5c0a7dae6d", "0xdfc8be0ad2171adece51272bc8bdcfc6088ae5ba"]


def block_at(net: str, ts: int, source="alchemy") -> int:
    """Последний блок сети с временем <= ts (двоичный поиск)."""
    hi = int(rpc(net, "eth_blockNumber", [], source=source), 16)
    lo = 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        t = int(rpc(net, "eth_getBlockByNumber", [hex(mid), False], source=source)["timestamp"], 16)
        if t <= ts:
            lo = mid
        else:
            hi = mid - 1
    return lo


def uint(net, to, data, blk, source="alchemy"):
    w = call(net, to, data, blk, source=source)
    return int(w, 16) if w and w != "0x" else None


def arbitrum(ts: int) -> dict:
    blk = block_at("arb", ts)
    tok = addr_of(call("arb", ARB_TB, "0x1ff1e286" + f"{2:064x}" + pad(WGNK), "latest"))
    dec = uint("arb", tok, sel("decimals()"), "latest")
    out = {"wrapped_token": tok, "decimals": dec, "snapshot_time": ts, "block_at_snapshot_time": blk,
           "total_supply_at_snapshot": {"alchemy": str(uint("arb", tok, sel("totalSupply()"), blk)), "second_source": str(uint("arb", tok, sel("totalSupply()"), blk, source="public"))}}
    logs, page = [], 1
    while True:
        r = etherscan(42161, module="logs", action="getLogs", address=tok, fromBlock=0, toBlock=blk, topic0=TRANSFER, page=page, offset=1000)
        res = r.get("result") if isinstance(r.get("result"), list) else []
        logs += res
        if len(res) < 1000:
            break
        page += 1
    bal = {}
    for lg in logs:
        f, t, v = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:], int(lg["data"], 16)
        bal[f] = bal.get(f, 0) - v
        bal[t] = bal.get(t, 0) + v
    hold = {k: v for k, v in bal.items() if v > 0 and int(k, 16)}
    out["transfer_events_to_snapshot"] = len(logs)
    out["holders_at_snapshot"] = []
    for k, v in sorted(hold.items(), key=lambda x: -x[1]):
        code = rpc("arb", "eth_getCode", [k, hex(blk)])
        chk = uint("arb", tok, sel("balanceOf(address)") + pad(k), blk)
        rec = {"address": k, "units": str(v), "balance_of_at_block": str(chk), "code_bytes": (len(code) - 2) // 2}
        if rec["code_bytes"]:                                                    # контракт-держатель: что это (пул?)
            for name in ("token0()", "token1()", "fee()", "factory()", "owner()", "name()"):
                w = call("arb", k, sel(name), blk)
                if w and w != "0x":
                    rec[name] = addr_of(w) or (str(int(w, 16)) if len(w) == 66 else w[:140])
            ec = call("eth", k, "0x", "latest")
            rec["code_bytes_on_ethereum_same_address"] = (len(rpc("eth", "eth_getCode", [k, "latest"])) - 2) // 2
        out["holders_at_snapshot"].append(rec)
    out["sum_of_holders"] = str(sum(hold.values()))
    out["named_by_reviewer"] = {a: {"balance_at_snapshot": str(uint("arb", tok, sel("balanceOf(address)") + pad(a), blk)), "balance_now": str(uint("arb", tok, sel("balanceOf(address)") + pad(a), "latest")),
                                    "code_bytes_arbitrum": (len(rpc("arb", "eth_getCode", [a, "latest"])) - 2) // 2,
                                    "code_bytes_ethereum": (len(rpc("eth", "eth_getCode", [a, "latest"])) - 2) // 2,
                                    "nonce_ethereum": int(rpc("eth", "eth_getTransactionCount", [a, "latest"]), 16)} for a in SQ_ARB}
    return out


def solana(ts: int) -> dict:
    out = {"owner_named_by_reviewer": SOL_OWNER}
    acc = rpc("sol", "getAccountInfo", [SOL_OWNER, {"encoding": "jsonParsed"}])
    out["owner_account"] = {"program_owner": (acc.get("value") or {}).get("owner"), "executable": (acc.get("value") or {}).get("executable")}
    toks = []
    for prog in ("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"):
        r = rpc("sol", "getTokenAccountsByOwner", [SOL_OWNER, {"programId": prog}, {"encoding": "jsonParsed"}])
        for x in r.get("value", []):
            i = x["account"]["data"]["parsed"]["info"]
            toks.append({"token_account": x["pubkey"], "mint": i["mint"], "amount": i["tokenAmount"]["amount"], "decimals": i["tokenAmount"]["decimals"], "ui": i["tokenAmount"]["uiAmountString"]})
    out["token_accounts"] = toks
    out["wormhole_candidates"] = []
    for t in toks:
        m = rpc("sol", "getAccountInfo", [t["mint"], {"encoding": "jsonParsed"}])
        info = ((m.get("value") or {}).get("data") or {}).get("parsed", {}).get("info", {})
        if info.get("mintAuthority") == SOL_WORMHOLE_MINT_AUTH:
            sigs = rpc("sol", "getSignaturesForAddress", [t["token_account"], {"limit": 200}])
            out["wormhole_candidates"].append({**t, "mint_supply": info.get("supply"), "mint_decimals": info.get("decimals"), "mint_authority": info.get("mintAuthority"),
                                               "signatures_total_read": len(sigs), "signatures_after_snapshot": sum(1 for s in sigs if (s.get("blockTime") or 0) > ts),
                                               "first_signature_time": min((s.get("blockTime") or 0) for s in sigs) if sigs else None,
                                               "last_signature_time": max((s.get("blockTime") or 0) for s in sigs) if sigs else None})
        time.sleep(0.15)
    return out


def hyperevm(ts: int) -> dict:
    out = {}
    blk = block_at("hyper", ts)
    out["block_at_snapshot_time"] = blk
    did = call("hyper", DEB_GATE, sel("getDebridgeId(uint256,address)") + f"{1:064x}" + pad(WGNK), "latest")
    out["debridge_id"] = did
    info = call("hyper", DEB_GATE, sel("getDebridge(bytes32)") + did[2:], "latest") if did else None
    out["getDebridge_raw"] = info
    tok = addr_of("0x" + info[2:66]) if info and len(info) >= 66 else None
    out["wrapped_token"] = tok
    if tok:
        out["decimals"] = uint("hyper", tok, sel("decimals()"), "latest")
        out["total_supply"] = {"at_snapshot": str(uint("hyper", tok, sel("totalSupply()"), blk)), "now": str(uint("hyper", tok, sel("totalSupply()"), "latest")),
                               "at_snapshot_second_source": str(uint("hyper", tok, sel("totalSupply()"), blk, source="public"))}
        out["named_by_reviewer"] = {a: {"balance_at_snapshot": str(uint("hyper", tok, sel("balanceOf(address)") + pad(a), blk)), "code_bytes_hyperevm": (len(rpc("hyper", "eth_getCode", [a, "latest"])) - 2) // 2,
                                        "code_bytes_ethereum": (len(rpc("eth", "eth_getCode", [a, "latest"])) - 2) // 2} for a in SQ_DEB}
    return out


def main() -> int:
    ts = int(rpc("eth", "eth_getBlockByNumber", [hex(SNAP), False])["timestamp"], 16)
    eth = {"snapshot_block": SNAP, "snapshot_time": ts,
           "wormhole_bridge_wgnk_at_snapshot": str(uint("eth", WGNK, sel("balanceOf(address)") + pad(ETH_TB), SNAP)),
           "wormhole_outstanding_bridged_at_snapshot": str(uint("eth", ETH_TB, sel("outstandingBridged(address)") + pad(WGNK), SNAP)),
           "debridge_gate_wgnk_at_snapshot": str(uint("eth", WGNK, sel("balanceOf(address)") + pad(DEB_GATE), SNAP))}
    save("bridges/ethereum_side.json", eth)
    print("eth", eth, flush=True)
    for name, fn in (("arbitrum", arbitrum), ("solana", solana), ("hyperevm", hyperevm)):
        if name in sys.argv[1:] or len(sys.argv) == 1:
            try:
                r = fn(ts)
                save(f"bridges/{name}.json", r)
                print(name, "ok:", {k: v for k, v in r.items() if k not in ("holders_at_snapshot", "token_accounts", "getDebridge_raw")}, flush=True)
            except Exception as e:                                               # noqa: BLE001
                print(name, "FAILED:", str(e)[:300], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
