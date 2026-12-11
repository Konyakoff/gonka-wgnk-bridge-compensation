#!/usr/bin/env python3
"""Скачивает из сети Ethereum транзакции, названные в замечаниях, и раскладывает их на переводы.

Сеть: открытые узлы (без ключей). Запуск:  python3 fetch_txs.py
Пишет ../ext_txs_raw.json.gz (транзакция, квитанция, время блока) и ../ext_txs_transfers.csv (каждый перевод денег, WGNK, NFT
позиции и каждый обмен Uniswap v4 в этих транзакциях).
"""
from __future__ import annotations

import csv
import datetime
import gzip
import json
import time
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
RPCS = ["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://rpc.mevblocker.io"]
TOK = {"0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6), "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6),
       "0x972a7a92d92796a98801a8818bcf91f1648f2f68": ("WGNK", 9), "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": ("WETH", 18),
       "0x6b175474e89094c44da98b954eedeac495271d0f": ("DAI", 18)}
NFT = {"0xc36442b4a4522e871399cd717abdd847ab11fe88": "Uniswap v3 position", "0xbd216513d74c8cf14cf4747e6aaa6420ff64ee9e": "Uniswap v4 position"}
T_TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
T_V4_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
T_V4_MODIFY = "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec"
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
TXS = [
    ("2.1", "покупка: А платит 1 USDC", "0x7bbe773af19db7cbd28aff95ca8fc70f1c4816f46f818b96989ac635a4e5fb95"),
    ("2.1", "А → Б: 0,001 ETH (за блок до перевода WGNK)", "0xceea7cb7b2"),
    ("2.1", "А → Б: перевод WGNK", "0x6fd976de81572d06f1f72f162c79bc3f473f4b5b03024fe01ce984df5ff5f7b8"),
    ("2.1", "Б: 10 WGNK в мост (сжигание)", "0x6058c002ec6e06bfacfedbfb7f25a79ab6844c1734943c5b2e72c31237eb78a4"),
    ("2.1", "Б: продажа", "0x1e987acbbe605044a2d0b96303d17ed1bf6b2162969d437fa8c8f87fa78e3ac2"),
    ("2.1", "Б → А: возврат USDC", "0xfa1babbd8ec7d8360dcdd1a74627014c9f64c384f2ce89567c51ec20629bb929"),
    ("2.1", "Б → А: 0,00081 ETH", "0x412be864e6"),
    ("2.2", "обмен v4, 22.11", "0xbc4ac79f5078977119bf260e03abaabcd04fad2b7007c19534ce51841a001b1d"),
    ("2.2", "обмен v4, 18.11 (первая)", "0xabfee62711e1529dc37a53b2125d1070f686715b48153c3bc6631ff511cbd997"),
    ("2.2", "обмен v4, 18.11 (вторая)", "0x3f28c4a799e8d6ff86b0821f83d587250e6af3b90252e81b36d7d0fabfa1f868"),
    ("2.3", "расход 5 USDT", "0x06df1c7442e74ee1704fe5534bc6aed8ef3e3570c94d0df5cb6e0bf63bdfd82b"),
    ("2.3", "расход 10 USDT", "0x017bc86e54c92f20216bcc3a6235c76abdf3b25c7f57631527d55f5bf3f2fd89"),
    ("2.3", "расход 1,473511 USDT", "0xdfc8519c8c71f3a06f04a21b86ecfb6bd6a93b619d18c5f59d89f5d9e0c3e897"),
]


def rpc(method: str, params: list):
    last = None
    for _ in range(4):
        for u in RPCS:
            try:
                req = urllib.request.Request(u, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                             headers={"Content-Type": "application/json", "User-Agent": "curl/8"})
                r = json.load(urllib.request.urlopen(req, timeout=40))
                if r.get("result") is not None:
                    return r["result"]
                last = r.get("error")
            except Exception as e:  # noqa: BLE001
                last = repr(e)[:100]
        time.sleep(2)
    raise RuntimeError(f"{method} {params}: {last}")


def s256(x: str) -> int:
    v = int(x, 16)
    return v - (1 << 256) if v >> 255 else v


def full_hash(short: str) -> str:
    """Короткие хэши двух переводов ETH — из таблицы самопроверки v0.2 (plain_transfer_pairs.csv)."""
    if len(short) == 66:
        return short
    import csv as _c
    base = Path(__file__).resolve().parents[3] / "00_baseline_v0.2/model/critique/plain_transfer_pairs.csv"
    for r in _c.DictReader(open(base)):
        for p in json.loads(r["payments"] or "[]"):
            if isinstance(p, dict) and p["tx"].startswith(short):
                return p["tx"]
    raise KeyError(short)


raw, rows = {}, []
for thesis, what, h in TXS:
    h = full_hash(h)
    tx, rc = rpc("eth_getTransactionByHash", [h]), rpc("eth_getTransactionReceipt", [h])
    blk = rpc("eth_getBlockByNumber", [rc["blockNumber"], False])
    ts = int(blk["timestamp"], 16)
    raw[h] = {"thesis": thesis, "what": what, "tx": tx, "receipt": rc, "block_timestamp": ts}
    base = {"thesis": thesis, "what": what, "tx_hash": h, "block": int(rc["blockNumber"], 16),
            "time_utc": datetime.datetime.fromtimestamp(ts, datetime.UTC).strftime("%Y-%m-%d %H:%M:%S"), "status": rc["status"], "tx_from": rc["from"], "tx_to": rc["to"]}
    val = int(tx["value"], 16)
    if val:
        rows.append({**base, "log_index": "", "kind": "ETH (сумма транзакции)", "from": rc["from"], "to": rc["to"], "amount": val / 1e18, "detail": ""})
    for lg in rc["logs"]:
        a, tp = lg["address"].lower(), lg["topics"]
        li = int(lg["logIndex"], 16)
        if tp and tp[0] == T_TRANSFER and a in TOK and len(tp) == 3:
            sym, dec = TOK[a]
            rows.append({**base, "log_index": li, "kind": sym, "from": "0x" + tp[1][-40:], "to": "0x" + tp[2][-40:], "amount": int(lg["data"], 16) / 10 ** dec, "detail": ""})
        elif tp and tp[0] == T_TRANSFER and a in NFT and len(tp) == 4:
            rows.append({**base, "log_index": li, "kind": "NFT " + NFT[a], "from": "0x" + tp[1][-40:], "to": "0x" + tp[2][-40:], "amount": "", "detail": f"token id {int(tp[3], 16)}"})
        elif tp and a == PM and tp[0] == T_V4_SWAP:
            d = lg["data"][2:]
            rows.append({**base, "log_index": li, "kind": "Uniswap v4 Swap", "from": "0x" + tp[2][-40:], "to": "", "amount": "",
                         "detail": f"pool {tp[1]} amount0 {s256(d[0:64])} amount1 {s256(d[64:128])}"})
        elif tp and a == PM and tp[0] == T_V4_MODIFY:
            d = lg["data"][2:]
            rows.append({**base, "log_index": li, "kind": "Uniswap v4 ModifyLiquidity", "from": "0x" + tp[2][-40:], "to": "", "amount": "",
                         "detail": f"pool {tp[1]} liquidityDelta {s256(d[128:192])}"})
with gzip.open(OUT / "ext_txs_raw.json.gz", "wt") as fh:
    json.dump(raw, fh)
with open(OUT / "ext_txs_transfers.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("txs", len(raw), "rows", len(rows))
for h, v in raw.items():
    print(v["thesis"], v["what"], h[:12], "block", int(v["receipt"]["blockNumber"], 16), "status", v["receipt"]["status"])
