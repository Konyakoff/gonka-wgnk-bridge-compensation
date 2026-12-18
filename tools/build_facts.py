#!/usr/bin/env python3
"""Facts the texts quote and the model does not put into its summary — data/sources/facts_v0.4.json.

    python tools/build_facts.py            # no network; run after tools/build_outputs.py

Three sections:
  anchors      the blocks the rules name, with their times (data/sources/time_anchors.csv);
  corrections  the codes of the corrections of the second layer of v0.4 (R1 … R5 of the decisions of 13–16 Dec 2026);
  facts        name → value; `sources` gives, for every name, where the value comes from.
Nothing is typed in. A fact is either computed here from the files of this repository (registers/, model/, data/raw/) or
copied from data/sources/research_facts_v0.4.json — numbers of the research of 13–16 Dec 2026, each with its own source
note, key and date of the network reading. The script stops if a computed fact contradicts the model summary.

Definitions of the computed facts are next to the code. The less obvious ones:
  upgrade_*                the eight pre-attack burns the Gonka upgrade v0.2.17 completes (data/raw/gonka/bridge_upgrade_v0217.json);
                           "left the register" = what the published v0.3 paid to the owners of those burns (rows of
                           registers/changes_vs_v0.3.csv with the code of R2), split into native GNK and WGNK v2 by the
                           composition of the snapshot amount; `upgrade_date` is an estimate until the file holds the chain's time;
  boundary_effect_*        change of the refund of the one address that sold WGNK between the first data collection and the
                           end of window B; boundary_lp_effect_* — of the liquidity providers; boundary_total_effect_* — both;
  threshold_added_*        rows that became payable under the single threshold of 0.01 USD (code of R5);
  option3_* / option2_*    the refund of losses made after the warning: max(0, M of the option) − max(0, M of option 1) per owner;
  window_b_*               who received the money of the buyers of window B in the same transaction (the seller with the largest sum);
  redirect_*               payees that have an eligible "address 2" under the rule of the address-change form: the payee itself
                           sent at least 1 WGNK to it by a direct transfer call in a block not later than the end of window B, and
                           address 2 is an ordinary key address (not a contract, not one of the service addresses of the model).
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "code"))
from gonka_research import exploit_const as C, exploit_model as M  # noqa: E402

REG, MODEL, RAW, SRC = REPO / "registers", REPO / "model", REPO / "data" / "raw", REPO / "data" / "sources"
CODES = {"R1": "C-28", "R2": "C-29", "R3": "C-30", "R4": "C-31", "R5": "C-32", "INFO": "C-33"}
OPT = ("v1", "v2", "v3")
gz = lambda p: json.loads(gzip.decompress(p.read_bytes()))
f = lambda x: float(x or 0)


def main() -> int:
    s = json.loads((MODEL / "summary_three_options.json").read_text())
    p0, px = s["p0"], s["eth_usd_now"]
    det = pd.read_csv(REG / "register_detailed.csv").set_index("payee_eth_address")
    ch = pd.read_csv(REG / "changes_vs_v0.3.csv")
    ch["codes"] = ch["corrections"].astype(str).map(lambda v: {c.strip() for c in v.replace(";", ",").split(",")})
    ch["usd"] = ch["change"] * ch["currency"].map({"GNK": p0, "USDT": 1.0, "USDC": 1.0, "DAI": 1.0, "ETH": px})
    pay = {p["entity"].lower(): p for p in csv.DictReader(open(MODEL / "payees.csv"))}
    hackers = {e for e, p in pay.items() if p["is_hacker"] in ("True", "1")}
    nonh = {e: p for e, p in pay.items() if e not in hackers}
    facts, src = {}, {}

    def put(name, value, where):
        facts[name], src[name] = value, where

    # ── GNK returned to the community pool ───────────────────────────────────────────────────────────────────────────
    back = pd.read_csv(REG / "gnk_returned_to_pool.csv", dtype={"ngonka": str})
    att = back[back["depositor"] == "address of the attacker"]
    oth = back[back["depositor"] != "address of the attacker"]
    n9 = lambda d: sum(int(x) for x in d["ngonka"]) / 1e9
    ret = json.loads((RAW / "return.json").read_text())
    w = "registers/gnk_returned_to_pool.csv (written from data/raw/return.json)"
    put("gnk_return_attacker_gnk", n9(att), w)
    put("gnk_return_others_gnk", n9(oth), w)
    put("gnk_return_others_addresses", int(ret["gnk_return_recollection"]["recipients_of_attacker_gnk"]),
        "data/raw/return.json, gnk_return_recollection.recipients_of_attacker_gnk: the addresses that had received these GNK from the attacker")
    put("gnk_return_others_depositors", int(oth["depositor_gonka_address"].nunique()), w + ": distinct addresses that paid in (one recipient forwarded its GNK to another, which paid twice)")
    put("gnk_return_others_contributions", int(len(oth)), w)
    put("gnk_return_all_contributions", int(len(back)), w)
    put("gnk_return_total_gnk", n9(back), w)
    if abs(facts["gnk_return_total_gnk"] - s["variants"]["v1"]["gnk_returned"]) > 1e-6:
        raise SystemExit("the returned GNK of the register differ from the model summary")

    # ── the upgrade v0.2.17 ──────────────────────────────────────────────────────────────────────────────────────────
    up = json.loads((RAW / "gonka" / "bridge_upgrade_v0217.json").read_text())
    w = "data/raw/gonka/bridge_upgrade_v0217.json (status: " + up["status"] + ")"
    put("upgrade_proposal", str(up["proposal_id"]), w)
    put("upgrade_height", int(up["upgrade_height"]), w)
    put("upgrade_date", (up.get("upgrade_block_time_utc") or up["expected_execution_date_utc"])[:10],
        w + (": time of the upgrade block" if up.get("upgrade_block_time_utc") else ": expected_execution_date_utc - an ESTIMATE until the upgrade has executed"))
    put("upgrade_prehack_records", int(up["records_n"]), w)
    put("upgrade_prehack_gnk", int(up["total_ngonka"]) / 1e9, w)
    put("upgrade_prehack_owners", int(up["owners_n"]), w)
    log = gz(RAW / "gonka" / "gonka.json.gz")["bridge_transactions"]
    done = {r["id"] for r in up["records"]}
    pend = [x for x in log if x["status"] == "BRIDGE_PENDING" and x["id"] not in done]
    inc = [x for x in pend if x["contractAddress"].lower() == C.WGNK and int(x["blockNumber"]) >= C.KEY_BLOCK]
    inv = [x for x in pend if x not in inc]
    w2 = "data/raw/gonka/gonka.json.gz, bridge_transactions with the status BRIDGE_PENDING other than the eight completed: "
    put("upgrade_voided_incident_records", len(inc), w2 + "burns of WGNK made after the start of the attack")
    put("upgrade_voided_incident_gnk", sum(int(x["amount"]) for x in inc) / 1e9, w2 + "the same, amount")
    put("upgrade_voided_invalid_records", len(inv), w2 + "records that are not burns of WGNK (test receipts of epoch " + ", ".join(sorted({x["epochIndex"] for x in inv})) + ")")
    put("upgrade_voided_invalid_gnk", sum(int(x["amount"]) for x in inv) / 1e9, w2 + "the same, amount")
    r2 = ch[ch["codes"].map(lambda c: CODES["R2"] in c) & (ch["option"] == 1) & (ch["currency"] == "GNK")]
    nat = w2v = 0.0
    for addr, was in zip(r2["payee_eth_address"], r2["v0.3"]):
        d = det.loc[addr]
        pnd, held = f(d["b0_pending_burn_wgnk"]), f(d["b0_wallet_wgnk"]) + f(d["lp_wgnk_before"]) + f(d["via_contract_wgnk"])
        share = pnd / (pnd + held) if held > 0 else 1.0
        nat, w2v = nat + was * share, w2v + was * (1 - share)
    w3 = f"registers/changes_vs_v0.3.csv, rows with the code {CODES['R2']} (option 1, GNK part of v0.3)"
    put("upgrade_register_left_native_gnk", nat, w3 + ", split by the composition of the snapshot amount: the part of the pre-attack burn")
    put("upgrade_register_left_wgnk_v2", w2v, w3 + ": the part of the WGNK held at the snapshot")
    put("upgrade_register_left_recipients", int(r2["payee_eth_address"].nunique()), w3)
    put("upgrade_bridge_over_formula_gnk", facts["upgrade_prehack_gnk"] - float(r2["v0.3"].sum()),
        "GNK the bridge delivers for the eight burns less what the register of v0.3 paid to their owners")
    owners = det[(det["bridge_delivered_gnk"] > 0) & (det["b0_pending_burn_wgnk"] > 0) & (det["category"] != "hacker")]
    put("upgrade_zero_payout_owner_gnk", float(owners.loc[~owners.index.isin(r2["payee_eth_address"]), "bridge_delivered_gnk"].sum()),
        "registers/register_detailed.csv: bridge_delivered_gnk of the owners of completed burns whose payout was zero already in v0.3")

    # ── the end of window B ──────────────────────────────────────────────────────────────────────────────────────────
    sw = pd.read_parquet(RAW / "db" / "swaps.parquet")
    late = sw[sw["block_number"] > s["first_collection_block"]]
    if len(late) != 1 or int(s["t2_block"]) != C.WINDOW_B_END_BLOCK:
        raise SystemExit("expected exactly one pool trade between the first data collection and the end of window B")
    seller = late.iloc[0]["origin_eoa"]
    put("boundary_sale_wgnk", float(late.iloc[0]["amount_wgnk"]), "data/raw/db/swaps.parquet: the one swap in blocks after the first data collection")
    r4 = ch[ch["codes"].map(lambda c: CODES["R4"] in c)]
    for o in (1, 2, 3):
        x = r4[r4["option"] == o]
        w4 = f"registers/changes_vs_v0.3.csv, rows with the code {CODES['R4']}, option {o}, in USD"
        put(f"boundary_effect_v{o}_usd", float(x.loc[x["payee_eth_address"] == seller, "usd"].sum()), w4 + ": the address that sold")
        put(f"boundary_lp_effect_v{o}_usd", float(x.loc[x["payee_eth_address"] != seller, "usd"].sum()), w4 + ": liquidity providers")
        put(f"boundary_total_effect_v{o}_usd", float(x["usd"].sum()), w4 + ": all rows")

    # ── the single payout threshold ──────────────────────────────────────────────────────────────────────────────────
    r5 = ch[ch["codes"].map(lambda c: CODES["R5"] in c) & (ch["option"] == 1) & (ch["currency"] == "GNK")]
    w5 = f"registers/changes_vs_v0.3.csv, rows with the code {CODES['R5']} (option 1; the same rows in every option)"
    put("threshold_added_recipients", int(r5["payee_eth_address"].nunique()), w5)
    put("threshold_added_wgnk_v2", float(r5["v0.4"].sum()), w5 + ": their WGNK v2 in v0.4")
    fl = json.loads((MODEL / "critique.json").read_text())["checks"]["bridge_in_flight"]
    put("threshold_added_in_flight_senders", int(fl["senders_paid"]) - int(fl["senders_ge_half_gnk"]),
        "model/critique.json, bridge_in_flight: senders_paid less senders_ge_half_gnk (the senders the former threshold of 0.5 GNK of v0.3 left unpaid)")

    # ── payee addresses with an EIP-7702 delegation ──────────────────────────────────────────────────────────────────
    code = gz(RAW / "eth" / "payee_code.json.gz")
    paid = det[det[[f"{v}_paid" for v in OPT]].any(axis=1)]
    dl = paid[paid["payee_address_kind"].astype(str).str.contains("7702")]
    w6 = f"registers/register_detailed.csv, paid rows whose address kind is a key address with an EIP-7702 delegation (read at block {code['read_at_block']})"
    put("delegated_payee_addresses", int(len(dl)), w6)
    put("delegated_read_date", code["block_time_utc"][:10], "data/raw/eth/payee_code.json.gz, block_time_utc")
    put("delegated_owed_eth_addresses", int((dl["v3_eth"] > 0).sum()), w6 + ": with ETH in option 3")
    put("delegated_owed_eth_v3", float(dl["v3_eth"].sum()), w6 + ": their ETH in option 3")

    # ── refunds of losses made after the warning: how concentrated they are ──────────────────────────────────────────
    inc3 = sorted((max(0.0, f(p["v3_m_usd"])) - max(0.0, f(p["v1_m_usd"])) for p in nonh.values()), reverse=True)
    inc2 = sorted((max(0.0, f(p["v2_m_usd"])) - max(0.0, f(p["v1_m_usd"])) for p in nonh.values()), reverse=True)
    w7 = "model/payees.csv: max(0, vN_m_usd) - max(0, v1_m_usd) per owner"
    put("option3_increment_usd", sum(inc3), w7 + ", option 3, all owners")
    put("option3_increment_top4_share_pct", sum(inc3[:4]) / sum(inc3) * 100, w7 + ": share of the 4 largest in option 3")
    put("option3_increment_top10_share_pct", sum(inc3[:10]) / sum(inc3) * 100, w7 + ": share of the 10 largest in option 3")
    put("option3_largest_refund_after_warning_usd", inc3[0], w7 + ": the largest, option 3")
    put("option2_largest_refund_after_warning_usd", inc2[0], w7 + ": the largest, option 2")
    put("addresses_with_loss_after_warning", sum(1 for p in nonh.values() if f(p["net_b_usd"]) > 0.01), "model/payees.csv: owners with net_b_usd above 0.01 USD")

    # ── who received the money of the buyers of window B ─────────────────────────────────────────────────────────────
    a2e = {a.strip().lower(): e for e, p in pay.items() for a in p["addresses"].split(";") if a.strip()}
    ent = lambda a: a2e.get(a, a)
    bytx = defaultdict(list)
    for r in csv.DictReader(open(MODEL / "tx_deltas_windows.csv")):
        bytx[r["tx_hash"]].append((r["win"], r["address"].lower(), f(r["d_wgnk"]), f(r["d_usd"])))
    flow, paid_w = defaultdict(lambda: defaultdict(float)), {"A": 0.0, "B": 0.0}
    for rs in bytx.values():
        win = rs[0][0]
        buyers = [(ent(a), -u) for _, a, wg, u in rs if u < -0.01 and wg >= 1 and ent(a) not in hackers]
        sellers = [(ent(a), u) for _, a, wg, u in rs if u > 0.01 and wg <= -1]
        tot = sum(x for _, x in sellers)
        for b, m in buyers:
            paid_w[win] += m
            if win == "B" and tot > 0:
                for s_, x in sellers:
                    if s_ != b:
                        flow[s_][b] += min(m, tot) * x / tot
    top = max(flow, key=lambda k: sum(flow[k].values()))
    kept = {r["entity"].lower(): f(r["profit"]) for r in csv.DictReader(open(MODEL / "critique" / "profit_kept.csv"))}
    w8 = "model/tx_deltas_windows.csv: in a transaction of window B a buyer (WGNK +1 or more, money out) and a seller (WGNK -1 or less, money in); "
    put("window_b_purchases_usd", paid_w["B"], w8 + "money paid by all buyers")
    put("window_b_one_seller_received_usd", sum(flow[top].values()), w8 + "the seller that received most, pro rata to the sellers of the transaction")
    put("window_b_one_seller_gain_usd", kept.get(top, 0.0), "model/critique/profit_kept.csv: the gain of that seller, deducted from nobody")
    put("window_b_one_seller_buyers", len(flow[top]), w8 + "buyers that paid that seller")
    for v in OPT:
        put(f"window_b_one_seller_buyers_payout_{v}_usd", sum(max(0.0, f(pay[b][v + "_m_usd"])) for b in flow[top] if b in pay), "model/payees.csv: max(0, " + v + "_m_usd) of those buyers")

    # ── liquidity providers without a transaction of their own after the snapshot (audit finding F-08) ───────────────
    lp = [p for e, p in nonh.items() if p["category"] == "lp" and f(p["a_n_tx"]) == 0 and f(p["b_n_tx"]) == 0 and f(p["via_contract_wgnk"]) == 0
          and f(p["v3_pay_usdt"]) - f(p["v1_pay_usdt"]) > 0.01]
    put("passive_lp_not_refunded_v1_usdt", sum(f(p["v3_pay_usdt"]) - f(p["v1_pay_usdt"]) for p in lp),
        "model/payees.csv: liquidity providers with no transaction of their own after the snapshot (a_n_tx = b_n_tx = 0, not a contract's amount): v3_pay_usdt - v1_pay_usdt")
    put("passive_lp_owners", len(lp), "the same rows: number of owners")

    # ── the address-change rule: payees with an eligible address 2 ───────────────────────────────────────────────────
    reg = list(csv.DictReader(open(REG / "register.csv")))
    payees = {r["payee_eth_address"]: r for r in reg}
    pools = pd.read_parquet(RAW / "db" / "pools.parquet")
    excl = set()
    for group in ([C.ZERO], [C.WGNK], C.HACKER_ETH, M.INFRA, M.INFRA_HOLDERS, M.ENTRY_POINTS, M.ROUTE_HOPS, M.BUILDERS, M.OWN_POOLS,
                  [p.lower() for p in pools.loc[pools["version"] == "v3", "pool_id"]] + [C.POOL_MANAGER], [M.POOL_FACTORY], C.MONEY,
                  [C.NPM_V3, C.POSM_V4, C.STATE_VIEW_V4, C.CHAINLINK_ETH_USD], gz(RAW / "eth" / "block_miner.json.gz").values()):
        excl |= {a.lower() for a in group}
    txf = {}
    for name in ("swaps", "lp_events", "bridge_events"):                       # sender and target only
        df = pd.read_parquet(RAW / "db" / f"{name}.parquet")
        for h, frm, to in zip(df["tx_hash"], df["origin_eoa"], df["tx_to"]):
            if frm and to:
                txf[h] = {"from": frm.lower(), "to": to.lower()}
    txf.update(json.loads((SRC / "redirect_tx_facts.json").read_text()))
    form_facts = SRC.parents[1] / "redirect_form" / "tools" / "tx_facts.json"   # the form's own reading of early senders and calls
    if form_facts.exists():
        txf.update({h: {k: (v.lower() if isinstance(v, str) else v) for k, v in t.items()} for h, t in json.loads(form_facts.read_text()).items()})
    for h, t in gz(RAW / "eth" / "post_txs.json.gz").items():                  # the data set's own copy wins
        txf[h] = {"from": t["from"].lower(), "to": (t["to"] or "").lower(), "input": t["input"].lower()}
    kinds = {a: t["kind"] == "contract" for a, t in gz(RAW / "eth" / "twins.json.gz").items()}
    for a, c in code["addresses"].items():                                     # the later reading wins
        kinds[a] = bool(c["code_bytes"]) and not (c["code_bytes"] == 23 and c["code_head"].startswith("0xef0100"))

    def direct(fact, a1, a2):
        if fact is None:
            return None
        if fact["from"] != a1 or fact["to"] != C.WGNK:
            return False
        if "input" not in fact:
            return None
        call = fact["input"]
        if len(call) == 10:
            return call == "0xa9059cbb"
        return call.startswith("0xa9059cbb") and len(call) >= 138 and call[10:74] == "0" * 24 + a2[2:]

    tr = pd.read_parquet(RAW / "eth" / "wgnk_transfers.parquet")
    tr = tr[(tr["block_number"] <= C.WINDOW_B_END_BLOCK) & tr["from_addr"].isin(set(payees))]
    pairs, unchecked = set(), set()
    for r in tr.itertuples(index=False):
        a1, a2 = r.from_addr, r.to_addr
        if a1 == a2 or int(r.value_raw) < 10 ** 9 or a2 in excl or kinds.get(a2):
            continue
        d = direct(txf.get(r.tx_hash), a1, a2)
        if d is not False:
            (pairs if d else unchecked).add((a1, a2))
    unchecked -= pairs
    with_pair = {a for a, _ in pairs | unchecked}
    money = lambda r: any(f(r[f"option{o}_{k}"]) > 0 for o in "123" for k in ("usdt", "usdc", "dai", "eth"))
    w9 = ("data/raw/eth/wgnk_transfers.parquet up to block " + str(C.WINDOW_B_END_BLOCK) + ", senders of transactions from the data set, data/sources/redirect_tx_facts.json and redirect_form/tools/tx_facts.json: "
          "payee itself called transfer() of at least 1 WGNK to an address that is not a contract and not a service address; ")
    put("redirect_payees", len(with_pair), w9 + "payees with at least one such address (a pair whose sender the data does not hold is counted and is checked on chain by the form)")
    put("redirect_pairs", len(pairs | unchecked), w9 + "pairs")
    put("redirect_pairs_sender_not_in_data", len(unchecked), w9 + "pairs whose transaction sender is not in the data")
    put("redirect_payees_with_money", sum(1 for a in with_pair if money(payees[a])), w9 + "of those payees, the ones owed money in any option")
    put("redirect_dir", "redirect_form", "the folder of the address-change form in the repository (a name, not a number)")

    # ── numbers of the research (copied with their provenance) ───────────────────────────────────────────────────────
    research = json.loads((SRC / "research_facts_v0.4.json").read_text())["facts"]
    for name, d in research.items():
        if name not in facts:                                                    # a fact computed here from the package wins
            put(name, d["value"], f"data/sources/research_facts_v0.4.json: {d['source']} → {d['key']}" + (f"; computed on {d['computed_on']}" if d.get("computed_on") else ""))

    anchors = {r["id"]: {"block": int(r["block"]), "time_utc": r["time_utc"], "hash": r["hash"]} for r in csv.DictReader(open(SRC / "time_anchors.csv"))}
    for a_id, key in (("T0", "t0_block"), ("SNAP", "snap_block"), ("T1", "t1_block"), ("T2", "t2_block"), ("RES", "reserve_snap_block"), ("FREEZE", "first_collection_block")):
        if anchors[a_id]["block"] != int(s[key]):
            raise SystemExit(f"anchor {a_id} differs from model/summary_three_options.json ({key})")
    bts = gz(RAW / "eth" / "block_ts.json.gz")
    for a_id, a in anchors.items():                                              # block times against the data set, where it has the block
        ts = bts.get(str(a["block"]))
        if ts is not None and time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(ts))) != a["time_utc"]:
            raise SystemExit(f"anchor {a_id}: the time differs from data/raw/eth/block_ts.json.gz")
    doc = {"what": "Facts quoted by the texts of v0.4 that are not in the model summary; built by tools/build_facts.py, nothing typed in",
           "anchors": anchors, "corrections": CODES, "facts": {k: facts[k] for k in sorted(facts)}, "sources": {k: src[k] for k in sorted(src)}}
    (SRC / "facts_v0.4.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    print(f"facts: {len(facts)} ({len(facts) - sum(1 for n in research if n in facts and src[n].startswith('data/sources/research'))} computed from the package, "
          f"{sum(1 for n in facts if src[n].startswith('data/sources/research'))} copied from the research); anchors: {len(anchors)}; main seller of window B: {top}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
