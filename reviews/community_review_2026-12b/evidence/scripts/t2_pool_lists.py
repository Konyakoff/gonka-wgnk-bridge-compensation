#!/usr/bin/env python3
"""Тезис 2.2 / Д-16: полон ли список пулов с WGNK, который знает модель.

Сеть: открытые узлы Ethereum (без ключей). Запуск:  python3 t2_pool_lists.py <00_baseline_v0.2>
Пишет ../t2_pool_lists.json:
  v4_initialize   — все события Initialize контракта PoolManager с WGNK с блока SCAN_FROM (сотни запросов по 10 000 блоков);
  factories       — ответы фабрик getPool / getPair для WGNK в паре с основными токенами по всем стандартным ставкам;
  unknown_pools   — для пулов, которых нет в модели: остаток WGNK на блок заморозки и все события с блока
                    KEY_BLOCK − 200 000 до заморозки.
"""
from __future__ import annotations

import gzip
import json
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path(sys.argv[1])
OUT = Path(__file__).resolve().parents[1]
RPC_LOGS = "https://rpc.mevblocker.io"
RPC_ANY = ["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://rpc.mevblocker.io"]
W = "972a7a92d92796a98801a8818bcf91f1648f2f68"
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
T_INIT = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
KEY_BLOCK, T2_BLOCK, SCAN_FROM = 26_443_607, 26_475_449, 24_800_000
TOK = {"WETH": "c02aaa39b223fe8d0a0e5c4f27ead9083c756cc2", "USDT": "dac17f958d2ee523a2206206994597c13d831ec7", "USDC": "a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48",
       "DAI": "6b175474e89094c44da98b954eedeac495271d0f", "WBTC": "2260fac5e5542a773aa44fbcfedf7c193bc2c599",
       "AURS": "2ac36d4dbe02660aa65cdd8f983c0e0495d2b165", "UDS": "2162fdb116bc95d85b898bdae77e053ef0c36eaa"}
V3 = {"uniswap_v3": ("0x1f98431c8ad98523631ae4a59f267346ea31f984", [100, 500, 3000, 10000]),
      "sushi_v3": ("0xbaceb8ec6b9355dfc0269c18bac9d6e2bdc29c4f", [100, 500, 3000, 10000]),
      "pancake_v3": ("0x0bfbcf9fa4f9c56b0f40a671ad40e0805a091865", [100, 500, 2500, 10000])}
V2 = {"uniswap_v2": "0x5c69bee701ef814a2b6a3edd4b1652cb9cc5aa6f", "sushi_v2": "0xc0aee478e3658e2610c5f7a4a2e1777ce9e4f2ac",
      "pancake_v2": "0x1097053fd2ea711dad45caccc45eff7548fcb362"}
pad = lambda h: "0" * 24 + h


def call(url: str, method: str, params: list):
    req = urllib.request.Request(url, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "curl/8"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def rpc(method: str, params: list):
    last = None
    time.sleep(0.25)                                   # открытые узлы режут частые запросы
    for _ in range(12):
        for u in RPC_ANY:
            try:
                r = call(u, method, params)
                if "result" in r and r["result"] is not None:
                    return r["result"]
                last = r.get("error")
            except Exception as e:  # noqa: BLE001
                last = repr(e)[:100]
        time.sleep(8)
    raise RuntimeError(f"{method}: {last}")


def logs(flt: dict, lo: int, hi: int) -> list:
    out, b, fails = [], lo, 0
    while b <= hi:
        e = min(b + 9_999, hi)
        try:
            r = call(RPC_LOGS, "eth_getLogs", [{**flt, "fromBlock": hex(b), "toBlock": hex(e)}])
            if "result" not in r or r["result"] is None:
                raise RuntimeError(str(r.get("error")))
            out += r["result"]
            b, fails = e + 1, 0
        except Exception as ex:  # noqa: BLE001
            fails += 1
            if fails > 200:
                raise RuntimeError(f"eth_getLogs keeps failing at block {b}: {ex!r}")
            time.sleep(6)
    return out


v4x = json.load(gzip.open(BASE / "data/raw/eth/v4_extra.json.gz"))
lpx = json.load(gzip.open(BASE / "data/raw/eth/lp_extra.json.gz"))
known_v4 = {p["pool_id"] for p in v4x["pools"]}
known_v3 = {k for k in lpx["slot0"] if len(k) == 42}
res: dict = {"scan_from_block": SCAN_FROM, "freeze_block": T2_BLOCK}

# 1) фабрики
found, n = [], 0
for name, (fa, fees) in V3.items():
    for sym, t in TOK.items():
        for fee in fees:
            r = rpc("eth_call", [{"to": fa, "data": "0x1698ee82" + pad(W) + pad(t) + hex(fee)[2:].rjust(64, "0")}, "latest"])
            n += 1
            if int(r[-40:], 16):
                found.append({"dex": name, "pair": f"WGNK/{sym}", "fee": fee, "pool": "0x" + r[-40:]})
for name, fa in V2.items():
    for sym, t in TOK.items():
        r = rpc("eth_call", [{"to": fa, "data": "0xe6a43905" + pad(W) + pad(t)}, "latest"])
        n += 1
        if int(r[-40:], 16):
            found.append({"dex": name, "pair": f"WGNK/{sym}", "fee": None, "pool": "0x" + r[-40:]})
for f in found:
    f["in_model"] = f["pool"] in known_v3
res["factories"] = {"factories_v3": {k: v[0] for k, v in V3.items()}, "factories_v2": V2, "tokens_paired_with_wgnk": list(TOK), "calls": n, "pools_found": found}
print("factories: calls", n, "pools", len(found), flush=True)

# 2) пулы вне модели: остаток и события
unk = {}
for f in found:
    if f["in_model"]:
        continue
    bal = rpc("eth_call", [{"to": "0x" + W, "data": "0x70a08231" + pad(f["pool"][2:])}, hex(T2_BLOCK)])
    ev = logs({"address": f["pool"]}, KEY_BLOCK - 200_000, T2_BLOCK)
    unk[f["pool"]] = {"pair": f["pair"], "fee": f["fee"], "wgnk_at_freeze": int(bal, 16) / 1e9, "events_from_block": KEY_BLOCK - 200_000,
                      "events_to_block": T2_BLOCK, "events": len(ev), "events_in_windows": sum(1 for l in ev if int(l["blockNumber"], 16) >= KEY_BLOCK)}
    print("unknown pool", f["pool"], unk[f["pool"]], flush=True)
res["unknown_pools"] = unk
(OUT / "t2_pool_lists.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))

# 3) события Initialize PoolManager с WGNK (долго)
w32 = "0x" + pad(W)
init = logs({"address": PM, "topics": [T_INIT, None, w32]}, SCAN_FROM, T2_BLOCK) + logs({"address": PM, "topics": [T_INIT, None, None, w32]}, SCAN_FROM, T2_BLOCK)
ids = sorted({l["topics"][1] for l in init})
res["v4_initialize"] = {"events": len(init), "pools": len(ids), "in_model": len(known_v4), "on_chain_not_in_model": sorted(set(ids) - known_v4),
                        "in_model_not_found_on_chain": sorted(known_v4 - set(ids)),
                        "pools_list": [{"pool_id": l["topics"][1], "block": int(l["blockNumber"], 16), "currency0": "0x" + l["topics"][2][-40:], "currency1": "0x" + l["topics"][3][-40:]} for l in init]}
(OUT / "t2_pool_lists.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print("v4 Initialize:", {k: v for k, v in res["v4_initialize"].items() if k != "pools_list"}, flush=True)
