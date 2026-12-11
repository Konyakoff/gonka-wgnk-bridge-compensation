#!/usr/bin/env python3
"""Тезис 2.1: все пары адресов, связанных простым переводом WGNK, и деньги между ними.

Источник — файлы самой версии 0.2 (самопроверка): model/critique/plain_transfer_pairs.csv (пары и платежи между адресами),
model/tx_deltas_windows.csv (сделки), registers/register_detailed.csv (выплаты). Без сети, стандартная библиотека.

Класс платежа между адресами пары (деньги идут от P к Q в блоке b):
  proceeds_returned  — P до этого получил WGNK от Q, продал WGNK на бирже и отдал Q не больше вырученного в той же валюте;
  funding_before_buy — Q после этого купил WGNK на бирже и позже передал WGNK адресу P (P дал деньги на покупку);
  round_trip         — есть встречный платёж той же валютой на ≥ 90 % суммы;
  small_eth          — ETH меньше 20 USD (обычно на комиссию сети);
  other              — остальное.
Класс пары — самый «сильный» класс её платежей в этом порядке; пара без платежей — no_money.

Запуск:  python3 t1_pairs.py /путь/к/00_baseline_v0.2
Пишет ../t1_pairs_classified.csv, ../t1_payments_classified.csv, ../t1_pairs_summary.json.
"""
from __future__ import annotations

import bisect
import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(sys.argv[1])
OUT = Path(__file__).resolve().parents[1]
ORDER = ["proceeds_returned", "funding_before_buy", "round_trip", "small_eth", "other"]
f = lambda x: float(x or 0)

pairs = list(csv.DictReader(open(BASE / "model/critique/plain_transfer_pairs.csv")))
reg = {r["payee_eth_address"]: r for r in csv.DictReader(open(BASE / "registers/register_detailed.csv"))}
ev = defaultdict(list)                       # адрес → [(block, tx, d_wgnk, d_usd, tokens)]
bytx = defaultdict(dict)
for r in csv.DictReader(open(BASE / "model/tx_deltas_windows.csv")):
    e = (int(r["block"]), r["tx_hash"], f(r["d_wgnk"]), f(r["d_usd"]), json.loads(r["tokens"] or "{}"))
    ev[r["address"]].append(e)
    bytx[r["tx_hash"]][r["address"]] = e
px_pts = sorted((int(k), v) for k, v in json.load(gzip.open(BASE / "data/raw/eth/eth_usd.json.gz")).items())
px_keys = [k for k, _ in px_pts]


def eth_usd(block: int) -> float:
    i = max(0, bisect.bisect_right(px_keys, block) - 1)
    return float(px_pts[i][1])


def usd(p: dict) -> float:
    return p["amount"] * (eth_usd(p["block"]) if p["token"] in ("ETH", "WETH") else 1.0)


def plain(a: str, b: str) -> list:
    """Простые переводы WGNK от a к b: [(block, wgnk)]."""
    out = []
    for blk, tx, dw, du, _ in ev[a]:
        o = bytx[tx].get(b)
        if dw < 0 and abs(du) < 0.01 and o and o[2] > 0 and abs(o[3]) < 0.01:
            out.append((blk, min(-dw, o[2])))
    return out


def classify(p: dict, all_p: list) -> tuple[str, str]:
    P, Q, b, tok, amt = p["from"], p["to"], p["block"], p["token"], p["amount"]
    got = [x for x in plain(Q, P) if x[0] <= b]                       # P получил WGNK от Q до платежа
    if got:
        first = min(x[0] for x in got)
        sales = [(blk, t.get(tok, 0.0)) for blk, tx, dw, du, t in ev[P] if first <= blk <= b and dw < 0 and du > 0.005 and t.get(tok, 0.0) > 0]
        proceeds = sum(v for _, v in sales)
        if sales and amt <= proceeds + 1e-9:
            exact = any(abs(v - amt) < 1e-9 for _, v in sales) or abs(proceeds - amt) < 1e-9
            return "proceeds_returned", f"продано на {proceeds:.6f} {tok} до платежа; сумма платежа {'совпадает с выручкой до единицы' if exact else 'не больше выручки'}"
    buys = [(blk, -du) for blk, tx, dw, du, t in ev[Q] if blk >= b and dw > 0 and du < -0.005]
    sent_back = [x for x in plain(Q, P) if x[0] >= b]
    if buys and sent_back and min(x[0] for x in buys) <= max(x[0] for x in sent_back):
        return "funding_before_buy", f"после платежа {Q[:10]}… купил WGNK на {sum(v for _, v in buys if _ <= max(x[0] for x in sent_back)):.2f} USD и передал {sum(x[1] for x in sent_back):.3f} WGNK плательщику"
    rev = sum(q["amount"] for q in all_p if q["from"] == Q and q["to"] == P and q["token"] == tok)
    if rev >= 0.9 * amt:
        return "round_trip", f"встречный платёж {rev:.6f} {tok}"
    if tok in ("ETH", "WETH") and usd(p) < 20:
        return "small_eth", f"{usd(p):.2f} USD"
    return "other", ""


def pay_usd(a: str) -> str:
    r = reg.get(a)
    return "/".join(f"{f(r[f'v{i}_value_usd']):.2f}" for i in (1, 2, 3)) if r else ""


rows_p, rows_pair = [], []
for r in pairs:
    a1, a2 = r["addr_1"], r["addr_2"]
    ps = [p for p in json.loads(r["payments"] or "[]") if isinstance(p, dict)]
    classes = []
    for p in ps:
        c, why = classify(p, ps)
        classes.append(c)
        rows_p.append({"addr_1": a1, "addr_2": a2, "tx": p["tx"], "block": p["block"], "from": p["from"], "to": p["to"], "token": p["token"],
                       "amount": p["amount"], "usd": round(usd(p), 6), "class": c, "why": why,
                       "receiver_payout_usd_v1_v2_v3": pay_usd(p["to"]), "payer_payout_usd_v1_v2_v3": pay_usd(p["from"])})
    cls = next((c for c in ORDER if c in classes), "no_money")
    rows_pair.append({"addr_1": a1, "addr_2": a2, "class": cls, "payments": len(ps), "payment_classes": ";".join(f"{k}:{v}" for k, v in Counter(classes).items()),
                      "wgnk_1_to_2": r["wgnk_1_to_2"], "wgnk_2_to_1": r["wgnk_2_to_1"], "first_block": r["first_block"],
                      "counter_payment_usd": r["counter_payment_usd"], "money_between_usd_48h": r["money_between_usd_48h"],
                      "would_merge_under_v01_rule": r["would_merge_under_v01_rule"], "via_hub": r["via_hub"], "merged_in_v02": r["merged"],
                      "category_1": (reg.get(a1) or {}).get("category", ""), "category_2": (reg.get(a2) or {}).get("category", ""),
                      "payout_usd_1_v1_v2_v3": pay_usd(a1), "payout_usd_2_v1_v2_v3": pay_usd(a2)})
for name, rows in (("t1_payments_classified.csv", rows_p), ("t1_pairs_classified.csv", rows_pair)):
    with open(OUT / name, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
cj = json.load(open(BASE / "model/critique.json"))
otc = cj["checks"]["address_groups"].get("otc_pairs") or []
summary = {"pairs": len(pairs), "by_class": dict(Counter(r["class"] for r in rows_pair)),
           "pairs_with_any_payment": sum(1 for r in rows_pair if r["payments"]),
           "pairs_with_counter_payment_over_0.005": sum(1 for r in pairs if f(r["counter_payment_usd"]) > 0.005),
           "pairs_with_counter_payment_over_5": sum(1 for r in pairs if f(r["counter_payment_usd"]) > 5),
           "counter_payment_total_usd": round(sum(f(r["counter_payment_usd"]) for r in pairs), 2),
           "critique_json_otc_pairs": len(otc), "critique_json_address_groups_keys": {k: v for k, v in cj["checks"]["address_groups"].items() if not isinstance(v, (list, dict))}}
(OUT / "t1_pairs_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
print(json.dumps(summary, indent=1, ensure_ascii=False))
for c in ORDER[:2]:
    print(f"\n== {c}")
    for r in rows_p:
        if r["class"] == c:
            print(f"  {r['from'][:10]}→{r['to'][:10]} {r['amount']} {r['token']} (${r['usd']:.2f}) блок {r['block']} | выплата получателя денег: {r['receiver_payout_usd_v1_v2_v3']} | плательщика: {r['payer_payout_usd_v1_v2_v3']} | {r['why']}")
