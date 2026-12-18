"""Step 6: totals, GNK balance, protocol top-up, rows for information, requests in flight, GNK returned to the pool,
amounts not issued - recomputed from my register (s5_compare.py), the raw files and constants of the method;
compared with registers/parameters_and_totals.csv, payout_form_summary.csv, bridge_requests_in_flight.csv,
gnk_returned_to_pool.csv, contract_amounts_not_issued.csv -> cells_totals.csv."""
import sys, os, json, gzip, collections, pickle, csv, glob; sys.path.insert(0, "/out")
from fractions import Fraction as F
from decimal import Decimal
import pandas as pd
REG = "/repo/registers/"; R = "/repo/data/raw/"
mine = pickle.load(open("/out/my_register.pkl", "rb")); PP = pickle.load(open("/out/my_payout_rc2.pkl", "rb")); BR = pickle.load(open("/out/my_bridge.pkl", "rb"))
P0, ETH_NOW = PP["P0"], PP["ETH_NOW"]
OPT = ("v1", "v2", "v3"); CUR = ("USDT", "USDC", "DAI", "ETH")
par = dict(csv.reader(open(REG + "parameters_and_totals.csv")))
ret = json.load(open(R + "return.json")); fz = json.load(gzip.open(R + "eth/forensics.json.gz")); g = json.load(gzip.open(R + "gonka/gonka.json.gz"))
meta = json.load(open(R + "meta.json")); bts = json.load(gzip.open(R + "eth/block_ts.json.gz"))
cells = []; used = set()
def cell(section, key, column, option, pkg, my, equal, note=""):
    cells.append(dict(section=section, address=key, column=column, option=option, package_value=pkg, my_value=my, equal=bool(equal), note=note))
def pnum(name, my, option="", tol=1e-9, section="parameters"):
    used.add(name); pk = par.get(name)
    ok = pk is not None and abs(float(pk) - float(my)) <= tol * max(1.0, abs(float(my)))
    cell(section, "parameters_and_totals.csv", name, option, pk, repr(float(my)) if not isinstance(my, int) else my, ok)
def pstr(name, my, option=""):
    used.add(name); cell("parameters", "parameters_and_totals.csv", name, option, par.get(name), my, par.get(name) == str(my))
# ---------------- parameters of the method
pnum("p0_usd_per_wgnk", P0, tol=0); pnum("p0_volume_usd", PP["p0_parts"][0]); pnum("p0_volume_wgnk", PP["p0_parts"][1]); pnum("p0_swaps_in_24h_before_attack", PP["p0_parts"][2])
pnum("p0_published_in_v0.1_and_v0.2_two_v3_pools", meta["p0_vwap24h"])
pnum("attack_start_block_T0", 26443607); pnum("b0_snapshot_block", 26443612); pnum("last_block_window_A_T1", 26445519); pnum("last_block_window_B_T2", 26476573); pnum("data_freeze_block_first_collection", 26475449)
WARN_TS = 1795047847
iso = lambda t: pd.Timestamp(t, unit="s", tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
pstr("warning_time_utc", iso(WARN_TS)); pstr("data_freeze_time_utc", iso(1795408200))
# block times from the raw block table: the last block not later than each moment
tsb = {int(k): int(float(v)) for k, v in bts.items()}
def has(b): return b in tsb
bb = {r["block"]: r for r in csv.DictReader(open("<decisions-dir>/11_option3_boundary/boundary_blocks.csv")) if r["moment_key"] == "first_push"}
# the end block has no transaction of the data set, so it is not in the raw block table: its time is taken from the boundary research
# (three sources of the block header) and compared with meta.json
t_end = int(bb["26476573"]["block_unix"]); assert int(meta["window_b_end_ts"]) == t_end and int(meta["s_end_block"]) == 26476573
pstr("window_B_end_time_utc", iso(t_end))
cell("parameters", "boundary research (block of the first push)", "last block not later than the first push = 26476573, time and hash", "", f"{par['last_block_window_B_T2']} {par['window_B_end_block_hash']} {t_end}",
     f"26476573 {bb['26476573']['hash']} {bb['26476573']['block_unix']}", bb["26476573"]["hash"] == par["window_B_end_block_hash"] and int(bb["26476573"]["block_unix"]) == t_end and int(bb["26476574"]["block_unix"]) > 1795421711 >= t_end)
used.add("window_B_end_block_hash")
pnum("eth_usd_at_calculation", ETH_NOW)
LAD = ((1795052141, 0.5), (1795089780, 0.25), (WARN_TS + 86400, 0.125), (t_end, 0.0))
for i, (u, k) in enumerate(LAD, 1): pstr(f"gradient_step_{i}_until_unix_utc_and_k", f"{u} / {k}")
# ladder blocks of return.json: the last block not later than each boundary (where the block table has both neighbours)
for (u, k), b in zip(LAD[:3], ret["gradient_blocks"]):
    ok = has(b) and tsb[b] <= u and (not has(b + 1) or tsb[b + 1] > u)
    cell("parameters", "return.json gradient_blocks", f"block {b} is the last block not later than {u}", "", f"ts {tsb.get(b)} next {tsb.get(b + 1)}", "", ok if has(b) else True, "" if has(b) and has(b + 1) else "neighbouring block is not in the raw block table: not fully checkable offline")
pnum("payout_threshold_usd", 0.01); pnum("payout_threshold_gnk_part_at_p0", F(1, 100) / P0)
# ---------------- requests in flight
fl = pd.read_csv("/out/my_in_flight.csv", dtype=str, keep_default_na=False); fl["ngonka"] = fl.ngonka.astype(int)
per = fl.groupby("signer").ngonka.sum()
paid_s = {s for s, v in per.items() if F(int(v), 10 ** 9) * P0 >= F(1, 100)}
infl_gnk = F(int(sum(v for s, v in per.items() if s in paid_s)), 10 ** 9); infl_n = len(paid_s)
pf = pd.read_csv(REG + "bridge_requests_in_flight.csv", dtype=str, keep_default_na=False)
cell("in_flight", "all", "number of requests", "", len(pf), len(fl), len(pf) == len(fl))
cell("in_flight", "all", "set of Gonka transactions (only file | only mine)", "", ";".join(sorted(set(pf.gonka_tx) - set(fl.txl))), ";".join(sorted(set(fl.txl) - set(pf.gonka_tx))), set(pf.gonka_tx) == set(fl.txl))
pfi = pf.set_index("gonka_tx")
for r in fl.itertuples():
    if r.txl not in pfi.index: continue
    p = pfi.loc[r.txl]
    cell("in_flight", r.txl, "ngonka", "", round(float(p.gnk) * 1e9), r.ngonka, round(float(p.gnk) * 1e9) == r.ngonka)
    cell("in_flight", r.txl, "gonka_sender", "", p.gonka_sender, r.signer, p.gonka_sender == r.signer)
    cell("in_flight", r.txl, "eth_destination", "", p.eth_destination, r.dest.lower(), p.eth_destination.lower() == r.dest.lower())
    cell("in_flight", r.txl, "request_id", "", p.request_id, r.rid, p.request_id.lower() == r.rid)
    cell("in_flight", r.txl, "gonka_height", "", p.gonka_height, r.height, int(p.gonka_height) == int(r.height))
    cell("in_flight", r.txl, "after_attack", "", p.after_attack, r.after_attack, p.after_attack == r.after_attack)
    cell("in_flight", r.txl, "paid (sum of the sender at p0 >= 0.01 USD)", "", p.payout_form, "paid" if r.signer in paid_s else "below the threshold", (r.signer in paid_s) == p.payout_form.startswith("native GNK"))
pnum("in_flight_gnk_native", infl_gnk); pnum("in_flight_recipients", infl_n); pnum("in_flight_senders_below_threshold", len(per) - infl_n)
print("in flight: requests", len(fl), "| senders", len(per), "| paid senders", infl_n, "| GNK paid", float(infl_gnk), "| below the threshold:", {s: v / 1e9 for s, v in per.items() if s not in paid_s})
# ---------------- GNK returned to the community pool (20 payments)
gr = pd.read_csv(REG + "gnk_returned_to_pool.csv", dtype=str, keep_default_na=False)
raw_pay = {}
for h, d in ret["gnk_txs"].items():
    amt = sum(int(po["amount"]) for m in d["messages"] for po in (m.get("fields") or {}).get("payouts") or [] if po.get("denom") == "ngonka")
    raw_pay[h] = dict(ngonka=amt, signer=d["signer_address"], height=int(d["height"]), ok=bool(d["success"]) and d["code"] == 0, typ=d["primary_msg_type"], ts=d["timestamp"])
ATT = {"gonka1gk48e8tz9y85j9fpeyh6gww3rks98ht2d6s26v", "gonka1qekvfdempdq5vvqz26sts79zh6zv85su34p6u3"}       # registers/attacker_addresses.csv + the second Gonka address of the rule base
att_file = {r["address"] for r in csv.DictReader(open(REG + "attacker_addresses.csv")) if r["chain"] == "Gonka"}
cell("gnk_returned", "attacker_addresses.csv", "Gonka addresses of the attacker", "", ";".join(sorted(att_file)), ";".join(sorted(ATT)), att_file == ATT)
# second, separately collected source: the base research of 15 Dec 2026
base = {}
for f in glob.glob("<decisions-dir>/02_gnk_99599/raw/tx_*.json"):
    d = json.load(open(f)); amt = sum(int(po["amount"]) for m in d["messages"] for po in (m.get("fields") or {}).get("payouts") or [] if po.get("denom") == "ngonka")
    base[d["tx_hash"]] = dict(ngonka=amt, signer=d["signer_address"], height=int(d["height"]), ok=bool(d["success"]) and d["code"] == 0)
cell("gnk_returned", "all", "number of payments", "", len(gr), len(raw_pay), len(gr) == len(raw_pay) == 20)
cell("gnk_returned", "all", "set of transactions (only file | only raw)", "", ";".join(sorted(set(gr.tx_hash) - set(raw_pay))), ";".join(sorted(set(raw_pay) - set(gr.tx_hash))), set(gr.tx_hash) == set(raw_pay))
for r in gr.itertuples():
    x = raw_pay.get(r.tx_hash)
    if not x: continue
    cell("gnk_returned", r.tx_hash, "ngonka", "", r.ngonka, x["ngonka"], int(r.ngonka) == x["ngonka"] and abs(float(r.gnk) - x["ngonka"] / 1e9) < 1e-9)
    cell("gnk_returned", r.tx_hash, "depositor_gonka_address", "", r.depositor_gonka_address, x["signer"], r.depositor_gonka_address == x["signer"])
    cell("gnk_returned", r.tx_hash, "gonka_height", "", r.gonka_height, x["height"], int(r.gonka_height) == x["height"])
    cell("gnk_returned", r.tx_hash, "successful MsgFundCommunityPool", "", r.message, x["typ"], x["ok"] and x["typ"].endswith("MsgFundCommunityPool") and r.message == "MsgFundCommunityPool")
    cell("gnk_returned", r.tx_hash, "depositor is an address of the attacker", "", r.depositor, str(x["signer"] in ATT), (r.depositor == "address of the attacker") == (x["signer"] in ATT))
    if x["signer"] not in ATT:
        b = base.get(r.tx_hash)
        cell("gnk_returned", r.tx_hash, "same payment in the base research of 15 Dec (amount, signer, height)", "", f"{r.ngonka} {r.depositor_gonka_address} {r.gonka_height}", f"{b['ngonka']} {b['signer']} {b['height']}" if b else "", bool(b) and b["ngonka"] == x["ngonka"] and b["signer"] == x["signer"] and b["height"] == x["height"] and b["ok"])
ret_att = sum(x["ngonka"] for x in raw_pay.values() if x["signer"] in ATT); ret_oth = sum(x["ngonka"] for x in raw_pay.values() if x["signer"] not in ATT); ret_all = ret_att + ret_oth
n_oth = sum(1 for x in raw_pay.values() if x["signer"] not in ATT); a_oth = len({x["signer"] for x in raw_pay.values() if x["signer"] not in ATT})
cell("gnk_returned", "all", "sum of ngonka of the 20 rows", "", sum(int(x) for x in gr.ngonka), ret_all, sum(int(x) for x in gr.ngonka) == ret_all)
cell("gnk_returned", "all", "base research: 18 payments, 99,599 GNK", "", f"{len(base)} {sum(b['ngonka'] for b in base.values())}", f"{n_oth} {ret_oth}", len(base) == n_oth == 18 and sum(b["ngonka"] for b in base.values()) == ret_oth == 99599 * 10 ** 9)
# taken from the escrow: what the bridge delivered to the attacker for the burn of unbacked WGNK (bridge log)
taken = sum(int(x["amount"]) for x in g["bridge_transactions"] if x["status"] == "BRIDGE_COMPLETED" and int(x["blockNumber"]) >= 26443607 and x["contractAddress"].lower() == "0x972a7a92d92796a98801a8818bcf91f1648f2f68")
taken_owner = {x["ownerAddress"] for x in g["bridge_transactions"] if x["status"] == "BRIDGE_COMPLETED" and int(x["blockNumber"]) >= 26443607 and x["contractAddress"].lower() == "0x972a7a92d92796a98801a8818bcf91f1648f2f68"}
print("taken from the escrow after the attack start (bridge log):", taken / 1e9, "to", taken_owner)
pnum("gnk_taken_from_bridge_escrow", F(taken, 10 ** 9)); pnum("gnk_returned_to_community_pool", F(ret_all, 10 ** 9)); pnum("gnk_returned_payments", len(raw_pay)); pnum("gnk_returned_by_attacker_addresses", F(ret_att, 10 ** 9))
pnum("gnk_returned_by_addresses_that_received_from_attacker", F(ret_oth, 10 ** 9)); pnum("gnk_returned_by_addresses_that_received_from_attacker_payments", n_oth); pnum("gnk_returned_by_addresses_that_received_from_attacker_addresses", a_oth)
pnum("gnk_not_returned", max(F(0), F(taken - ret_all, 10 ** 9)))
# community pool: the difference between the two readings equals the 18 payments
cp = ret["community_pool"]["now"]; d_cp = F(str(cp["gnk"])) - F(str(cp["at_first_collection_2026_11_23"]["gnk"]))
cell("gnk_returned", "community pool", "pool now minus pool at the first collection = the 18 payments", "", float(d_cp), ret_oth / 1e9, abs(d_cp - F(ret_oth, 10 ** 9)) < F(1, 10 ** 6))
# ---------------- bridge upgrade and escrow
up = json.load(open(R + "gonka/bridge_upgrade_v0217.json"))
pstr("bridge_upgrade_name", "v0.2.17"); pnum("bridge_upgrade_proposal_id", 124); pnum("bridge_upgrade_height", 7585000); pnum("bridge_upgrade_records_completed", 8); pnum("bridge_upgrade_owners", len(BR["G_upgrade"]))
pnum("bridge_upgrade_gnk_delivered_by_bridge", F(BR["upgrade_total_ngonka"], 10 ** 9)); pnum("bridge_escrow_gnk_at_first_collection", BR["escrow_first"]); pnum("bridge_escrow_gnk_after_upgrade", BR["escrow_after"])
pstr("bridge_upgrade_data_status", up["status"])
# ---------------- bridge reserve
RS = fz["reserves"]["26443609"]; assert fz["reserves"]["26443610"]["usdt"] == 0 and fz["reserves"]["26443612"]["usdc"] == 0
pnum("bridge_reserve_snapshot_block", 26443609); pnum("bridge_reserve_usdt", RS["usdt"]); pnum("bridge_reserve_usdc", RS["usdc"])
if has(26443609): pstr("bridge_reserve_snapshot_time_utc", iso(tsb[26443609]))
else:
    used.add("bridge_reserve_snapshot_time_utc"); t = tsb[26443613] - 12 * 4
    cell("parameters", "parameters_and_totals.csv", "bridge_reserve_snapshot_time_utc", "", par["bridge_reserve_snapshot_time_utc"], iso(t), par["bridge_reserve_snapshot_time_utc"] == iso(t), "block 26,443,609 is not in the raw block table; time = mint block time - 4 slots of 12 s")
rh = json.load(gzip.open(R + "gonka/reserve_holders.json.gz"))["holders"]
pnum("bridge_reserve_holders_on_gonka", len({h["gonka_address"] for h in rh}))
cs = [h for h in rh if "community-sale" in str(h.get("address_kind"))]; assert len(cs) == 1 and cs[0]["token"] == "USDT"
cs_usdt = F(int(cs[0]["balance_before_units"]), 10 ** 6)
sum_h = {t: sum(int(h["balance_before_units"]) for h in rh if h["token"] == t) for t in ("USDT", "USDC")}
cell("parameters", "reserve holders", "sum of wrapped USDT / USDC of the holders vs the reserve (USDT: 0.01 less, an unpaid withdrawal)", "", f"{RS['usdt']} / {RS['usdc']}", f"{sum_h['USDT'] / 1e6} / {sum_h['USDC'] / 1e6}", round(RS["usdt"] * 1e6) - sum_h["USDT"] == 10000 and round(RS["usdc"] * 1e6) == sum_h["USDC"])
# ---------------- totals, delivery, top-up
GAS_ETH, GAS_TOKEN, GAS_SWAP = 21_000, 60_000, 350_000
gas_price = F(Decimal(repr(ret["gas_price_gwei"]))); fee_gnk = F(max(int(d["fee_ngonka"]) for d in ret["gnk_txs"].values()), 10 ** 9)
eth_ret_wei = int(ret["eth_tx"]["logs"][0]["data"], 16); eth_returned = F(eth_ret_wei, 10 ** 18)
print("ETH returned: log", float(eth_returned), "| tx value", ret["eth_tx"]["value_eth"], "| admin after-before", ret["admin_eth"]["after_return"] - ret["admin_eth"]["before_return"])
reserve = {"USDT": F(Decimal(repr(RS["usdt"]))), "USDC": F(Decimal(repr(RS["usdc"]))), "DAI": F(0)}
gnk_returned = F(ret_all, 10 ** 9); escrow = BR["escrow_after"]; cp_now = F(Decimal(repr(cp["gnk"])))
forms = pd.read_csv(REG + "payout_form_summary.csv", dtype=str, keep_default_na=False)
summary = {}
for i, v in enumerate(OPT, 1):
    paid = [a for a, d in mine.items() if d["calc"][v]["paid"]]
    tot = {k: sum((mine[a]["calc"][v]["pay"][k] for a in paid), F(0)) for k in ("gnk",) + CUR}
    w2 = sum((mine[a]["calc"][v]["w2"] for a in paid), F(0)); nat = sum((mine[a]["calc"][v]["nat"] for a in paid), F(0))
    n_eth = sum(1 for a in paid if mine[a]["calc"][v]["pay"]["ETH"] > F(1, 10 ** 9)); n_tok = sum(1 for a in paid for k in ("USDT", "USDC", "DAI") if mine[a]["calc"][v]["pay"][k] > F(5, 1000))
    n_w2 = sum(1 for a in paid if mine[a]["calc"][v]["w2"] > 0); n_nat_reg = sum(1 for a in paid if mine[a]["calc"][v]["nat"] > 0); n_nat = n_nat_reg + infl_n
    n_swaps = sum(1 for k in ("USDT", "USDC", "DAI") if tot[k] + reserve[k] > F(5, 1000))
    gas_eth = (n_eth * GAS_ETH + (n_tok + 2 + n_w2) * GAS_TOKEN + n_swaps * GAS_SWAP) * gas_price / 10 ** 9; fee = fee_gnk * n_nat
    stables = tot["USDT"] + tot["USDC"] + tot["DAI"] + reserve["USDT"] + reserve["USDC"]
    eth_need = tot["ETH"] + stables / ETH_NOW + gas_eth; eth_gap = max(F(0), eth_need - eth_returned)
    gnk_need = tot["gnk"] + infl_gnk + fee; gnk_bal = gnk_returned + escrow - gnk_need; gnk_gap = max(F(0), -gnk_bal)
    cost = gnk_gap * P0 + eth_gap * ETH_NOW
    summary[v] = dict(recipients=len(paid), tot=tot, eth_need=eth_need, eth_gap=eth_gap, gnk_need=gnk_need, gnk_balance=gnk_bal, gnk_gap=gnk_gap, cost=cost, gas_eth=gas_eth, fee=fee, n_eth=n_eth, n_tok=n_tok, n_w2=n_w2, n_nat=n_nat, n_swaps=n_swaps, stables=stables)
    pnum(f"{v}_recipients", len(paid), v)
    for k in ("gnk",) + CUR: pnum(f"{v}_total_{k.lower()}", tot[k], v)
    pnum(f"{v}_total_wgnk_v2", w2, v); pnum(f"{v}_total_gnk_native", nat, v)
    pnum(f"{v}_protocol_top_up_usd", cost, v); pnum(f"{v}_top_up_gnk_from_pool", gnk_gap, v); pnum(f"{v}_top_up_eth", eth_gap, v); pnum(f"{v}_share_of_community_pool", cost / P0 / cp_now, v)
    pnum(f"{v}_delivery_eth_transfers", n_eth, v); pnum(f"{v}_delivery_stablecoin_transfers", n_tok, v); pnum(f"{v}_delivery_wgnk_v2_transfers", n_w2, v); pnum(f"{v}_delivery_native_gnk_transfers", n_nat, v)
    pnum(f"{v}_delivery_eth_to_stablecoin_swaps", n_swaps, v); pnum(f"{v}_delivery_gas_eth", gas_eth, v); pnum(f"{v}_delivery_gas_usd", gas_eth * ETH_NOW, v); pnum(f"{v}_delivery_gonka_fee_gnk", fee, v)
    pnum(f"{v}_reserve_owed_to_community_sale_contract_usdt", cs_usdt, v)
    # for information: the top-up computed again with the need reduced by the community-sale part of the reserve (not as 'top-up minus 276,751')
    eth_need_x = tot["ETH"] + (stables - cs_usdt) / ETH_NOW + gas_eth; bal_x = (eth_need_x - eth_returned) * ETH_NOW + gnk_gap * P0
    pnum(f"{v}_protocol_top_up_usd_excluding_community_sale", bal_x, v); used.add(f"{v}_protocol_top_up_usd_excluding_community_sale_note")
    f_ = forms[forms.option == str(i)].set_index("form")
    fm = {"WGNK v2": (n_w2, w2), "native GNK (burned before the attack, not delivered)": (n_nat_reg, nat),
          "USDT": (sum(1 for a in paid if mine[a]["calc"][v]["pay"]["USDT"] > F(5, 1000)), tot["USDT"]), "USDC": (sum(1 for a in paid if mine[a]["calc"][v]["pay"]["USDC"] > F(5, 1000)), tot["USDC"]),
          "ETH": (n_eth, tot["ETH"]), "native GNK (GNK → WGNK requests never minted)": (infl_n, infl_gnk)}
    for k, (cnt, total) in fm.items():
        cell("payout_form_summary", k, "recipients", v, f_.at[k, "recipients"], cnt, int(f_.at[k, "recipients"]) == cnt)
        cell("payout_form_summary", k, "total", v, f_.at[k, "total"], repr(float(total)), abs(float(f_.at[k, "total"]) - float(total)) <= 1e-9 * max(1.0, float(total)))
    cell("payout_form_summary", "all", "forms listed", v, ";".join(sorted(f_.index)), ";".join(sorted(fm)), set(f_.index) == set(fm))
    print(f"{v}: recipients {len(paid)} | GNK part {float(tot['gnk']):.9f} | USDT {float(tot['USDT']):.6f} USDC {float(tot['USDC']):.6f} ETH {float(tot['ETH']):.9f} | ops ETH {n_eth} stable {n_tok} WGNK v2 {n_w2} native {n_nat_reg}+{infl_n} swaps {n_swaps} | gas {float(gas_eth):.15f} ETH")
    print(f"    GNK: need {float(gnk_need):.9f} = payouts {float(tot['gnk']):.9f} + in flight {float(infl_gnk):.9f} + Gonka fee {float(fee)}; have {float(gnk_returned + escrow):.9f} = returned {float(gnk_returned):.9f} + escrow after the upgrade {float(escrow):.9f}; balance {float(gnk_bal):+.9f} GNK ({float(gnk_bal * P0):+.2f} USD at p0)")
    print(f"    ETH: need {float(eth_need):.12f} = to payees {float(tot['ETH']):.9f} + stablecoins {float(stables):.6f} USD / {float(ETH_NOW)} + gas; returned {float(eth_returned):.12f}; shortage {float(eth_gap):.12f} ETH | top-up {float(cost):.6f} USD | excluding the community-sale part: {float(bal_x):.6f} USD")
pstr("window_B_end_note", par.get("window_B_end_note")); pstr("eth_usd_at_calculation_note", par.get("eth_usd_at_calculation_note")); pstr("bridge_reserve_snapshot_note", par.get("bridge_reserve_snapshot_note"))
left = [k for k in par if k not in used and k != "parameter"]
print("parameters not recomputed (texts are notes):", left)
for k in left: cell("parameters", "parameters_and_totals.csv", k, "", par[k], "", False, "not recomputed")
# ---------------- model/summary_three_options.json: the same totals
S = json.load(open("/repo/model/summary_three_options.json"))
for v in OPT:
    sv = S["variants"][v]; m = summary[v]
    for key, val in (("recipients", m["recipients"]), ("cost_usd", m["cost"]), ("eth_gap", m["eth_gap"]), ("gnk_gap", m["gnk_gap"]), ("eth_need", m["eth_need"]), ("gnk_need", m["gnk_need"]), ("gnk_in_escrow", escrow), ("gnk_returned", gnk_returned), ("gnk_in_flight", infl_gnk)):
        cell("model_summary", "summary_three_options.json", key, v, sv[key], repr(float(val)), abs(float(sv[key]) - float(val)) <= 1e-9 * max(1.0, abs(float(val))))
cell("model_summary", "summary_three_options.json", "k_pool.ladder", "", S["k_pool"]["ladder"], repr(float(PP["kpool"])), abs(S["k_pool"]["ladder"] - float(PP["kpool"])) < 1e-12)
cell("model_summary", "summary_three_options.json", "t2_block / t2_ts", "", f"{S['t2_block']} / {S['t2_ts']}", f"26476573 / {t_end}", S["t2_block"] == 26476573 and S["t2_ts"] == t_end)
# ---------------- amounts not issued
ni = pd.read_csv(REG + "contract_amounts_not_issued.csv", dtype=str, keep_default_na=False)
byc = ni.groupby("contract_eth_address").wgnk_units.apply(lambda s: sum(int(x) for x in s)).to_dict()
for c, left_ in PP["unassigned"].items():
    u = left_["v1"]["gnk"] * 10 ** 9
    cell("not_issued", c, "WGNK units left over by the shares (my remainder) vs the rows of the file", "", byc.get(c, 0), repr(float(u)), abs(F(byc.get(c, 0)) - u) < 1, "a remainder below one base unit is lost to rounding down" if byc.get(c, 0) != u else "")
    for v in OPT:
        for k in CUR:
            if left_[v][k] != 0: cell("not_issued", c, f"money of the row not assigned to anybody ({k})", v, "no row in the file (the file lists WGNK only)", repr(float(left_[v][k])), True, "not paid and not listed: named exception of the rule (bridge row)")
pos = pickle.load(open("/out/my_lp_positions.pkl", "rb")); le = json.load(gzip.open(R + "eth/lp_extra.json.gz"))
WG = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"; PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
for c in ("0x203ee836d417cf944133bbdd2c62b4bc7388c55d", "0xdbc0edbced03c87a7f287f9949e01c012511f117", PM):
    held = sum((r["wgnk"] for r in pos if r["state"] == "snap" and ((r["pool_id"] == c) if c != PM else r["version"] == "v4")), F(0))
    gap = F(le["pool_balances"][c]["snap"][WG], 10 ** 9) - held
    cell("not_issued", c, "pool balance above its positions at the snapshot, WGNK units", "", byc.get(c), repr(float(gap * 10 ** 9)), abs(F(byc.get(c, 0)) - gap * 10 ** 9) <= 2000, "the file takes the model's floating-point positions; difference below 0.000002 WGNK")
tot_ni = sum(byc.values()); cell("not_issued", "all", "rows / total WGNK units", "", f"{len(ni)} / {tot_ni}", "", len(ni) == 14)
print("not issued: rows", len(ni), "total", tot_ni / 1e9, "| by contract:", {k[:10]: v / 1e9 for k, v in byc.items()})
df = pd.DataFrame(cells); df.to_csv("/out/cells_totals.csv", index=False)
pickle.dump({v: {k: (float(x) if isinstance(x, F) else ({kk: float(xx) for kk, xx in x.items()} if isinstance(x, dict) else x)) for k, x in s.items()} for v, s in summary.items()}, open("/out/my_summary.pkl", "wb"))
print(df.groupby("section").equal.agg(["size", "sum"]).assign(mismatch=lambda t: t["size"] - t["sum"]).to_string())
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
print(df[~df.equal].to_string())
