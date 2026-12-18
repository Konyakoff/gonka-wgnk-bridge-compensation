#!/usr/bin/env python3
"""Recompute the compensation register from the raw data in this repository and compare it with the published one.

    pip install -r verify/requirements.txt
    python verify/run.py [--work DIR] [--keep]

No network access and no API keys are needed. Steps:
  1. copy data/raw into a working directory (decompressing *.json.gz);
  2. run the model (code/gonka_research/exploit_model.py) and the three options (comp_variants.py);
  3. compare every payee address and every option with registers/register_detailed.csv and registers/register.csv,
     the totals with model/summary_three_options.json, and the self-audit figures with model/critique.json.
Before step 2 the raw data is checked for completeness; since v0.3 this includes: every transaction with a Swap or
ModifyLiquidity event of a Uniswap v4 pool that holds WGNK is in the data set (data/raw/eth/v4_swap_events.json.gz); the
pre-hack price p0 is recomputed by the model from the raw trades and its Uniswap v3 part equals the value recorded when the
data was collected; no liquidity operation leaves the money of its sender or of the receiver of the position unattributed.
Exit code 0 means no differences beyond rounding (1e-6).
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "code"))

from gonka_research import comp_variants, critique, exploit_model  # noqa: E402
from gonka_research.lite import Paths  # noqa: E402

TOL = 1e-6
PAY = ("gnk", "usdt", "usdc", "dai", "eth")
OPTIONS = ("v1", "v2", "v3")


def materialise(work: Path) -> int:
    """data/raw → <work>/raw in the layout the model reads; *.json.gz are decompressed."""
    n = 0
    for src in sorted((REPO / "data" / "raw").rglob("*")):
        if src.is_dir() or src.name == "README.md":
            continue
        dst = work / "raw" / src.relative_to(REPO / "data" / "raw")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.name.endswith(".json.gz"):
            dst.with_name(src.name[:-3]).write_bytes(gzip.decompress(src.read_bytes()))
        else:
            shutil.copy2(src, dst)
        n += 1
    # v0.3 (C-21): the decisions on contracts among the payees are kept by hand in registers/ and are an input of the calculation
    for name in ("contract_payee_notes.csv", "contract_beneficiaries.csv"):
        if (REPO / "registers" / name).exists():
            (work / "raw" / "decisions").mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / "registers" / name, work / "raw" / "decisions" / name)
    return n


def numeric_diffs(a, b, path: str = "") -> list[str]:
    """Leaves of two JSON-like structures that differ by more than the tolerance."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(f"{path}/{k}: present on one side only")
            else:
                out += numeric_diffs(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: list length {len(a)} vs {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out += numeric_diffs(x, y, f"{path}[{i}]")
    elif isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        if a != b:
            out.append(f"{path}: {a!r} vs {b!r}")
    else:
        if abs(float(a) - float(b)) > TOL * max(1.0, abs(float(a)), abs(float(b))):
            out.append(f"{path}: {a} vs {b}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", help="working directory (default: a temporary one)")
    ap.add_argument("--keep", action="store_true", help="keep the working directory")
    args = ap.parse_args()
    work = Path(args.work) if args.work else Path(tempfile.mkdtemp(prefix="wgnk-verify-"))
    work.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []

    print(f"[1/5] raw data → {work} ({materialise(work)} files)")
    paths = Paths(work)
    # v0.2: completeness of the raw data the corrections depend on
    raw_eth = work / "raw" / "eth"
    rcs = json.loads((raw_eth / "post_receipts.json").read_text())
    ints = json.loads((raw_eth / "post_internal.json").read_text())
    txs_ = json.loads((raw_eth / "post_txs.json").read_text())
    if any(h not in ints for h in rcs):
        problems.append(f"internal ETH transfers are missing for {sum(1 for h in rcs if h not in ints)} of {len(rcs)} transactions")
    miners = json.loads((raw_eth / "block_miner.json").read_text()) if (raw_eth / "block_miner.json").exists() else {}
    blocks = {str(int(t["blockNumber"], 16) if isinstance(t["blockNumber"], str) else int(t["blockNumber"])) for t in txs_.values()}
    if blocks - set(miners):
        problems.append(f"block fee recipients are missing for {len(blocks - set(miners))} of {len(blocks)} blocks")
    rid_p = work / "raw" / "gonka" / "bridge_request_ids.json"
    rq_ = pd.read_parquet(work / "raw" / "db" / "bridge_requests_status.parquet")
    rids = json.loads(rid_p.read_text()) if rid_p.exists() else {}
    no_id = [h for h in rq_.loc[rq_["success"], "tx_hash"] if not (rids.get(str(h).lower()) or {}).get("request_id")]
    if no_id:
        problems.append(f"bridge request ids are missing for {len(no_id)} successful GNK → WGNK requests")
    mint_p = raw_eth / "wgnk_mint_events.json"
    be_ = pd.read_parquet(work / "raw" / "db" / "bridge_events.parquet")
    db_mints = set(be_.loc[be_["kind"] == "mint", "request_id"].dropna().str.lower())
    all_mints = {x["topics"][2].lower() for x in json.loads(mint_p.read_text())["logs"]} if mint_p.exists() else set()
    if not all_mints or db_mints - all_mints:
        problems.append("the complete list of WGNK mint events is missing or does not cover the mints of the database table")
    print(f"      WGNK mint events: {len(all_mints)} in the complete list, {len(db_mints)} in the database table")
    # v0.3: the transaction set must contain every Uniswap v4 transaction that touches a pool with WGNK, whether WGNK moved or not
    ev_p = raw_eth / "v4_swap_events.json"
    if not ev_p.exists():
        problems.append("the reference list of Uniswap v4 events (data/raw/eth/v4_swap_events.json.gz) is missing")
    else:
        ev = json.loads(ev_p.read_text())
        pool_ids = {p["pool_id"] for p in ev["pools_initialize"]}
        ref = {(r["tx_hash"], r["log_index"]) for r in ev["swap"]}
        need = {h for h, _ in ref} | set(ev["modify_liquidity_txs"]) | {r["tx_hash"] for r in ev["donate"]}
        mods = pd.read_parquet(raw_eth / "v4_modify.parquet")
        need |= set(mods.loc[mods["block_number"] >= exploit_model.KEY_BLOCK, "tx_hash"].str.lower())
        if need - set(rcs):
            problems.append(f"{len(need - set(rcs))} transactions with a Uniswap v4 Swap or ModifyLiquidity event of a WGNK pool are missing from the data set")
        got_sw = {(h, int(lg["logIndex"], 16)) for h, rc in rcs.items() for lg in rc["logs"]
                  if lg["address"] == exploit_model.POOL_MANAGER and lg["topics"] and lg["topics"][0] == ev["topics"]["swap"] and lg["topics"][1] in pool_ids}
        if got_sw != ref:
            problems.append(f"Uniswap v4 swap events of WGNK pools: {len(ref - got_sw)} of the reference list are not in the receipts, {len(got_sw - ref)} in the receipts are not in the list")
        if pool_ids != {p["pool_id"] for p in json.loads((raw_eth / "v4_extra.json").read_text())["pools"]}:
            problems.append("the list of Uniswap v4 pools with WGNK differs between v4_swap_events and v4_extra")
        print(f"      Uniswap v4 pools with WGNK: {len(pool_ids)}; swap events {len(ref)} in {len({h for h, _ in ref})} transactions, all in the data set: {not (need - set(rcs))}")
    # v0.4 (C-31): window B ends at block 26,476,573; every data kind the model reads up to that block must reach it
    from gonka_research.exploit_const import WINDOW_B_END_BLOCK, WINDOW_B_END_TS
    meta0 = json.loads((work / "raw" / "meta.json").read_text())
    tr_ = pd.read_parquet(raw_eth / "wgnk_transfers.parquet")
    reserves_ = json.loads((raw_eth / "forensics.json").read_text())["reserves"]
    last_tx = max(int(t["blockNumber"], 16) if isinstance(t["blockNumber"], str) else int(t["blockNumber"]) for t in txs_.values())
    end_ok = (int(meta0["s_end_block"]) == WINDOW_B_END_BLOCK and int(meta0.get("window_b_end_ts") or 0) == WINDOW_B_END_TS and str(WINDOW_B_END_BLOCK) in reserves_
              and int(tr_["block_number"].max()) <= WINDOW_B_END_BLOCK and last_tx <= WINDOW_B_END_BLOCK
              and (not ev_p.exists() or json.loads(ev_p.read_text())["blocks"][1] == WINDOW_B_END_BLOCK))
    if not end_ok:
        problems.append(f"the data set does not end at the last block of window B ({WINDOW_B_END_BLOCK}): meta.json {meta0['s_end_block']}, last transaction block {last_tx}")
    print(f"      data set ends at block {meta0['s_end_block']:,} (end of window B); last WGNK transfer in block {int(tr_['block_number'].max()):,}, last transaction in block {last_tx:,}")
    print(f"      raw data complete: internal ETH transfers {len(ints)}/{len(rcs)}, fee recipients {len(blocks & set(miners))}/{len(blocks)} blocks, "
          f"bridge request ids {int(rq_['success'].sum()) - len(no_id)}/{int(rq_['success'].sum())}")
    print("[2/5] model: balances, transactions, liquidity positions, owners …")
    exploit_model.build(paths)
    print("[3/5] three options …")
    summary = comp_variants.compute(paths)
    # v0.3 (C-21): contracts among the payees. The decisions are kept by hand (registers/contract_payee_notes.csv); here: the
    # rule only moves or withholds amounts — what the formula gave the contracts equals what is paid on plus what is not paid
    cr = summary.get("contract_rule") or {}
    if not cr.get("contracts") or cr.get("conservation_max_diff", 1.0) > 1e-6:
        problems.append(f"the contract rule does not conserve the amounts: {cr.get('conservation_max_diff')}")
    else:
        print(f"      contracts among the payees: {cr['contracts']} with a decision — " + ", ".join(f"{k} {v['contracts']}" for k, v in sorted(cr["by_decision"].items())))
    # v0.3: the pre-hack price is computed by the model from the raw trades. Its Uniswap v3 part must equal the value recorded
    # by the collector (the price of v0.1 and v0.2); every swap in an ETH pool must carry the ETH price of its block.
    meta_, p0d = json.loads((work / "raw" / "meta.json").read_text()), summary["p0_detail"]
    if abs(p0d["v3"]["vwap"] - meta_["p0_vwap24h"]) > 1e-12 or p0d["v3"]["swaps"] != meta_["p0_swaps"]:
        problems.append(f"pre-hack price: the Uniswap v3 part {p0d['v3']['vwap']} ({p0d['v3']['swaps']} swaps) differs from meta.json {meta_['p0_vwap24h']} ({meta_['p0_swaps']})")
    pre = json.loads((raw_eth / "v4_swaps_before_attack.json").read_text())
    v4p = {p["pool_id"]: p for p in json.loads((raw_eth / "v4_extra.json").read_text())["pools"]}
    eth_like = ("0x0000000000000000000000000000000000000000", "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2")
    no_px = [r for r in pre["swaps"] if ({v4p[r["pool_id"]]["currency0"], v4p[r["pool_id"]]["currency1"]} & set(eth_like)) and not r.get("eth_usd")]
    if no_px or pre["pools_queried"] != len(v4p):
        problems.append(f"pre-hack price: {len(no_px)} Uniswap v4 swaps in ETH pools have no ETH price; pools queried {pre['pools_queried']} of {len(v4p)}")
    print(f"      pre-hack price p0 = {summary['p0']:.10f} from {p0d['swaps']} swaps ({p0d['v3']['swaps']} in Uniswap v3 pools, {p0d['v4']['swaps']} in Uniswap v4 pools)")

    print("[4/5] compare with the published register and summary")
    mine = pd.read_parquet(work / "model" / "parquet" / "payees.parquet").set_index("entity")
    det = pd.read_csv(REPO / "registers" / "register_detailed.csv").set_index("payee_eth_address")
    if set(mine.index) != set(det.index):
        problems.append(f"payee addresses differ: {len(set(mine.index) ^ set(det.index))} not in both")
    common = sorted(set(mine.index) & set(det.index))
    worst = 0.0
    for v in OPTIONS:
        for k in PAY:
            d = (mine.loc[common, f"{v}_pay_{k}"].astype(float) - det.loc[common, f"{v}_{k}"].astype(float)).abs()
            worst = max(worst, float(d.max()))
            bad = d[d > TOL * 10]
            if len(bad):
                problems.append(f"{v} {k}: {len(bad)} addresses differ, e.g. {bad.index[0]} by {bad.iloc[0]:.9f}")
        if int(mine[f"{v}_paid"].sum()) != int(det[f"{v}_paid"].astype(str).str.lower().eq("true").sum()):
            problems.append(f"{v}: number of recipients differs")
    simple = pd.read_csv(REPO / "registers" / "register.csv").set_index("payee_eth_address")
    paid = det[det[[f"{v}_paid" for v in OPTIONS]].astype(str).apply(lambda c: c.str.lower().eq("true")).any(axis=1)]
    if set(simple.index) != set(paid.index):
        problems.append("register.csv does not list exactly the paid rows of register_detailed.csv")
    for v, n in zip(OPTIONS, (1, 2, 3)):
        for k in PAY:
            d = (simple[f"option{n}_{k}"].astype(float) - paid.loc[simple.index, f"{v}_{k}"].astype(float)).abs()
            if float(d.max()) > 1e-5:
                problems.append(f"register.csv option{n}_{k} differs from register_detailed.csv by up to {float(d.max()):.9f}")
    # v0.2, payout form: WGNK v2 + native GNK = the GNK-equivalent total in every row; native GNK only for pre-attack burns;
    # the kind of the address is recorded for every paid payee
    for v in OPTIONS:
        units = det[f"{v}_wgnk_v2_units"].map(int) + det[f"{v}_gnk_native_ngonka"].map(int) - det[f"{v}_gnk_ngonka"].map(int)
        if int(units.abs().max()) or float((det[f"{v}_wgnk_v2"] + det[f"{v}_gnk_native"] - det[f"{v}_gnk"]).abs().max()) > 1e-9:
            problems.append(f"{v}: WGNK v2 + native GNK does not equal the GNK-equivalent total")
        if ((det[f"{v}_gnk_native"] > 0) & (det["b0_pending_burn_wgnk"] <= 0)).any():
            problems.append(f"{v}: native GNK is listed for an address with no pre-attack burn")
    code_p = raw_eth / "payee_code.json"
    code = json.loads(code_p.read_text())["addresses"] if code_p.exists() else {}
    if set(paid.index) - set(code):
        problems.append(f"the kind of the address is missing for {len(set(paid.index) - set(code))} paid payees (data/raw/eth/payee_code.json.gz)")
    published = json.loads((REPO / "model" / "summary_three_options.json").read_text())
    keys = ("recipients", "totals", "gnk_gap", "eth_gap", "cost_usd", "gas_eth", "n_eth", "n_token_transfers", "n_wgnk_v2_transfers", "n_native_gnk_transfers",
            "n_swaps", "gonka_fee_total_gnk")
    for v in OPTIONS:
        problems += numeric_diffs({k: summary["variants"][v][k] for k in keys}, {k: published["variants"][v][k] for k in keys}, f"summary/{v}")
    problems += numeric_diffs({"p0": summary["p0"], "k_pool": summary["k_pool"]}, {"p0": published["p0"], "k_pool": published["k_pool"]}, "summary")
    pm = pd.read_csv(REPO / "registers" / "parameters_and_totals.csv").set_index("parameter")["value"]
    if abs(float(pm["p0_usd_per_wgnk"]) - summary["p0"]) > 1e-12:
        problems.append("registers/parameters_and_totals.csv: p0 differs from the recomputed value")
    forms = pd.read_csv(REPO / "registers" / "payout_form_summary.csv")
    for v, n in zip(OPTIONS, (1, 2, 3)):
        f_ = forms[forms["option"] == n].set_index("form")["recipients"]
        x = summary["variants"][v]
        if int(f_["WGNK v2"]) != x["n_wgnk_v2_transfers"] or int(f_[f_.index.str.startswith("native GNK")].sum()) != x["n_native_gnk_transfers"]:
            problems.append(f"{v}: the delivery operations of the budget differ from registers/payout_form_summary.csv")
    print(f"      {len(common)} payee addresses, 3 options, 5 currencies; largest difference {worst:.2e}")
    for v in OPTIONS:
        x = summary["variants"][v]
        print(f"      option {v[1]}: {x['recipients']} recipients, {x['totals']['gnk']:,.2f} GNK, top-up {x['cost_usd']:,.0f} USD")
    checks = summary["checks"]
    for name in ("v1_gnk_formula_max_diff", "payee_split_max_diff"):
        if abs(checks[name]) > 1e-6:
            problems.append(f"model check {name} = {checks[name]}")
    for name in ("monotonic_v1_le_v2", "monotonic_v2_le_v3", "payout_monotonic_violations", "no_b_identical"):
        if checks[name]:
            problems.append(f"model check {name} = {checks[name]}")

    print("[5/5] self-audit figures (model/critique.json)")
    d = critique._load(paths)
    (work / "model" / "critique").mkdir(parents=True, exist_ok=True)
    pub = json.loads((REPO / "model" / "critique.json").read_text())["checks"]
    skipped = []
    for fn in critique.CHECKS:
        got = fn(d)
        name = got.get("id", fn.__name__)
        if name == "unattributed_money" and got["lp_sender_or_nft_recipient_without_row"]:
            problems.append(f"{got['lp_sender_or_nft_recipient_without_row']} liquidity operations leave the money of the sender or of the NFT recipient unattributed: {got['lp_cases'][:3]}")
        if name == "fixes" or name not in pub:      # compares with the pre-publication draft, which is not part of this repository
            skipped.append(name)
            continue
        diffs = numeric_diffs({k: v for k, v in got.items() if k not in ("otc_pairs",)}, {k: v for k, v in pub[name].items() if k not in ("otc_pairs",)}, f"critique/{name}")
        problems += diffs[:5]
    print(f"      {len(critique.CHECKS) - len(skipped)} checks recomputed; not recomputed here: {', '.join(skipped) or 'none'}")

    if not args.keep and not args.work:
        shutil.rmtree(work, ignore_errors=True)
    if problems:
        print(f"\nDIFFERENCES FOUND ({len(problems)}):")
        for p in problems[:40]:
            print("  -", p)
        return 1
    print("\nOK — the published register, summary and self-audit figures are reproduced from data/raw: 0 differences.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
