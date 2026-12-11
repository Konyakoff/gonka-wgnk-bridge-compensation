#!/usr/bin/env python3
"""k5: the protocol top-up after the rule. Delivery counts from the register, cost from the register totals and the
constants of the summary. Docker, no network."""
import json, sys
import pandas as pd
sys.dont_write_bytecode = True
PKG, OUT = "/v3/02_work_v0.3", "/out"
V = ("v1", "v2", "v3")
new = pd.read_csv(f"{PKG}/registers/register_detailed.csv")
old = pd.read_csv(f"{OUT}/before_register_detailed.csv")
s = json.load(open(f"{PKG}/model/summary_three_options.json"))
b = json.load(open(f"{OUT}/before_summary_three_options.json"))
p0, px = s["p0"], s["eth_usd_now"]
GAS = {"eth": 21_000, "erc20": 60_000, "swap": 350_000}
ko = []
for v in V:
    x, xb = s["variants"][v], b["variants"][v]
    res = {}
    for label, reg, sm in (("before", old, xb), ("now", new, x)):
        p = reg[reg[f"{v}_paid"]]
        n_eth = int((p[f"{v}_eth"] > 1e-9).sum())
        n_tok = int(sum((p[f"{v}_{k}"] > 0.005).sum() for k in ("usdt", "usdc", "dai")))
        n_w2 = int((p[f"{v}_wgnk_v2"] > 0).sum())
        n_nat = int((p[f"{v}_gnk_native"] > 0).sum()) + s["bridge_in_flight"]["recipients"]
        tot = {k: float(p[f"{v}_{k}"].sum()) for k in ("gnk", "usdt", "usdc", "dai", "eth")}
        n_swaps = sum(1 for k in ("usdt", "usdc", "dai") if tot[k] + sm["reserve"].get(k, 0.0) > 0.005)
        units = n_eth * GAS["eth"] + (n_tok + 2 + n_w2) * GAS["erc20"] + n_swaps * GAS["swap"]
        gwei = sm["gas_eth"] / (sm["n_eth"] * GAS["eth"] + (sm["n_token_transfers"] + 2 + sm["n_wgnk_v2_transfers"]) * GAS["erc20"] + sm["n_swaps"] * GAS["swap"]) / 1e-9
        gas_eth = units * gwei * 1e-9
        stables_all = tot["usdt"] + tot["usdc"] + tot["dai"] + sm["reserve"]["usdt"] + sm["reserve"]["usdc"]
        eth_need = tot["eth"] + stables_all / px + gas_eth
        eth_gap = max(0.0, eth_need - sm["eth_returned"])
        gnk_gap = max(0.0, tot["gnk"] + sm["gnk_in_flight"] + sm["gonka_fee_total_gnk"] - sm["gnk_returned"] - sm["gnk_in_escrow"])
        cost = gnk_gap * p0 + eth_gap * px
        res[label] = dict(n_eth=n_eth, n_tok=n_tok, n_w2=n_w2, n_nat=n_nat, n_swaps=n_swaps, gas_eth=gas_eth, gwei=gwei, cost=cost, tot=tot, gnk_gap=gnk_gap, eth_gap=eth_gap)
        ok = (n_eth, n_tok, n_w2, n_nat, n_swaps) == (sm["n_eth"], sm["n_token_transfers"], sm["n_wgnk_v2_transfers"], sm["n_native_gnk_transfers"], sm["n_swaps"]) \
            and abs(cost - sm["cost_usd"]) < 1e-6 and abs(gnk_gap - sm["gnk_gap"]) < 1e-6 and abs(eth_gap - sm["eth_gap"]) < 1e-9
        if not ok:
            ko.append((v, label))
        print(f"{'OK  ' if ok else 'FAIL'} {v} {label}: ETH transfers {n_eth} (summary {sm['n_eth']}), stablecoin transfers {n_tok} ({sm['n_token_transfers']}), WGNK v2 transfers {n_w2} ({sm['n_wgnk_v2_transfers']}), "
              f"native {n_nat} ({sm['n_native_gnk_transfers']}), swaps {n_swaps} ({sm['n_swaps']}), gas price {gwei:.6f} gwei, cost {cost:.6f} (summary {sm['cost_usd']:.6f}), gnk_gap {gnk_gap:.6f} ({sm['gnk_gap']:.6f}), eth_gap {eth_gap:.9f} ({sm['eth_gap']:.9f})")
    a, c = res["before"], res["now"]
    d = {k: c["tot"][k] - a["tot"][k] for k in a["tot"]}
    parts = {"gnk x p0": d["gnk"] * p0, "stablecoins": d["usdt"] + d["usdc"] + d["dai"], "eth x price": d["eth"] * px, "gas": (c["gas_eth"] - a["gas_eth"]) * px}
    print(f"     {v}: cost change {c['cost'] - a['cost']:+.6f} USD = " + " + ".join(f"{k} {x_:+.6f}" for k, x_ in parts.items()) + f" = {sum(parts.values()):+.6f}; "
          f"counts change: ETH {c['n_eth'] - a['n_eth']:+d}, stablecoin {c['n_tok'] - a['n_tok']:+d}, WGNK v2 {c['n_w2'] - a['n_w2']:+d}")
    print(f"     {v}: summary cost before {b['variants'][v]['cost_usd']:.6f} (before_contract_rule {s['before_contract_rule'][v]['cost_usd']:.6f}) -> now {x['cost_usd']:.6f}: {x['cost_usd'] - b['variants'][v]['cost_usd']:+.6f}")
    pt = pd.read_csv(f"{PKG}/registers/parameters_and_totals.csv").set_index("parameter")["value"]
    okp = (int(float(pt[f"{v}_delivery_eth_transfers"])), int(float(pt[f"{v}_delivery_stablecoin_transfers"])), int(float(pt[f"{v}_delivery_wgnk_v2_transfers"]))) == (c["n_eth"], c["n_tok"], c["n_w2"]) \
        and abs(float(pt[f"{v}_protocol_top_up_usd"]) - c["cost"]) < 1e-6
    print(f"{'OK  ' if okp else 'FAIL'} {v}: parameters_and_totals.csv delivery counts and top-up = recomputed")
    if not okp:
        ko.append((v, "params"))
print("FAILED:", ko or "none")
