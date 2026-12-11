#!/usr/bin/env python3
"""Д-17: цена WGNK до взлома по всем пулам — сделки Uniswap v4 за 24 часа до начала атаки и курс ETH в их блоках.

Сеть: открытые узлы Ethereum (без ключей). Запуск:  python3 p0_recalc.py <00_baseline_v0.2>
Нужен ../p0_db_swaps_24h.csv (его пишет p0_db_export.py).
Пишет ../p0_v4_swaps_24h_before_attack.csv (каждая сделка v4 с курсом ETH и суммой в USD) и ../p0_recalc.json.

Курс ETH — Chainlink ETH/USD (0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419), ответ latestAnswer() на блок сделки.
"""
from __future__ import annotations

import csv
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
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
FEED = "0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419"
T_V4_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
T_V3_SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
KEY_BLOCK, T0_TS = 26_443_607, 1795024859
V3_POOLS = ["0x203ee836d417cf944133bbdd2c62b4bc7388c55d", "0xdbc0edbced03c87a7f287f9949e01c012511f117"]


def rpc(method: str, params: list, urls=RPC_ANY):
    last = None
    for _ in range(8):
        for u in urls:
            try:
                req = urllib.request.Request(u, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                             headers={"Content-Type": "application/json", "User-Agent": "curl/8"})
                r = json.load(urllib.request.urlopen(req, timeout=60))
                if r.get("result") not in (None, "0x"):
                    return r["result"]
                last = r.get("error") or r.get("result")
            except Exception as e:  # noqa: BLE001
                last = repr(e)[:100]
        time.sleep(4)
    raise RuntimeError(f"{method}: {last}")


def s256(x: str) -> int:
    v = int(x, 16)
    return v - (1 << 256) if v >> 255 else v


v4x = json.load(gzip.open(BASE / "data/raw/eth/v4_extra.json.gz"))
pools = {p["pool_id"]: p for p in v4x["pools"]}
lo, hi = KEY_BLOCK - 7400, KEY_BLOCK - 1
ts: dict[int, int] = {}


def block_ts(b: int) -> int:
    if b not in ts:
        ts[b] = int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
    return ts[b]


logs = rpc("eth_getLogs", [{"address": PM, "fromBlock": hex(lo), "toBlock": hex(hi), "topics": [T_V4_SWAP, list(pools)]}], urls=[RPC_LOGS])
rows, per_pool = [], {}
for l in logs:
    b = int(l["blockNumber"], 16)
    if not (T0_TS - 86400 <= block_ts(b) < T0_TS):
        continue
    p = pools[l["topics"][1]]
    d = l["data"][2:]
    a0, a1 = s256(d[:64]), s256(d[64:128])
    wg, ot, other = (a0, a1, p["currency1"]) if p["currency0"] == WGNK else (a1, a0, p["currency0"])
    sym = (v4x["tokens"].get(other) or {}).get("symbol", other)
    if sym in ("ETH", "WETH"):
        px = int(rpc("eth_call", [{"to": FEED, "data": "0x50d25bcd"}, hex(b)]), 16) / 1e8
        usd = abs(ot) / 1e18 * px
    elif sym in ("USDT", "USDC"):
        px, usd = 1.0, abs(ot) / 1e6
    elif sym == "DAI":
        px, usd = 1.0, abs(ot) / 1e18
    else:
        px, usd = None, None                                            # токен без цены — в расчёт не идёт
    rows.append({"tx_hash": l["transactionHash"], "block": b, "ts": ts[b], "pool_id": l["topics"][1], "other_token": sym,
                 "swapper_wgnk": wg / 1e9, "swapper_other_raw": ot, "eth_usd_chainlink": px, "usd": usd})
    x = per_pool.setdefault(l["topics"][1], {"pair": f"WGNK/{sym}", "swaps": 0, "wgnk": 0.0, "usd": 0.0, "other_raw": 0})
    x["swaps"] += 1
    x["wgnk"] += abs(wg) / 1e9
    x["usd"] += usd or 0.0
    x["other_raw"] += abs(ot)
with open(OUT / "p0_v4_swaps_24h_before_attack.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

# сделки двух пулов v3 за те же сутки: сеть против таблицы базы, из которой v0.2 брала цену
db = list(csv.DictReader(open(OUT / "p0_db_swaps_24h.csv")))
db_tx = {r["tx_hash"].lower() for r in db}
v3_chain = []
for p in V3_POOLS:
    for l in rpc("eth_getLogs", [{"address": p, "fromBlock": hex(lo), "toBlock": hex(hi), "topics": [T_V3_SWAP]}], urls=[RPC_LOGS]):
        b = int(l["blockNumber"], 16)
        if T0_TS - 86400 <= block_ts(b) < T0_TS:
            v3_chain.append(l["transactionHash"])
usd_v3 = sum(float(r["usd_value"]) for r in db)
wg_v3 = sum(abs(float(r["amount_wgnk"])) for r in db)
priced = [r for r in rows if r["usd"] is not None]
usd_v4, wg_v4 = sum(r["usd"] for r in priced), sum(abs(r["swapper_wgnk"]) for r in priced)
res = {"window": {"from_ts": T0_TS - 86400, "to_ts_exclusive": T0_TS, "blocks_scanned": [lo, hi]},
       "v4_pools_queried": len(pools), "v4_pools_with_swaps": per_pool,
       "v3": {"db_swaps": len(db), "chain_swap_events": len(v3_chain), "chain_txs_not_in_db": sorted(set(v3_chain) - db_tx),
              "db_txs_not_on_chain": sorted(db_tx - set(v3_chain)), "usd": usd_v3, "wgnk": wg_v3, "vwap": usd_v3 / wg_v3},
       "v4_priced": {"swaps": len(priced), "usd": usd_v4, "wgnk": wg_v4, "vwap": usd_v4 / wg_v4 if wg_v4 else None,
                     "eth_usd_min": min(r["eth_usd_chainlink"] for r in priced), "eth_usd_max": max(r["eth_usd_chainlink"] for r in priced)},
       "p0_v02": usd_v3 / wg_v3, "p0_all_pools": (usd_v3 + usd_v4) / (wg_v3 + wg_v4),
       "share_of_v4_in_usd_volume": usd_v4 / (usd_v3 + usd_v4)}
(OUT / "p0_recalc.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in res.items() if k != "v4_pools_with_swaps"}, indent=1, ensure_ascii=False))
print(per_pool)
