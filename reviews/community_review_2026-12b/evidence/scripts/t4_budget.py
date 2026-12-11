#!/usr/bin/env python3
"""Тезис 2.4: какие операции выплаты входят в формулу бюджета и что добавит недостающее.

Без сети, только стандартная библиотека. Запуск:  python3 t4_budget.py /путь/к/00_baseline_v0.2 [свод пробного пересчёта comp3.json] [метка]
Пишет ../t4_budget[_метка].json и ../t4_budget_operations[_метка].csv. Со вторым аргументом формула применяется к своду пробного
пересчёта (число получателей по формам выплаты берётся из опубликованной v0.2: в пробном пересчёте оно не меняется).
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from pathlib import Path

BASE = Path(sys.argv[1])
OUT = Path(__file__).resolve().parents[1]
GAS = {"eth": 21_000, "erc20": 60_000, "swap": 350_000}          # exploit_model.py:843
GONKA_FEE_GNK = 0.001                                           # return.json: fee_ngonka = 1 000 000 за транзакцию


def load(p: Path):
    return json.load(gzip.open(p) if p.suffix == ".gz" else open(p))


summ = load(Path(sys.argv[2]) if len(sys.argv) > 2 else BASE / "model/summary_three_options.json")
TAG = ("_" + sys.argv[3]) if len(sys.argv) > 3 else ""
ret_p = BASE / "data/raw/return.json"
ret = load(ret_p if ret_p.exists() else ret_p.with_suffix(".json.gz"))
gp, px = ret["gas_price_gwei"], ret["eth_usd_now"]
p0 = summ.get("p0") or load(BASE / "data/raw/meta.json")["p0_vwap24h"]
forms = list(csv.DictReader(open(BASE / "registers/payout_form_summary.csv")))
out, ops = {"gas_price_gwei": gp, "eth_usd": px, "p0": p0, "gas_units": GAS, "options": {}}, []
for i, v in enumerate(("v1", "v2", "v3"), 1):
    s = summ["variants"][v]
    f = {r["form"]: int(r["recipients"]) for r in forms if r["option"] == str(i)}
    n_wgnk = f["WGNK v2"]
    n_native = sum(n for k, n in f.items() if k.startswith("native GNK"))
    units_now = s["n_eth"] * GAS["eth"] + (s["n_token_transfers"] + 2) * GAS["erc20"] + 3 * GAS["swap"]
    gas_now = units_now * gp * 1e-9
    assert abs(gas_now - s["gas_eth"]) < 1e-15, (gas_now, s["gas_eth"])
    add_eth = n_wgnk * GAS["erc20"] * gp * 1e-9
    add_gnk = n_native * GONKA_FEE_GNK
    eth_gap_new = max(0.0, s["eth_need"] + add_eth - s["eth_returned"])
    gnk_gap_new = max(0.0, s["gnk_need"] + add_gnk - s["gnk_returned"] - s["gnk_in_escrow"])
    cost_new = gnk_gap_new * p0 + eth_gap_new * px
    out["options"][v] = {
        "n_eth": s["n_eth"], "n_token_transfers": s["n_token_transfers"], "n_wgnk_v2": n_wgnk, "n_native_gnk": n_native,
        "gas_units_now": units_now, "gas_eth_now": gas_now, "gas_usd_now": gas_now * px,
        "add_gas_eth_wgnk_v2": add_eth, "add_gas_usd_wgnk_v2": add_eth * px, "add_gonka_fee_gnk": add_gnk, "add_gonka_fee_usd": add_gnk * p0,
        "gas_eth_new": gas_now + add_eth, "gas_usd_new": (gas_now + add_eth) * px,
        "eth_gap_now": s["eth_gap"], "eth_gap_new": eth_gap_new, "gnk_gap_now": s["gnk_gap"], "gnk_gap_new": gnk_gap_new,
        "cost_usd_now": s["cost_usd"], "cost_usd_new": cost_new, "cost_usd_change": cost_new - s["cost_usd"]}
    # Д-15: обменов ETH на стейблкоины — по числу валют с ненулевой потребностью (USDT и USDC → 2), а не 3
    n_swaps = sum(1 for k in ("usdt", "usdc", "dai") if s["totals"][k] + s["reserve"].get(k, 0.0) > 0.005)
    less_eth = (3 - n_swaps) * GAS["swap"] * gp * 1e-9
    gap2 = max(0.0, s["eth_need"] + add_eth - less_eth - s["eth_returned"])
    out["options"][v].update({"n_swaps_needed": n_swaps, "gas_eth_less_d15": less_eth, "gas_usd_less_d15": less_eth * px,
                              "gas_usd_new_d15": (gas_now + add_eth - less_eth) * px, "cost_usd_new_d15": gnk_gap_new * p0 + gap2 * px})
    for name, n, unit, inc in (("ETH получателям", s["n_eth"], GAS["eth"], "да"), ("USDT и USDC получателям", s["n_token_transfers"], GAS["erc20"], "да"),
                               ("перевод резерва моста (USDT, USDC)", 2, GAS["erc20"], "да («+2»)"), ("обмен ETH → стейблкоины", 3, GAS["swap"], "да, только газ"),
                               ("WGNK v2 на адрес Ethereum", n_wgnk, GAS["erc20"], "НЕТ"), ("нативные GNK в сети Gonka", n_native, 0, "НЕТ (комиссия Gonka)")):
        ops.append({"option": i, "operation": name, "count": n, "gas_units_each": unit, "in_formula": inc,
                    "eth": n * unit * gp * 1e-9, "usd": n * unit * gp * 1e-9 * px})
(OUT / f"t4_budget{TAG}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
with open(OUT / f"t4_budget_operations{TAG}.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(ops[0]))
    w.writeheader()
    w.writerows(ops)
for v, o in out["options"].items():
    print(v, f"gas now {o['gas_eth_now']:.12f} ETH = ${o['gas_usd_now']:.4f}; + WGNK v2 {o['n_wgnk_v2']} × 60 000 = {o['add_gas_eth_wgnk_v2']:.13f} ETH = ${o['add_gas_usd_wgnk_v2']:.6f};"
             f" + Gonka {o['n_native_gnk']} × 0.001 GNK = ${o['add_gonka_fee_usd']:.6f}; gas new ${o['gas_usd_new']:.4f};"
             f" top-up {o['cost_usd_now']:.2f} → {o['cost_usd_new']:.2f} ({o['cost_usd_change']:+.4f}); eth_gap {o['eth_gap_now']:.6f}, gnk_gap {o['gnk_gap_now']:.3f};"
             f" Д-15: обменов {o['n_swaps_needed']}, газ −${o['gas_usd_less_d15']:.4f} → ${o['gas_usd_new_d15']:.4f}, top-up {o['cost_usd_new_d15']:.4f}")
