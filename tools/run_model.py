#!/usr/bin/env python3
"""Recompute the model from data/raw of this working copy and diff the payouts against the previous published register (v0.2).

    python tools/run_model.py --work DIR [--baseline ../00_baseline_v0.2] [--out diff.csv]

No network. Writes DIR/model/... (as verify/run.py does) and prints every payee whose payout changed in any option/currency.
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

from gonka_research import comp_variants, exploit_model  # noqa: E402
from gonka_research.lite import Paths  # noqa: E402

PAY = ("gnk", "usdt", "usdc", "dai", "eth")
OPTIONS = ("v1", "v2", "v3")


def materialise(work: Path) -> int:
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


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--baseline", default=str(REPO.parent / "00_baseline_v0.2"))
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    work = Path(args.work)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    materialise(work)
    paths = Paths(work)
    exploit_model.build(paths)
    summary = comp_variants.compute(paths)
    mine = pd.read_parquet(work / "model" / "parquet" / "payees.parquet").set_index("entity")
    det = pd.read_csv(Path(args.baseline) / "registers" / "register_detailed.csv").set_index("payee_eth_address")
    rows = []
    for a in sorted(set(mine.index) | set(det.index)):
        for v in OPTIONS:
            for k in PAY:
                was = float(det.at[a, f"{v}_{k}"]) if a in det.index else 0.0
                now = float(mine.at[a, f"{v}_pay_{k}"]) if a in mine.index else 0.0
                if abs(was - now) > 1e-9:
                    rows.append({"address": a, "option": v, "currency": k, "was": was, "now": now, "delta": now - was,
                                 "in_baseline": a in det.index, "in_new": a in mine.index})
    d = pd.DataFrame(rows, columns=["address", "option", "currency", "was", "now", "delta", "in_baseline", "in_new"])
    if args.out:
        d.to_csv(args.out, index=False)
    print(f"addresses: baseline {len(det)}, now {len(mine)}; changed payees: {d['address'].nunique()}; changed cells: {len(d)}")
    for v in OPTIONS:
        x = summary["variants"][v]
        print(f"  option {v[1]}: {x['recipients']} recipients, GNK {x['totals']['gnk']:,.6f}, USDT {x['totals']['usdt']:,.6f}, USDC {x['totals']['usdc']:,.6f}, "
              f"DAI {x['totals']['dai']:,.6f}, ETH {x['totals']['eth']:,.9f}, top-up {x['cost_usd']:,.2f}")
    if len(d):
        p = d.pivot_table(index="address", columns=["option", "currency"], values="delta", aggfunc="sum").fillna(0)
        with pd.option_context("display.width", 300, "display.max_columns", 30, "display.max_rows", 200):
            print(p.round(9).to_string())
    json.dump({"checks": summary["checks"]}, open(work / "comp_checks.json", "w"), default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
