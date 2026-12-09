#!/usr/bin/env python3
"""Every payout that differs between the published v0.1 register and this version, with the reason.

    python tools/payout_changes.py --baseline PATH_TO_v0.1_CHECKOUT [--out registers/changes_vs_v0.1.csv]

Reads `registers/register_detailed.csv` of both versions and `registers/change_reasons.csv` (address → thesis, corrections,
reason; kept by hand). Fails if a changed payee has no reason or a listed payee did not change: no unexplained change.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
PAY = ("gnk", "usdt", "usdc", "dai", "eth")
OPTIONS = ("v1", "v2", "v3")


def changes(baseline: Path, repo: Path = REPO) -> pd.DataFrame:
    old = pd.read_csv(baseline / "registers" / "register_detailed.csv").set_index("payee_eth_address")
    new = pd.read_csv(repo / "registers" / "register_detailed.csv").set_index("payee_eth_address")
    why = pd.read_csv(repo / "registers" / "change_reasons.csv").set_index("address")
    rows = []
    for a in sorted(set(old.index) | set(new.index)):
        for v in OPTIONS:
            for k in PAY:
                was = float(old.at[a, f"{v}_{k}"]) if a in old.index else 0.0
                now = float(new.at[a, f"{v}_{k}"]) if a in new.index else 0.0
                if abs(was - now) > 1e-9:
                    rows.append({"payee_eth_address": a, "option": int(v[1]), "currency": k.upper(), "v0.1": was, "v0.2": now, "change": now - was})
    d = pd.DataFrame(rows)
    missing = sorted(set(d["payee_eth_address"]) - set(why.index))
    stale = sorted(set(why.index) - set(d["payee_eth_address"]))
    if missing or stale:
        raise SystemExit(f"UNEXPLAINED changed payees: {missing}\nlisted in change_reasons.csv but unchanged: {stale}")
    for c in ("thesis", "corrections", "reason"):
        d[c] = d["payee_eth_address"].map(why[c])
    return d.sort_values(["thesis", "payee_eth_address", "option", "currency"]).reset_index(drop=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True, help="checkout of the published v0.1 (tag v0.1-draft)")
    ap.add_argument("--out", default=str(REPO / "registers" / "changes_vs_v0.1.csv"))
    args = ap.parse_args()
    d = changes(Path(args.baseline))
    d.to_csv(args.out, index=False)
    print(f"changed payees: {d['payee_eth_address'].nunique()}; changed cells: {len(d)}; by thesis: {d.groupby('thesis')['payee_eth_address'].nunique().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
