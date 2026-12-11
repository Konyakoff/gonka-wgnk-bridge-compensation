#!/usr/bin/env python3
"""Тезис 2.3: деньги транзакции, которые расчёт не отнёс ни на один адрес.

Для каждой транзакции набора данных заново считаются изменения денег и WGNK по адресам (те же правила чтения событий,
что в `exploit_model.tx_deltas`) и сравниваются со строками журнала модели. В отчёт идёт адрес, у которого в транзакции
изменились деньги (≥ 0,01 USD), WGNK не менялся, строки журнала нет и правило «платит третье лицо» его не использовало.

Без сети. Запуск в образе с pandas:
    python t3_unattributed_money.py <checkout v0.2> <work — папка пересчёта tools/run_model.py> <out dir>
Пишет: t3_unattributed_money.csv (все случаи), t3_unattributed_senders.csv (отправитель транзакции или получатель NFT позиции).
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

REPO, WORK, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(REPO / "code"))
from gonka_research import exploit_model as em  # noqa: E402
from gonka_research.exploit_const import (KEY_BLOCK, MONEY, NPM_V3, POOL_MANAGER, POSM_V4, TOPIC_TRANSFER,  # noqa: E402
                                          TOPIC_WETH_DEPOSIT, TOPIC_WETH_WITHDRAWAL, WETH, WGNK, ZERO, ex_paths, _hex)
from gonka_research.lite import Paths  # noqa: E402

ex = ex_paths(Paths(WORK))
d = em._load(ex)
t1_block = int(d["meta"]["t1_block"])
pools = d["pools"]
pool_addrs = {p.lower() for p in pools.loc[pools["version"] == "v3", "pool_id"]} | {POOL_MANAGER}
lp_tx = set(d["lp"].loc[(d["lp"]["block_number"] >= KEY_BLOCK) & (d["lp"]["pool_version"] == "v3"), "tx_hash"].str.lower())
if len(d["v4mods"]):
    lp_tx |= set(d["v4mods"].loc[d["v4mods"]["block_number"] >= KEY_BLOCK, "tx_hash"])
deltas = pd.read_parquet(WORK / "model" / "parquet" / "tx_deltas.parquet")
rows_of, used_of = defaultdict(set), defaultdict(set)
for r in deltas.itertuples(index=False):
    rows_of[r.tx_hash].add(r.address)
    if getattr(r, "via_third_party", None):
        used_of[r.tx_hash].update(str(r.via_third_party).split(";"))
    if getattr(r, "via_detail", None):
        vd = json.loads(r.via_detail)
        for key in ("used", "opposite", "excluded"):
            used_of[r.tx_hash].update(x[0] for x in vd.get(key) or [])
fee_rcpts = set((d.get("block_miner") or {}).values())
skip = set(em.INFRA) | pool_addrs | set(em.BUILDERS) | set(em.ROUTE_HOPS) | set(em.ENTRY_POINTS) | fee_rcpts | {WETH, ZERO, WGNK}
NFT = {NPM_V3: "v3", POSM_V4: "v4"}

out = []
for h, rc in d["rcs"].items():
    if rc.get("status") != "0x1":
        continue
    tx = d["txs"].get(h) or {}
    block = _hex(tx.get("blockNumber"))
    if block < KEY_BLOCK:
        continue
    px = em._eth_price(d, block)
    dw, dm = defaultdict(float), defaultdict(float)
    tok = defaultdict(lambda: defaultdict(float))
    other_tok, nft_to = set(), {}
    for lg in rc["logs"]:
        a, tp = lg["address"], lg["topics"]
        t0 = tp[0] if tp else None
        if t0 == TOPIC_TRANSFER and len(tp) == 4 and a in NFT:
            nft_to[f"{NFT[a]}:{int(tp[3], 16)}"] = "0x" + tp[2][-40:]          # последний получатель NFT позиции в транзакции
        if t0 == TOPIC_TRANSFER and len(tp) == 3 and a != WGNK and a not in MONEY:
            other_tok.update(("0x" + tp[1][-40:], "0x" + tp[2][-40:]))
        if t0 == TOPIC_TRANSFER and len(tp) == 3 and (a == WGNK or a in MONEY):
            f, to = "0x" + tp[1][-40:], "0x" + tp[2][-40:]
            v = _hex(lg["data"]) if lg["data"] not in ("0x", "") else 0
            if a == WGNK:
                dw[f] -= v / 1e9
                dw[to] += v / 1e9
            else:
                sym, dec = MONEY[a]
                usd = v / 10 ** dec * (px if a == WETH else 1.0)
                dm[f] -= usd
                dm[to] += usd
                tok[f][sym] -= v / 10 ** dec
                tok[to][sym] += v / 10 ** dec
        elif a == WETH and t0 in (TOPIC_WETH_DEPOSIT, TOPIC_WETH_WITHDRAWAL) and len(tp) == 2:
            who = "0x" + tp[1][-40:]
            v = _hex(lg["data"]) / 1e18
            sgn = 1 if t0 == TOPIC_WETH_DEPOSIT else -1
            dm[who] += sgn * v * px
            tok[who]["WETH"] += sgn * v
    val = _hex(tx.get("value")) / 1e18
    f0, t0_ = (tx.get("from") or "").lower(), (tx.get("to") or "").lower()
    if val:
        dm[f0] -= val * px
        dm[t0_] += val * px
        tok[f0]["ETH"] -= val
        tok[t0_]["ETH"] += val
    for it in d["ints"].get(h) or []:
        if it.get("isError") not in (None, "0"):
            continue
        v = int(it["value"]) / 1e18
        if v:
            dm[it["from"]] -= v * px
            dm[it["to"]] += v * px
            tok[it["from"]]["ETH"] -= v
            tok[it["to"]]["ETH"] += v
    nft_rcpt = set(nft_to.values())
    for b, v in dm.items():
        if abs(v) < 0.01 or abs(dw.get(b, 0.0)) >= em.DUST_WGNK or b in skip or b in rows_of[h] or b in used_of[h]:
            continue
        vals = [x for x in tok[b].values() if abs(x) > 1e-9]
        role = "tx_sender" if b == f0 else ("nft_recipient" if b in nft_rcpt else "other")
        out.append({"tx_hash": h, "block": block, "win": "A" if block <= t1_block else "B", "is_lp_tx": h in lp_tx, "address": b, "role": role,
                    "d_usd": round(v, 6), "tokens": json.dumps({k: round(x, 9) for k, x in tok[b].items() if abs(x) > 1e-12}),
                    "one_sided": bool(vals) and (all(x > 0 for x in vals) or all(x < 0 for x in vals)), "moved_other_tokens": b in other_tok,
                    "nft_received": ";".join(k for k, to in nft_to.items() if to == b), "tx_from": f0, "tx_to": t0_,
                    "journal_addresses": ";".join(sorted(rows_of[h])), "nft_final_owners": json.dumps(nft_to)})

df = pd.DataFrame(out).sort_values(["block", "tx_hash", "address"])
df.to_csv(OUT / "t3_unattributed_money.csv", index=False)
s = df[(df["role"] != "other") & df["one_sided"] & ~df["moved_other_tokens"]]
s.to_csv(OUT / "t3_unattributed_senders.csv", index=False)
print("all cases:", len(df), "| txs:", df["tx_hash"].nunique())
print(df.groupby(["is_lp_tx", "role", "one_sided", "moved_other_tokens"]).agg(n=("tx_hash", "count"), txs=("tx_hash", "nunique"), usd=("d_usd", lambda x: round(x.abs().sum(), 2))).to_string())
print("\nsender / NFT recipient, one-sided, no other tokens:", len(s), "| addresses:", s["address"].nunique())
g = s.groupby(["address", "is_lp_tx"]).agg(n=("tx_hash", "count"), usd_out=("d_usd", lambda x: round(-x[x < 0].sum(), 6)), usd_in=("d_usd", lambda x: round(x[x > 0].sum(), 6)),
                                           tx_to=("tx_to", lambda x: ";".join(sorted(set(x)))[:90])).reset_index().sort_values("usd_out", ascending=False)
print(g.to_string(index=False))
