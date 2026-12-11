"""Item 3 (C-17): delivery cost and protocol top-up recomputed from the register, return.json and raw constants; no model code."""
import pandas as pd, json, gzip, csv
W = "/data/v0.3_corrections/02_work_v0.3/"; B = "/data/v0.3_corrections/00_baseline_v0.2/"
GAS_ETH, GAS_TOKEN, GAS_SWAP = 21_000, 60_000, 350_000
n = pd.read_csv(W + "registers/register_detailed.csv"); ret = json.load(open(W + "data/raw/return.json")); S = json.load(open(W + "model/summary_three_options.json"))
P = dict(csv.reader(open(W + "registers/parameters_and_totals.csv"))); forms = pd.read_csv(W + "registers/payout_form_summary.csv")
my = json.load(open("/out/my_params_v03.json")); p0 = my["p0"]
gas_price, px = ret["gas_price_gwei"], ret["eth_usd_now"]
fee_gnk = max(int(d["fee_ngonka"]) for d in ret["gnk_txs"].values()) / 1e9
eth_returned = ret["admin_eth"]["after_return"] - ret["admin_eth"]["before_return"]
gnk_returned = sum(int(po["amount"]) for d in ret["gnk_txs"].values() for m in d["messages"] for po in (m.get("fields") or {}).get("payouts") or [] if po.get("denom") == "ngonka") / 1e9
fz = json.load(gzip.open(W + "data/raw/eth/forensics.json.gz")); res = fz["reserves"]; pre = res.get(str(26443607 - 1)) or res.get(str(26443607)); reserve = {"usdt": pre["usdt"], "usdc": pre["usdc"], "dai": 0.0}
g = json.load(gzip.open(W + "data/raw/gonka/gonka.json.gz")); escrow = float(g["escrow"]["now"]["gnk"])
fl = pd.read_csv(W + "registers/bridge_requests_in_flight.csv"); per = fl.groupby("gonka_sender").gnk.sum(); inflight_n, inflight_gnk = int((per >= 0.5).sum()), float(per[per >= 0.5].sum())
print(f"inputs: gas price {gas_price} gwei, ETH {px} USD, Gonka fee {fee_gnk} GNK, ETH returned {eth_returned!r}, GNK returned {gnk_returned!r}, escrow {escrow!r}, reserve {reserve}, in-flight: {len(fl)} requests, {fl.gonka_sender.nunique()} senders, {inflight_n} paid senders, {inflight_gnk!r} GNK, p0 {p0!r}")
print(f"  eth_tx value {ret['eth_tx']['value_eth']!r} (admin after-before {eth_returned!r}, diff {ret['eth_tx']['value_eth'] - eth_returned:.3e})")
bad = 0
def cmp(name, mine, theirs, tol=1e-9):
    global bad
    ok = abs(float(mine) - float(theirs)) <= tol * max(1.0, abs(float(theirs)))
    if not ok: bad += 1; print(f"   MISMATCH {name}: mine {mine!r} theirs {theirs!r}")
    return ok
ncmp = 0
for v in ("v1", "v2", "v3"):
    x = n[n[f"{v}_paid"]]; sv = S["variants"][v]
    tot = {k: float(x[f"{v}_{k}"].sum()) for k in ("gnk", "usdt", "usdc", "dai", "eth")}
    n_eth = int((x[f"{v}_eth"] > 1e-9).sum()); n_tok = int(sum((x[f"{v}_{k}"] > 0.005).sum() for k in ("usdt", "usdc", "dai")))
    n_w2 = int((x[f"{v}_wgnk_v2_units"].map(int) > 0).sum()); n_nat_reg = int((x[f"{v}_gnk_native_ngonka"].map(int) > 0).sum()); n_nat = n_nat_reg + inflight_n
    # the same counts by minimal units of the payout lists (what will actually be sent)
    ui = lambda c: x[f"{v}_{c}"].map(lambda z: int(z))
    u_eth = int((ui("eth_wei") > 0).sum()); u_tok = int(sum((ui(c) > 0).sum() for c in ("usdt_units", "usdc_units", "dai_wei")))
    n_swaps = sum(1 for k in ("usdt", "usdc", "dai") if tot[k] + reserve[k] > 0.005)
    gas_eth = (n_eth * GAS_ETH + (n_tok + 2 + n_w2) * GAS_TOKEN + n_swaps * GAS_SWAP) * gas_price * 1e-9; gas_usd = gas_eth * px
    fee = fee_gnk * n_nat
    stables = tot["usdt"] + tot["usdc"] + tot["dai"] + reserve["usdt"] + reserve["usdc"]
    eth_need = tot["eth"] + stables / px + gas_eth; eth_gap = max(0.0, eth_need - eth_returned)
    gnk_gap = max(0.0, tot["gnk"] + inflight_gnk + fee - gnk_returned - escrow); cost = gnk_gap * p0 + eth_gap * px
    mine = dict(n_eth=n_eth, n_token_transfers=n_tok, n_wgnk_v2_transfers=n_w2, n_native_gnk_transfers=n_nat, n_swaps=n_swaps, gonka_fee_total_gnk=fee, gas_eth=gas_eth, gas_usd=gas_usd, eth_gap=eth_gap, gnk_gap=gnk_gap, cost_usd=cost,
                recipients=len(x), eth_need=eth_need, gnk_need=tot["gnk"] + inflight_gnk + fee)
    res_ = {k: cmp(f"{v}.{k} (summary json)", mine[k], sv[k]) for k in mine}; ncmp += len(res_)
    pmap = {"n_eth": "delivery_eth_transfers", "n_token_transfers": "delivery_stablecoin_transfers", "n_wgnk_v2_transfers": "delivery_wgnk_v2_transfers", "n_native_gnk_transfers": "delivery_native_gnk_transfers", "n_swaps": "delivery_eth_to_stablecoin_swaps",
            "gas_eth": "delivery_gas_eth", "gas_usd": "delivery_gas_usd", "gonka_fee_total_gnk": "delivery_gonka_fee_gnk", "cost_usd": "protocol_top_up_usd", "gnk_gap": "top_up_gnk_from_pool", "eth_gap": "top_up_eth", "recipients": "recipients"}
    res2 = {k: cmp(f"{v}.{pk} (parameters csv)", mine[k], P[f"{v}_{pk}"]) for k, pk in pmap.items()}; ncmp += len(res2)
    for k in ("gnk", "usdt", "usdc", "dai", "eth"): cmp(f"{v}_total_{k} (parameters csv)", tot[k], P[f"{v}_total_{k}"]); cmp(f"{v} totals.{k} (summary)", tot[k], sv["totals"][k]); ncmp += 2
    cmp(f"{v}_total_wgnk_v2", x[f"{v}_wgnk_v2"].sum(), P[f"{v}_total_wgnk_v2"]); cmp(f"{v}_total_gnk_native", x[f"{v}_gnk_native"].sum(), P[f"{v}_total_gnk_native"]); ncmp += 2
    f_ = forms[forms.option == int(v[1])].set_index("form")
    fm = {"WGNK v2": (n_w2, x[f"{v}_wgnk_v2"].sum()), "native GNK (burned before the attack, not delivered)": (n_nat_reg, x[f"{v}_gnk_native"].sum()),
          "USDT": (int((x[f"{v}_usdt"] > 0.005).sum()), tot["usdt"]), "USDC": (int((x[f"{v}_usdc"] > 0.005).sum()), tot["usdc"]), "ETH": (n_eth, tot["eth"]), "native GNK (GNK → WGNK requests never minted)": (inflight_n, inflight_gnk)}
    for k, (cnt, total) in fm.items(): cmp(f"{v} form {k} recipients", cnt, f_.at[k, "recipients"]); cmp(f"{v} form {k} total", total, f_.at[k, "total"]); ncmp += 2
    print(f"{v}: ops ETH {n_eth} | stable {n_tok} | WGNK v2 {n_w2} | native GNK {n_nat_reg}+{inflight_n}={n_nat} | reserve 2 | swaps {n_swaps} || gas {gas_eth:.15f} ETH = ${gas_usd:.6f} | Gonka fee {fee} GNK | ETH gap {eth_gap:.12f} | GNK gap {gnk_gap:.9f} | top-up ${cost:.6f}"
          f" || by units>0: ETH {u_eth}, stable {u_tok}, WGNK v2 {n_w2}; forms listed: {sorted(set(f_.index) - set(fm))}")
    print(f"    components: WGNK v2 transfers {n_w2 * GAS_TOKEN * gas_price * 1e-9:.13f} ETH = ${n_w2 * GAS_TOKEN * gas_price * 1e-9 * px:.6f}; swaps {n_swaps * GAS_SWAP * gas_price * 1e-9 * px:.4f} USD; Gonka fee ${fee * p0:.6f}; old formula (v0.2: n_eth, n_tok+2, 3 swaps) ${(n_eth * GAS_ETH + (n_tok + 2) * GAS_TOKEN + 3 * GAS_SWAP) * gas_price * 1e-9 * px:.6f}")
print("in_flight param:", cmp("in_flight_gnk_native", inflight_gnk, P["in_flight_gnk_native"]), "| summary in_flight recipients/gnk:", S["bridge_in_flight"]["recipients"], S["bridge_in_flight"]["gnk"], "| escrow:", cmp("escrow", escrow, S["escrow_gnk_now"]))
print("p0 params:", cmp("p0", p0, P["p0_usd_per_wgnk"], 0), P["p0_swaps_in_24h_before_attack"], cmp("p0 usd", my["p0info"]["usd_v3"] + my["p0info"]["usd_v4"], P["p0_volume_usd"]), cmp("p0 wgnk", my["p0info"]["wgnk_v3"] + my["p0info"]["wgnk_v4"], P["p0_volume_wgnk"]), "| summary p0 == mine exactly:", S["p0"] == p0, "| k_pool summary", repr(S["k_pool"]["ladder"]), "mine (events)", repr(my["kpool_b"]), "mine (receipts)", repr(my["kpool"]))
print("values compared:", ncmp + 6, "| mismatches:", bad)
# baseline for the "was" numbers
Sb = json.load(open(B + "model/summary_three_options.json"))
print("top-up v0.2 -> v0.3:", {v: (round(Sb["variants"][v]["cost_usd"], 2), round(S["variants"][v]["cost_usd"], 2)) for v in ("v1", "v2", "v3")}, "| gas usd v0.2:", {v: round(Sb["variants"][v]["gas_usd"], 4) for v in ("v1", "v2", "v3")})
