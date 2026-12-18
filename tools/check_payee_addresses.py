#!/usr/bin/env python3
"""Re-check of every payee address and of the payout form (v0.2): offline, from the registers and data/raw.

    python tools/check_payee_addresses.py [--out model/payee_address_check.json]

The GNK part of a payout is paid as WGNK v2 to the payee's Ethereum address; only WGNK that had been burned before the
attack (and the GNK → WGNK requests that were never minted) are paid as native GNK on Gonka. The script checks that
every address is a well-formed Ethereum address that is listed once and is not the attacker's, that the WGNK v2 amount
rests on WGNK the address really had at the snapshot (the wallet balance is recomputed here from the raw transfer log,
independently of the model), that the two forms add up to the checked total, and (v0.3: C-21; v0.4: C-22 … C-26) that every contract of the register has a decision and is paid only as that decision says.
Exit code 1 on any problem.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eip55 import checksum_address  # noqa: E402

SNAP_BLOCK = 26_443_612
OPTIONS = ("v1", "v2", "v3")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "model" / "payee_address_check.json"))
    args = ap.parse_args()
    reg = REPO / "registers"
    det = pd.read_csv(reg / "register_detailed.csv")
    paid_any = det[det[[f"{v}_paid" for v in OPTIONS]].any(axis=1)]
    problems: list[str] = []
    out: dict = {"payees_paid_in_any_option": int(len(paid_any))}

    # 1. the address itself
    bad_fmt = [a for a in det["payee_eth_address"] if not re.fullmatch(r"0x[0-9a-f]{40}", str(a))]
    bad_sum = [a for a, c in zip(det["payee_eth_address"], det["payee_eth_address_checksum"]) if checksum_address(a) != c or c.lower() != a]
    dup = det["payee_eth_address"][det["payee_eth_address"].duplicated()].tolist()
    att = pd.read_csv(reg / "attacker_addresses.csv")
    att_eth = set(att.loc[att["chain"] == "Ethereum", "address"].str.lower())
    att_paid = sorted(set(paid_any["payee_eth_address"]) & att_eth) + paid_any.loc[paid_any["category"] == "hacker", "payee_eth_address"].tolist()
    for name, lst in (("malformed address", bad_fmt), ("checksum form does not match", bad_sum), ("address listed twice", dup), ("attacker address is paid", att_paid)):
        if lst:
            problems.append(f"{name}: {len(lst)}, e.g. {lst[0]}")
    out["address_format"] = {"rows": int(len(det)), "malformed": len(bad_fmt), "checksum_mismatch": len(bad_sum), "duplicates": len(dup), "attacker_paid": len(att_paid)}

    # 2. what the WGNK v2 amount rests on: WGNK in the wallet at the snapshot (recomputed from the raw log) or in a liquidity position
    tr = pd.read_parquet(REPO / "data" / "raw" / "eth" / "wgnk_transfers.parquet")
    tr = tr[tr["block_number"] <= SNAP_BLOCK]
    bal: dict[str, int] = {}
    for f, t, raw in zip(tr["from_addr"], tr["to_addr"], tr["value_raw"]):
        bal[f] = bal.get(f, 0) - int(raw)
        bal[t] = bal.get(t, 0) + int(raw)
    mine = det["payee_eth_address"].map(lambda a: bal.get(a, 0) / 1e9)
    d_wallet = (mine - det["b0_wallet_wgnk"]).abs()
    out["wallet_balance_at_snapshot"] = {"recomputed_from": "data/raw/eth/wgnk_transfers.parquet", "rows": int(len(det)), "largest_difference_wgnk": float(d_wallet.max())}
    if float(d_wallet.max()) > 1e-6:
        problems.append(f"wallet balance at the snapshot differs for {int((d_wallet > 1e-6).sum())} addresses, e.g. {det.loc[d_wallet.idxmax(), 'payee_eth_address']}")
    lp = pd.read_csv(REPO / "model" / "lp_positions.csv")
    lp_owners = set(lp.loc[(lp["state"] == "snap") & (lp["wgnk"] > 0), "owner"].str.lower()) | set(lp.loc[(lp["state"] == "snap") & (lp["wgnk"] > 0), "entity"].str.lower())
    no_basis, lp_not_owner = [], []
    for v in OPTIONS:
        x = det[det[f"{v}_paid"] & (det[f"{v}_wgnk_v2"] > 0)]
        no_basis += x.loc[(x["b0_wallet_wgnk"] + x["lp_wgnk_before"] + x["via_contract_wgnk"]) <= 0, "payee_eth_address"].tolist()
        lp_not_owner += x.loc[(x["lp_wgnk_before"] > 0) & ~x["payee_eth_address"].isin(lp_owners), "payee_eth_address"].tolist()
    if no_basis:
        problems.append(f"WGNK v2 without WGNK at the snapshot: {len(set(no_basis))}, e.g. {no_basis[0]}")
    if lp_not_owner:
        problems.append(f"liquidity WGNK credited to an address that is not the position owner: {len(set(lp_not_owner))}, e.g. {lp_not_owner[0]}")
    out["wgnk_v2_basis"] = {"without_wgnk_at_snapshot": len(set(no_basis)), "lp_wgnk_not_position_owner": len(set(lp_not_owner))}

    # 3. the two forms add up; the native part exists only where WGNK had been burned before the attack
    tw = json.loads(gzip.decompress((REPO / "data" / "raw" / "eth" / "twins.json.gz").read_bytes()))
    forms = {}
    for v in OPTIONS:
        u = det[f"{v}_wgnk_v2_units"].map(int) + det[f"{v}_gnk_native_ngonka"].map(int) - det[f"{v}_gnk_ngonka"].map(int)
        fl = (det[f"{v}_wgnk_v2"] + det[f"{v}_gnk_native"] - det[f"{v}_gnk"]).abs()
        if int(u.abs().max()) or float(fl.max()) > 1e-9:
            problems.append(f"{v}: WGNK v2 + native GNK does not equal the GNK-equivalent total")
        nat = det[det[f"{v}_gnk_native"] > 0]
        wrong = nat[nat["b0_pending_burn_wgnk"] <= 0]
        if len(wrong):
            problems.append(f"{v}: native GNK without a pre-attack burn: {len(wrong)}")
        for a, g in zip(nat["payee_eth_address"], nat["gnk_native_gonka_address"]):
            derived = (tw.get(a) or {}).get("gonka")
            if not isinstance(g, str) or not re.fullmatch(r"gonka1[0-9a-z]{38}", g) or g != derived:
                problems.append(f"{v}: Gonka address of the native part of {a} is {g!r}, derived from the key: {derived!r}")
        x = det[det[f"{v}_paid"]]
        forms[v] = {"wgnk_v2_recipients": int((x[f"{v}_wgnk_v2"] > 0).sum()), "wgnk_v2_units": str(sum(Decimal(s) for s in x[f"{v}_wgnk_v2_units"].map(str))),
                    "gnk_native_recipients": int((x[f"{v}_gnk_native"] > 0).sum()), "gnk_native_ngonka": str(sum(Decimal(s) for s in x[f"{v}_gnk_native_ngonka"].map(str))),
                    "gnk_equivalent_ngonka": str(sum(Decimal(s) for s in x[f"{v}_gnk_ngonka"].map(str)))}
        o = pd.read_csv(reg / f"option_{v[1]}_payouts.csv")
        if list(o["payee_eth_address"]) != list(x.sort_values([f"{v}_value_usd", "payee_eth_address"], ascending=[False, True])["payee_eth_address"]):
            problems.append(f"{v}: the per-option list does not list exactly the paid rows of the register")
        j = o.set_index("payee_eth_address").join(x.set_index("payee_eth_address"), rsuffix="_r")
        for a_, b_ in (("wgnk_v2_units", f"{v}_wgnk_v2_units"), ("gnk_native_ngonka", f"{v}_gnk_native_ngonka"), ("usdt_units", f"{v}_usdt_units"),
                       ("usdc_units", f"{v}_usdc_units"), ("eth_wei", f"{v}_eth_wei")):
            if (j[a_].map(str) != j[b_].map(str)).any():
                problems.append(f"{v}: {a_} of the per-option list differs from the register")
    out["payout_form"] = forms

    # 4. requests in flight: native GNK to the Gonka sender
    fl_ = pd.read_csv(reg / "bridge_requests_in_flight.csv")
    bad_s = [s for s in fl_["gonka_sender"] if not re.fullmatch(r"gonka1[0-9a-z]{38}", str(s))]
    per_sender = fl_.groupby("gonka_sender")["gnk"].transform("sum")
    # v0.4 (C-32): one payout threshold for everything - 0.01 USD; a GNK amount is valued at the pre-hack price p0
    p0_ = float(pd.read_csv(reg / "parameters_and_totals.csv").set_index("parameter").at["p0_usd_per_wgnk", "value"])
    listed = per_sender * p0_ >= 0.01
    want = ["native GNK to the Gonka sender" if ok_ else "below the payout threshold (0.01 USD at the pre-hack price, per sender) - not paid" for ok_ in listed]
    if bad_s or list(fl_["payout_form"]) != want:
        problems.append(f"requests in flight: malformed sender or payout form ({len(bad_s)})")
    refunded = fl_[listed]
    out["requests_in_flight"] = {"requests": int(len(fl_)), "senders": int(fl_["gonka_sender"].nunique()), "gnk": float(fl_["gnk"].sum()),
                                 "senders_refunded": int(refunded["gonka_sender"].nunique()), "gnk_refunded": float(refunded["gnk"].sum()),
                                 "senders_below_threshold": int(fl_.loc[~listed, "gonka_sender"].nunique()), "gnk_below_threshold": float(fl_.loc[~listed, "gnk"].sum()),
                                 "payout_threshold_usd": 0.01}

    # 5. kind of every payee address now, against the kind recorded on 19 Nov 2026
    code = json.loads(gzip.decompress((REPO / "data" / "raw" / "eth" / "payee_code.json.gz").read_bytes()))
    missing = sorted(set(paid_any["payee_eth_address"]) - set(code["addresses"]))
    if missing:
        problems.append(f"address kind was not read for {len(missing)} payees, e.g. {missing[0]}")
    then = paid_any["payee_eth_address"].map(lambda a: (tw.get(a) or {}).get("kind"))
    now = paid_any["payee_address_kind"]
    changed = paid_any[then.notna() & ((then == "contract") != now.str.startswith("contract"))]      # an address not seen on 19 Nov has no earlier kind
    if len(changed):
        problems.append(f"{len(changed)} payees changed between a key address and a contract since 19 Nov 2026, e.g. {changed['payee_eth_address'].iloc[0]}")
    cols = ["payee_eth_address", "payee_address_kind", "category"] + [f"{v}_{k}" for v in OPTIONS for k in ("wgnk_v2", "usdt", "usdc", "eth")]
    # v0.3 (C-21): every contract in the register has a decision kept by hand (registers/contract_payee_notes.csv); the register
    # pays a contract only where the decision is pay_contract, and the beneficiaries of a contract only by the listed shares
    is_c = det["payee_is_contract"] == True  # noqa: E712
    contracts = paid_any.loc[paid_any["payee_is_contract"] == True, cols].sort_values("v3_wgnk_v2", ascending=False)  # noqa: E712
    notes = pd.read_csv(reg / "contract_payee_notes.csv")
    bens = pd.read_csv(reg / "contract_beneficiaries.csv", dtype=str)
    table = pd.read_csv(REPO / "model" / "critique" / "contract_payees.csv")
    known = set(det.loc[is_c, "payee_eth_address"])
    if set(notes["payee_eth_address"]) != known or notes["payee_eth_address"].duplicated().any():
        problems.append(f"contract_payee_notes.csv does not cover exactly the contracts of the register: {sorted(set(notes['payee_eth_address']) ^ known)[:3]}")
    if not set(notes["decision"]) <= {"pay_contract", "pay_beneficiaries", "not_paid"}:
        problems.append("contract_payee_notes.csv: unknown decision")
    dec = dict(zip(notes["payee_eth_address"], notes["decision"]))
    wrong_paid = [a for a in contracts["payee_eth_address"] if dec.get(a) != "pay_contract"]
    if wrong_paid:
        problems.append(f"a contract is paid without the decision pay_contract: {wrong_paid[:3]}")
    if set(det.loc[det["contract_decision"].fillna("") != "", "payee_eth_address"]) - set(dec) or any(
            dec.get(a) != d_ for a, d_ in zip(det["payee_eth_address"], det["contract_decision"].fillna("")) if d_):
        problems.append("the decision column of the register differs from contract_payee_notes.csv")
    if set(bens["contract_eth_address"]) != {a for a, d_ in dec.items() if d_ == "pay_beneficiaries"}:
        problems.append("contract_beneficiaries.csv must list beneficiaries exactly for the contracts with the decision pay_beneficiaries")
    drow = det.set_index("payee_eth_address")
    trow = table.set_index("payee_eth_address")
    for c, g in bens.groupby("contract_eth_address"):
        share = sum(Decimal(n_) / Decimal(d_) for n_, d_ in zip(g["share_numerator"], g["share_denominator"]))
        if share > 1:
            problems.append(f"{c}: the shares of the beneficiaries add up to more than one")
        for b in g.itertuples(index=False):
            a = b.beneficiary_eth_address
            if a not in drow.index:
                problems.append(f"{c}: beneficiary {a} is not in the register")
                continue
            kind = str(drow.at[a, "payee_address_kind"])
            if kind.startswith("contract") and dec.get(a) != "pay_contract":
                problems.append(f"{c}: beneficiary {a} is a contract without the decision pay_contract")
            want = float(trow.at[c, "v1_wgnk_v2"]) * int(b.share_numerator) / int(b.share_denominator)
            if float(drow.at[a, "v1_gnk"]) + 1e-6 < want:
                problems.append(f"{c}: beneficiary {a} is paid less WGNK v2 than its share of the contract's amount")
    if set(table["payee_eth_address"]) != set(notes["payee_eth_address"]):
        problems.append("model/critique/contract_payees.csv does not list exactly the contracts of contract_payee_notes.csv (run tools/build_outputs.py)")
    by_dec = {k: {"contracts": int(len(g)), **{f"{v}_wgnk_v2": float(g[f"{v}_wgnk_v2"].sum()) for v in OPTIONS}, **{f"{v}_usdt": float(g[f"{v}_usdt"].sum()) for v in OPTIONS},
                  **{f"{v}_eth": float(g[f"{v}_eth"].sum()) for v in OPTIONS}}
              for k, g in table[table["payee_eth_address"].isin(set(notes["payee_eth_address"]) - set(bens["beneficiary_eth_address"]))].groupby("decision")}
    by_reason = {k: {"contracts": int(len(g)), "v1_wgnk_v2": float(g["v1_wgnk_v2"].sum()), "v3_usdt": float(g["v3_usdt"].sum())}
                 for k, g in table[table["decision"] == "not_paid"].groupby("reason")}
    # v0.4 (C-23 … C-26): the shares of contract_beneficiaries.csv against the raw data they are derived from, and the parts that
    # are not issued against what the listed shares leave over
    by_reason_all = {k: {"contracts": int(len(g)), "decision": str(g["decision"].iloc[0]), **{f"{v}_wgnk_v2": float(g[f"{v}_wgnk_v2"].sum()) for v in OPTIONS}, "v3_usdt": float(g["v3_usdt"].sum())}
                     for k, g in table[table["payee_eth_address"].isin(set(notes["payee_eth_address"]) - set(bens["beneficiary_eth_address"]))].groupby("reason")}
    ev = json.loads(gzip.decompress((REPO / "data" / "raw" / "eth" / "contract_evidence.json.gz").read_bytes()))
    br_path = REPO / "data" / "raw" / "bridges" / "bridged_wgnk.json.gz"
    br = json.loads(gzip.decompress(br_path.read_bytes())) if br_path.exists() else None
    ni_path = reg / "contract_amounts_not_issued.csv"
    ni = pd.read_csv(ni_path, dtype=str) if ni_path.exists() else pd.DataFrame(columns=["contract_eth_address", "part", "wgnk_units", "wgnk", "reason", "evidence"])
    why = dict(zip(notes["payee_eth_address"], notes["reason"]))
    num = {(b.contract_eth_address, b.beneficiary_eth_address): (int(b.share_numerator), int(b.share_denominator)) for b in bens.itertuples(index=False)}
    not_issued = {"rows": int(len(ni)), "wgnk": 0.0, "by_contract": {}}
    for c, g in bens.groupby("contract_eth_address"):
        r_ = why.get(c)
        units = round(float(trow.at[c, "v1_wgnk_v2"]) * 1e9)                         # the contract's amount in base units (9 decimals)
        left = units - sum(units * int(n_) // int(d_) for n_, d_ in zip(g["share_numerator"], g["share_denominator"]))
        listed = int(ni.loc[ni["contract_eth_address"] == c, "wgnk_units"].astype(int).sum())
        if abs(left - listed) > len(g) + 1:                                          # one unit of rounding per share
            problems.append(f"{c}: the listed shares leave {left} units of WGNK, contract_amounts_not_issued.csv lists {listed}")
        if listed:
            not_issued["by_contract"][c] = listed / 1e9
            not_issued["wgnk"] += listed / 1e9
        if r_ == "ledger_pool_shares":
            st = ev["share_tokens"][c]
            sh, debt = {k: int(v) for k, v in st["holders_at_snapshot"].items()}, {k: int(v) for k, v in st["debt_token"]["holders_at_snapshot"].items()}
            net = {a: sh.get(a, 0) - debt.get(a, 0) for a in set(sh) | set(debt)}
            if any(int(v) for v in st["other_tokens_supply_at_snapshot"].values()) or min(net.values()) < 0:
                problems.append(f"{c}: the pool has other accounting tokens in supply or a negative net position - the split by net position does not hold")
            for (c_, a), (n_, d_) in num.items():
                if c_ == c and (n_ != net.get(a) or d_ != sum(net.values())):
                    problems.append(f"{c}: the share of {a} is not its net position in the pool's books ({net.get(a)} of {sum(net.values())})")
        elif r_ == "ledger_offers":
            mo = ev["ledgers"]["market_offers"]
            makers = {o["maker"] for o in mo["offers"].values() if o["sells"] and o["status"] == 0 and int(o["escrow"])}
            if mo["wgnk_in_escrow_of_sell_offers"] != mo["wgnk_balance"] or makers != set(g["beneficiary_eth_address"]) or len(makers) != 1:
                problems.append(f"{c}: the beneficiaries are not exactly the makers of the sell offers that hold the contract's WGNK")
        elif r_ == "ledger_accounts":
            fv = ev["ledgers"]["fee_vault_accounts"]
            if not (fv["sum_of_accounts"] == fv["allocatedFees"] == fv["wgnk_balance"]):
                problems.append(f"{c}: the accounts read do not add up to the vault's allocated fees and balance")
            for (c_, a), (n_, d_) in num.items():
                if c_ == c and (str(n_) != fv["accounts"].get(a) or str(d_) != fv["wgnk_balance"]):
                    problems.append(f"{c}: the share of {a} is not its balance in the vault's books")
        elif r_ == "wrapped_token_holders":
            if br is None:
                problems.append("data/raw/bridges/bridged_wgnk.json.gz is missing")
                continue
            want = {}
            if c == br["ethereum"]["wormhole"]["bridge"]:
                arb, bal = br["arbitrum"], int(br["ethereum"]["wormhole"]["wgnk_balance_units"])
                if int(arb["total_supply_units"]) + int(br["solana"]["supply_units_now"]) * 10 != bal or int(br["ethereum"]["wormhole"]["outstandingBridged_8_decimals"]) * 10 != bal:
                    problems.append(f"{c}: the wrapped supply on the other networks does not equal the bridge's balance")
                pm = arb["uniswap_v4"]
                pos = [p_ for pool in pm["pools"] for p_ in pool["positions"] if int(p_["liquidity"]) > 0]
                direct = {h["address"]: int(h["units"]) for h in arb["holders"] if h["kind_on_arbitrum"].startswith("key address") and h["kind_on_ethereum_now"].startswith("key address")}
                if len(pm["pools"]) == 1 and len({p_["owner_at_block"] for p_ in pos}) == 1 and pos[0]["owner_kind_on_ethereum_now"].startswith("key address"):
                    o_ = pos[0]["owner_at_block"]
                    want[o_] = int(pm["token_balance_units"]) - int(pm["protocol_fees_accrued_units"]) + direct.get(o_, 0)
                else:
                    problems.append(f"{c}: more than one Uniswap v4 pool, position or owner on Arbitrum - the share of the position owner must be computed per position")
            else:
                hyp, bal = br["hyperevm"], int(br["ethereum"]["debridge"]["wgnk_balance_units"])
                if int(hyp["total_supply_units"]) != int(br["ethereum"]["debridge"]["locked_balance_units"]) or \
                        int(br["ethereum"]["debridge"]["locked_balance_units"]) + int(br["ethereum"]["debridge"]["collected_fees_units"]) != bal:
                    problems.append(f"{c}: the gate's books (locked balance, collected fees) and the wrapped supply do not add up to its balance")
                want = {h["address"]: int(h["units"]) for h in hyp["holders"] if h["kind_on_hyperevm"].startswith("key address") and h["kind_on_ethereum_now"].startswith("key address")}
            got = {a: n_ for (c_, a), (n_, d_) in num.items() if c_ == c}
            if got != want or any(d_ != bal for (c_, a), (n_, d_) in num.items() if c_ == c):
                problems.append(f"{c}: the beneficiaries are not exactly the key-address holders of the wrapped token with their units: {sorted(set(got) ^ set(want))[:3]}")
            if (g["scope"] != "wgnk").any():
                problems.append(f"{c}: a holder of a wrapped token must receive a share of the WGNK part only (scope wgnk)")
    not_issued.update({"contract_rule_rows": int(ni["contract_eth_address"].isin(set(bens["contract_eth_address"])).sum()), "contract_rule_wgnk": not_issued["wgnk"]})
    # v0.4 (C-33, audit finding F-10): WGNK that lay in the two Uniswap v3 pools and in the Uniswap v4 PoolManager above all liquidity
    # positions at the snapshot (protocol fees not collected, rounding) is booked to no address by the pools: it is listed as not
    # issued, like the same record of the pool on Arbitrum. The three rows must equal the reconciliation of the model.
    rec_ = json.loads((REPO / "model" / "checks_reconciliation.json").read_text())
    uni = {p_.lower(): v_["pool_balance"] - v_["positions"] for p_, v_ in rec_["lp_vs_pool_snap"].items()}
    uni["0x000000000004444c5dc75cb358380d2e3de08a90"] = rec_["lp_vs_pm_snap"]["pool_manager_balance"] - rec_["lp_vs_pm_snap"]["positions_v4"]
    uni_w = 0.0
    for a_, left_ in uni.items():
        listed = int(ni.loc[ni["contract_eth_address"] == a_, "wgnk_units"].astype(int).sum())
        if abs(listed / 1e9 - left_) > 1e-6:
            problems.append(f"{a_}: the pool holds {left_:.9f} WGNK above its positions at the snapshot, contract_amounts_not_issued.csv lists {listed / 1e9:.9f}")
        not_issued["by_contract"][a_] = listed / 1e9
        uni_w += listed / 1e9
    not_issued.update({"uniswap_pools_rows": int(ni["contract_eth_address"].isin(set(uni)).sum()), "uniswap_pools_wgnk": uni_w, "wgnk": not_issued["wgnk"] + uni_w})
    stray = sorted(set(ni["contract_eth_address"]) - set(bens["contract_eth_address"]) - set(uni))
    if stray:
        problems.append(f"contract_amounts_not_issued.csv lists a part of an address that is neither a contract with beneficiaries nor a Uniswap pool: {stray[:3]}")
    if (table["decision"] == "not_paid").any():
        problems.append("v0.4 has no contract with the decision not_paid: a part that cannot be delivered is listed in contract_amounts_not_issued.csv")
    deleg = paid_any[now.str.contains("7702")]
    if ((det["payee_address_kind"] == "") | det["payee_address_kind"].isna()).ne(det["payee_is_contract"].isna()).any():
        problems.append("payee_is_contract must be empty exactly where the kind of the address was not read")
    out["address_kind"] = {"read_at_block": code["read_at_block"], "read_at_utc": code["block_time_utc"], "by_kind": now.value_counts().to_dict(),
                           "key_addresses_that_got_a_7702_delegation_since_19_nov": int(((then == "eoa") & now.str.contains("7702")).sum()),
                           "contracts": int(len(contracts)), "contracts_in_the_register": int(len(notes)), "contracts_by_decision": by_dec,
                           "contracts_not_paid_by_reason": by_reason, "contracts_by_reason": by_reason_all, "wgnk_not_issued": not_issued,
                           "delegated_7702": {"payees": int(len(deleg)), **{f"{v}_wgnk_v2": float(deleg.loc[deleg[f"{v}_paid"], f"{v}_wgnk_v2"].sum()) for v in OPTIONS}},
                           "contracts_wgnk_v2": {v: float(contracts[f"{v}_wgnk_v2"].sum()) for v in OPTIONS},
                           "contracts_usdt": {v: float(contracts[f"{v}_usdt"].sum()) for v in OPTIONS},
                           "contracts_eth": {v: float(contracts[f"{v}_eth"].sum()) for v in OPTIONS}}
    never_sent = paid_any[paid_any["gonka_address_status"].str.startswith("no outgoing tx")]
    out["never_sent_a_transaction"] = {"payees": int(len(never_sent)), **{f"{v}_wgnk_v2": float(never_sent.loc[never_sent[f"{v}_paid"], f"{v}_wgnk_v2"].sum()) for v in OPTIONS}}
    out["problems"] = problems
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
