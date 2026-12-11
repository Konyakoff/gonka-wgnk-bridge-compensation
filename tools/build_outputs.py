#!/usr/bin/env python3
"""Rebuild model/ and registers/ of this working copy from a work dir produced by tools/run_model.py.

    python tools/build_outputs.py --work DIR [--baseline ../00_baseline_v0.2]

Same file names and columns as the published versions, so that verify/run.py can check the candidate the same way; v0.2 added
the payout form (WGNK v2 to the Ethereum address / native GNK) and the kind of every payee address as extra columns.
Static columns that do not depend on the calculation (Gonka address derived from the Ethereum key, its status) are taken
from the published register by payee address. The baseline is a checkout of the previous published version (for v0.3:
tag `v0.2-draft`); `registers/changes_vs_v0.2.csv` lists every payout that differs from it.
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sys
import warnings
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "code"))
warnings.filterwarnings("ignore")

from gonka_research import critique  # noqa: E402
from gonka_research.comp_variants import payout_form  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from eip55 import checksum_address  # noqa: E402
from gonka_research.lite import Paths  # noqa: E402

OPTIONS = ("v1", "v2", "v3")
MODEL_TABLES = ("variants", "payees", "tx_deltas_windows", "lp_positions")


def _base_units(x: float, dec: int, keep: int) -> str:
    """Amount in whole minimal units, rounded DOWN to `keep` decimals.

    The amount is a 64-bit float. Its shortest decimal form is cut down to `keep` decimals exactly. Sums of token amounts
    carry binary noise (3479.9965789999997 stands for 3479.996579): if the value sits within 4096 float steps below the
    next unit, it is that unit. A genuine value just below a unit (6.999999998298 is a million float steps below 7.000000)
    is not lifted. Checked against exact rational arithmetic on every non-zero cell of single-address payees: 0 differences
    (independent_review/r2_units.py)."""
    import math
    from decimal import ROUND_DOWN, Decimal
    x = float(x)
    if not x > 0:
        return "0"
    s = Decimal(repr(x)).scaleb(keep)
    units = int(s.to_integral_value(rounding=ROUND_DOWN))
    noise = 4096 * math.ulp(x) * 10 ** keep
    if noise < 0.01 and float(units + 1 - s) <= noise:
        units += 1
    return str(units * 10 ** (dec - keep)) if units > 0 else "0"


WORMHOLE_TOKEN_BRIDGE = "0x3ee18b2214aff97000d974cf647e7c347e8fa585"


def payee_kind(addr: str, rec: dict | None) -> str:
    """Kind of a payee address from the raw answers of tools/collect_payee_code.py (data/raw/eth/payee_code.json.gz).

    A coarse label only: what is done with a contract's amount is decided in registers/contract_payee_notes.csv (v0.3, C-21)."""
    if rec is None:
        return "not checked"
    if not rec["code_bytes"]:
        return "key address"
    if rec["code_head"].startswith("0xef0100"):
        return "key address with EIP-7702 delegation"
    pr = rec.get("probes") or {}
    has = lambda k: pr.get(k) not in (None, "0x") and int(pr[k], 16) != 0
    if addr == WORMHOLE_TOKEN_BRIDGE:
        return "contract: token bridge of another network"
    if has("getOwners") and has("getThreshold"):
        return "contract: multisig wallet"
    if has("entryPoint"):
        return "contract: smart account"
    if has("owner") and int(pr["owner"], 16) != 0xDEAD:       # owner() = 0x…dEaD is nobody
        return "contract: has an owner"
    return "contract: other"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--baseline", default=str(REPO.parent / "00_baseline_v0.2"))
    args = ap.parse_args()
    work, base = Path(args.work), Path(args.baseline)
    paths = Paths(work)
    model, reg = REPO / "model", REPO / "registers"

    # model/
    for t in MODEL_TABLES:
        pd.read_parquet(work / "model" / "parquet" / f"{t}.parquet").to_csv(model / f"{t}.csv", index=False)
    shutil.copy2(work / "model" / "comp3.json", model / "summary_three_options.json")
    shutil.copy2(work / "checks.json", model / "checks_reconciliation.json")
    d = critique._load(paths)
    (work / "model" / "critique").mkdir(parents=True, exist_ok=True)
    pub = json.loads((base / "model" / "critique.json").read_text())
    crit = {"generated_utc": pd.Timestamp.now(tz="UTC").isoformat(), "option": "v1", "p0": d["p0"], "totals_v1": critique._tot(d), "checks": {}}
    for fn in critique.CHECKS:
        try:
            r = fn(d)
        except Exception as e:  # noqa: BLE001
            r = {"id": fn.__name__, "error": f"{type(e).__name__}: {e}"}
        name = r.get("id", fn.__name__)
        if "error" in r and fn.__name__ != "fixes":
            raise RuntimeError(f"self-audit check {fn.__name__} failed: {r['error']}")       # never replace a failed check by published figures
        if name == "fixes" or "error" in r:
            # «fixes» сравнивает с черновиком до публикации v0.1 — исторические цифры; берём из опубликованного файла как есть
            r = pub["checks"].get(name, r)
        crit["checks"][name] = r
    (model / "critique.json").write_text(json.dumps(crit, ensure_ascii=False, indent=1, default=str) + "\n")
    for f in sorted((work / "model" / "critique").glob("*.csv")):
        shutil.copy2(f, model / "critique" / f.name)

    # registers/
    pt = pd.read_parquet(work / "model" / "parquet" / "payees.parquet")
    s = json.loads((work / "model" / "comp3.json").read_text())
    old = pd.read_csv(base / "registers" / "register_detailed.csv").set_index("payee_eth_address")
    rows = []
    for _, r in pt.iterrows():
        a = r["entity"]
        st = old.loc[a] if a in old.index else None
        row = {"payee_eth_address": a, "owner_group": r["owner"], "group_size": int(r["group_size"]), "all_addresses": r["addresses"],
               "gonka_address": st["gonka_address"] if st is not None else None,
               "gonka_address_status": st["gonka_address_status"] if st is not None else "not checked - claim needed",
               "gonka_key_already_signed": bool(st["gonka_key_already_signed"]) if st is not None else False,
               "category": "hacker" if r["is_hacker"] else r["category"], "b0_wallet_wgnk": r["b0_wallet"], "b0_pending_burn_wgnk": r["b0_pending_burn"],
               "lp_wgnk_before": r["lp_w_before"], "honest_wgnk": r["honest_wgnk"], "net_a_usd": r["net_a_usd"], "net_b_usd": r["net_b_usd"],
               "traded_after_warning": bool(r["has_b"]), "phi_option2": r["v2_phi"]}
        for v in OPTIONS:
            row.update({f"{v}_gnk": r[f"{v}_pay_gnk"], f"{v}_usdt": r[f"{v}_pay_usdt"], f"{v}_usdc": r[f"{v}_pay_usdc"], f"{v}_dai": r[f"{v}_pay_dai"],
                        f"{v}_eth": r[f"{v}_pay_eth"], f"{v}_value_usd": r[f"{v}_value_usd"], f"{v}_paid": bool(r[f"{v}_paid"])})
        rows.append(row)
    df = pd.DataFrame(rows)
    det = df.copy()
    for v in OPTIONS:
        i = det.columns.get_loc(f"{v}_eth") + 1
        for name, col, dec, keep in ((f"{v}_eth_wei", f"{v}_eth", 18, 9), (f"{v}_dai_wei", f"{v}_dai", 18, 9), (f"{v}_usdc_units", f"{v}_usdc", 6, 6),
                                     (f"{v}_usdt_units", f"{v}_usdt", 6, 6), (f"{v}_gnk_ngonka", f"{v}_gnk", 9, 9)):
            det.insert(i, name, det[col].fillna(0.0).map(lambda x, d_=dec, k=keep: _base_units(float(x), d_, k)))
    # column order of the published register; the payout-form columns of the baseline are added below, in the same order
    det = det[[c for c in pd.read_csv(base / "registers" / "register_detailed.csv", nrows=0).columns if c in det.columns]]
    # v0.2: the same address in the mixed-case (EIP-55) form people copy from wallets; the lower-case column stays the join key
    det["payee_eth_address_checksum"] = det["payee_eth_address"].map(checksum_address)
    # v0.2, payout form: the GNK-equivalent amount is paid in the form the asset had at the snapshot. WGNK in the wallet or in
    # a liquidity position → WGNK v2 to the same Ethereum address. WGNK burned before the attack and not yet delivered by the
    # bridge → native GNK to the Gonka address the bridge recorded. An owner with both gets the amount split by composition.
    # Minimal units: the native part is cut down, WGNK v2 is the checked total minus the native part, so the two always add up.
    native_to = {}
    for x_ in json.loads((work / "model" / "ex_model.json").read_text()).get("pending_pre") or []:
        if x_.get("eth_owner"):
            native_to.setdefault(x_["eth_owner"].lower(), set()).add(x_["ownerAddress"])
    if any(len(v_) > 1 for v_ in native_to.values()):
        raise ValueError("one Ethereum owner of pre-attack burns maps to several Gonka addresses")
    # v0.3 (C-21): WGNK that a contract held at the snapshot and that is paid to the address behind it counts as held WGNK
    det["via_contract_wgnk"] = pt["via_contract_wgnk"].astype(float).values
    det["contract_decision"] = pt["contract_decision"].fillna("").values
    pend = det["b0_pending_burn_wgnk"].astype(float)
    held = det["b0_wallet_wgnk"].astype(float) + det["lp_wgnk_before"].astype(float) + det["via_contract_wgnk"]
    units9 = lambda col: col.map(lambda x: int(_base_units(float(x), 9, 9)))
    p_u = units9(pend)
    h_u = units9(pend) + units9(det["b0_wallet_wgnk"].astype(float)) + units9(det["lp_wgnk_before"].astype(float)) + units9(det["via_contract_wgnk"])
    for v in OPTIONS:
        tot_u = det[f"{v}_gnk_ngonka"].map(int)
        nat_u = pd.Series([t * p // h if p and h else 0 for t, p, h in zip(tot_u, p_u, h_u)], index=det.index)
        nat_u = nat_u.where(held > 0, tot_u.where(pend > 0, 0))
        w2_, nat_ = payout_form(pend, held, det[f"{v}_gnk"].astype(float))     # the same function the budget uses (v0.3)
        det[f"{v}_gnk_native"] = nat_
        det[f"{v}_wgnk_v2"] = w2_
        det[f"{v}_gnk_native_ngonka"] = nat_u.map(str)
        det[f"{v}_wgnk_v2_units"] = (tot_u - nat_u).map(str)
    det["gnk_native_gonka_address"] = det["payee_eth_address"].map(lambda a: next(iter(native_to.get(a, [])), None))
    code_p = REPO / "data" / "raw" / "eth" / "payee_code.json.gz"
    code = json.loads(gzip.decompress(code_p.read_bytes()))["addresses"] if code_p.exists() else {}
    any_paid = det["v1_paid"] | det["v2_paid"] | det["v3_paid"]
    known = any_paid | (det["contract_decision"] != "")              # a contract that is not paid keeps its kind in the register
    det["payee_address_kind"] = [payee_kind(a, code.get(a)) if pd_ else "" for a, pd_ in zip(det["payee_eth_address"], known)]
    det["payee_is_contract"] = det["payee_address_kind"].map(lambda k: k.startswith("contract") if k else None)     # empty where the kind was not read
    if ((det["group_size"] > 1) & (pend > 0)).any():
        raise ValueError("an owner of several addresses has a pre-attack burn: the Gonka address of the native part must be taken per owner")
    # move the two columns of the contract rule to the end, after the kind of the address
    det = det[[c for c in det.columns if c not in ("via_contract_wgnk", "contract_decision")] + ["contract_decision", "via_contract_wgnk"]]
    det.to_csv(reg / "register_detailed.csv", index=False)
    # v0.3 (C-21): every contract among the payees — what it is, the decision, the amount the formula gives it and where that amount goes
    notes = pd.read_csv(reg / "contract_payee_notes.csv")
    crule = pd.read_parquet(work / "model" / "parquet" / "contract_rule.parquet")
    crule = crule.set_index("contract") if len(crule) else pd.DataFrame()
    drow = det.set_index("payee_eth_address")
    crows = []
    for n_ in notes.itertuples(index=False):
        a = n_.payee_eth_address
        own = a in crule.index
        r_ = {"payee_eth_address": a, "payee_address_kind": drow.at[a, "payee_address_kind"] if a in drow.index else "", "what_it_is": n_.what_it_is,
              "published_code": n_.published_code, "decision": n_.decision, "reason": n_.reason,
              "paid_to": crule.at[a, "paid_to"] if own else a}
        for v in OPTIONS:
            for k, name in (("gnk", "wgnk_v2"), ("usdt", "usdt"), ("usdc", "usdc"), ("eth", "eth")):
                # the amount of the contract's own row by the formula; for a contract that is in the register only as a
                # beneficiary of another contract — what it receives
                r_[f"{v}_{name}"] = float(crule.at[a, f"{v}_{k}"]) if own else float(drow.at[a, f"{v}_{k}"])
        r_.update({"note": n_.note, "evidence": n_.evidence, "basis": n_.basis})
        crows.append(r_)
    pd.DataFrame(crows).sort_values(["v3_wgnk_v2", "v3_usdt"], ascending=False).to_csv(model / "critique" / "contract_payees.csv", index=False)
    paid = df[df["v1_paid"] | df["v2_paid"] | df["v3_paid"]]
    simple = paid[["payee_eth_address", "gonka_address", "gonka_address_status", "category"]].copy()
    for v, n in (("v1", 1), ("v2", 2), ("v3", 3)):
        for k, dd in (("gnk", 6), ("usdt", 6), ("usdc", 6), ("dai", 6), ("eth", 9)):
            simple[f"option{n}_{k}"] = paid[f"{v}_{k}"].round(dd)
        simple[f"option{n}_wgnk_v2"] = det.loc[paid.index, f"{v}_wgnk_v2"].round(6)
        simple[f"option{n}_gnk_native"] = det.loc[paid.index, f"{v}_gnk_native"].round(6)
    simple["payee_address_kind"] = det.loc[paid.index, "payee_address_kind"]
    simple["payee_eth_address_checksum"] = simple["payee_eth_address"].map(checksum_address)
    simple.to_csv(reg / "register.csv", index=False)
    # v0.2: one list per option — who is paid, how much and in which currency (a row = a payee address with a non-zero payout)
    lists = {}
    for v, n in (("v1", 1), ("v2", 2), ("v3", 3)):
        x = det[det[f"{v}_paid"]].sort_values([f"{v}_value_usd", "payee_eth_address"], ascending=[False, True]).reset_index(drop=True)
        # the address every amount of the row goes to is the payee's Ethereum address; only gnk_native goes to a Gonka address
        o = pd.DataFrame({"rank": x.index + 1, "payee_eth_address": x["payee_eth_address"], "payee_eth_address_checksum": x["payee_eth_address_checksum"],
                          "payee_address_kind": x["payee_address_kind"], "category": x["category"],
                          "wgnk_v2": x[f"{v}_wgnk_v2"], "usdt": x[f"{v}_usdt"], "usdc": x[f"{v}_usdc"], "eth": x[f"{v}_eth"],
                          "gnk_native": x[f"{v}_gnk_native"], "gnk_native_gonka_address": x["gnk_native_gonka_address"].where(x[f"{v}_gnk_native"] > 0, None),
                          "wgnk_v2_units": x[f"{v}_wgnk_v2_units"], "usdt_units": x[f"{v}_usdt_units"], "usdc_units": x[f"{v}_usdc_units"], "eth_wei": x[f"{v}_eth_wei"],
                          "gnk_native_ngonka": x[f"{v}_gnk_native_ngonka"], "value_usd": x[f"{v}_value_usd"]})
        if float(x[f"{v}_dai"].abs().sum()) > 0:                      # no DAI payouts in v0.2; the column appears only if there are any
            o.insert(o.columns.get_loc("eth"), "dai", x[f"{v}_dai"])
            o.insert(o.columns.get_loc("eth_wei"), "dai_wei", x[f"{v}_dai_wei"])
        o.to_csv(reg / f"option_{n}_payouts.csv", index=False)
        lists[n] = o
    flight = pd.read_parquet(work / "model" / "parquet" / "bridge_in_flight.parquet")
    # the GNK were locked on Gonka at the attack and no WGNK existed: native GNK back to the sender; senders below the threshold are not paid
    per_sender = flight.groupby("gonka_sender")["gnk"].transform("sum")
    flight["payout_form"] = ["native GNK to the Gonka sender" if g >= 0.5 else "below the payout threshold (0.5 GNK per sender) - not paid" for g in per_sender]
    flight.to_csv(reg / "bridge_requests_in_flight.csv", index=False)
    params = [("p0_usd_per_wgnk", s["p0"]), ("p0_swaps_in_24h_before_attack", s["p0_detail"]["swaps"]), ("p0_volume_usd", s["p0_detail"]["usd"]),
              ("p0_volume_wgnk", s["p0_detail"]["wgnk"]), ("p0_published_in_v0.1_and_v0.2_two_v3_pools", s["p0_detail"]["p0_v02"]),
              ("attack_start_block_T0", s["t0_block"]), ("b0_snapshot_block", s["snap_block"]),
              ("warning_time_utc", "2026-11-19T00:24:07Z"), ("last_block_window_A_T1", s["t1_block"]), ("data_freeze_time_utc", "2026-11-23T04:30:00Z"),
              ("last_block_window_B_T2", s["t2_block"]), ("eth_usd_at_calculation", s["eth_usd_now"])]
    params += [(f"gradient_step_{i + 1}_until_unix_utc_and_k", f"{g['until_ts']} / {g['k']}") for i, g in enumerate(s["gradient"])]
    for v in OPTIONS:
        x = s["variants"][v]
        params += [(f"{v}_recipients", x["recipients"]), (f"{v}_total_gnk", x["totals"]["gnk"]), (f"{v}_total_usdt", x["totals"]["usdt"]),
                   (f"{v}_total_usdc", x["totals"]["usdc"]), (f"{v}_total_dai", x["totals"]["dai"]), (f"{v}_total_eth", x["totals"]["eth"]), (f"{v}_protocol_top_up_usd", x["cost_usd"]),
                   (f"{v}_top_up_gnk_from_pool", x["gnk_gap"]), (f"{v}_top_up_eth", x["eth_gap"]), (f"{v}_share_of_community_pool", x["cost_share_pool"])]
    form_rows = []
    for v, n in (("v1", 1), ("v2", 2), ("v3", 3)):
        x = det[det[f"{v}_paid"]]
        tw, tn = float(x[f"{v}_wgnk_v2"].sum()), float(x[f"{v}_gnk_native"].sum())
        params += [(f"{v}_total_wgnk_v2", tw), (f"{v}_total_gnk_native", tn)]
        for form, where, col, unit in (("WGNK v2", "payee's Ethereum address", f"{v}_wgnk_v2", "WGNK v2"),
                                       ("native GNK (burned before the attack, not delivered)", "Gonka address recorded by the bridge", f"{v}_gnk_native", "GNK"),
                                       ("USDT", "payee's Ethereum address", f"{v}_usdt", "USDT"), ("USDC", "payee's Ethereum address", f"{v}_usdc", "USDC"),
                                       ("ETH", "payee's Ethereum address", f"{v}_eth", "ETH")):
            form_rows.append({"option": n, "form": form, "paid_to": where, "unit": unit, "recipients": int((x[col] > 0).sum()), "total": float(x[col].sum())})
        form_rows.append({"option": n, "form": "native GNK (GNK → WGNK requests never minted)", "paid_to": "Gonka sender of the request", "unit": "GNK",
                          "recipients": int(s["bridge_in_flight"]["recipients"]), "total": float(s["bridge_in_flight"]["gnk"])})
    params.append(("in_flight_gnk_native", s["bridge_in_flight"]["gnk"]))
    for v in OPTIONS:            # v0.3: the delivery operations the protocol top-up counts, and their cost
        x = s["variants"][v]
        params += [(f"{v}_delivery_eth_transfers", x["n_eth"]), (f"{v}_delivery_stablecoin_transfers", x["n_token_transfers"]),
                   (f"{v}_delivery_wgnk_v2_transfers", x["n_wgnk_v2_transfers"]), (f"{v}_delivery_native_gnk_transfers", x["n_native_gnk_transfers"]),
                   (f"{v}_delivery_eth_to_stablecoin_swaps", x["n_swaps"]), (f"{v}_delivery_gas_eth", x["gas_eth"]), (f"{v}_delivery_gas_usd", x["gas_usd"]),
                   (f"{v}_delivery_gonka_fee_gnk", x["gonka_fee_total_gnk"])]
    forms = pd.DataFrame(form_rows)
    forms.to_csv(reg / "payout_form_summary.csv", index=False)
    pm = pd.DataFrame(params, columns=["parameter", "value"])
    pm.to_csv(reg / "parameters_and_totals.csv", index=False)
    # addresses with a computed amount below the payout threshold (0.5 GNK and 0.01 USD): not paid in any option, listed for transparency
    amt = lambda v: (det[f"{v}_gnk"] > 0) | (det[f"{v}_usdt"] > 0) | (det[f"{v}_usdc"] > 0) | (det[f"{v}_dai"] > 0) | (det[f"{v}_eth"] > 0)
    low = det[~(det["v1_paid"] | det["v2_paid"] | det["v3_paid"]) & (amt("v1") | amt("v2") | amt("v3")) & (det["category"] != "hacker")]
    low = low[["payee_eth_address", "payee_eth_address_checksum", "category", "v1_gnk", "v2_gnk", "v3_gnk", "v3_usdt", "v3_usdc", "v3_eth", "v3_value_usd"]]
    low.sort_values("v3_value_usd", ascending=False).to_csv(reg / "below_payout_threshold.csv", index=False)
    from payout_changes import changes
    ch = changes(base)
    ch.to_csv(reg / "changes_vs_v0.2.csv", index=False)
    ch01 = pd.read_csv(reg / "changes_vs_v0.1.csv")           # the comparison of v0.2 with v0.1, kept as published with v0.2
    with pd.ExcelWriter(reg / "Gonka_Compensation_Register_3_Options.xlsx") as xw:
        for n, o in lists.items():
            o.to_excel(xw, sheet_name=f"Option {n}", index=False)
        forms.to_excel(xw, sheet_name="Payout form", index=False)
        simple.to_excel(xw, sheet_name="All options", index=False)
        det.to_excel(xw, sheet_name="All addresses (detailed)", index=False)
        ch.to_excel(xw, sheet_name="Changes vs v0.2", index=False)
        ch01.to_excel(xw, sheet_name="v0.2 vs v0.1 (history)", index=False)
        flight.to_excel(xw, sheet_name="Bridge requests in flight", index=False)
        pd.read_csv(reg / "bridge_reserve_holders_gonka.csv").to_excel(xw, sheet_name="Bridge reserve (Gonka)", index=False)
        pd.read_csv(reg / "attacker_addresses.csv").to_excel(xw, sheet_name="Attacker addresses", index=False)
        pm.to_excel(xw, sheet_name="Parameters and totals", index=False)
    print(f"register rows: {len(simple)} paid of {len(det)}; option lists: {[len(o) for o in lists.values()]}; changed vs v0.2: "
          f"{ch['payee_eth_address'].nunique()} payees, {len(ch)} cells; in-flight requests: {len(flight)}; critique checks: {len(crit['checks'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
