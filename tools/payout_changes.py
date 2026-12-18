#!/usr/bin/env python3
"""Every payout that differs between a published version of the register and this version, with the reason.

    python tools/payout_changes.py --baseline PATH_TO_v0.3_CHECKOUT [--out registers/changes_vs_v0.3.csv]

Reads `registers/register_detailed.csv` of both versions and a table of reasons kept by hand (address → thesis, corrections,
reason). Fails if a changed payee has no reason or a listed payee did not change: no unexplained change.

Since v0.4 a payout is the amount of a row that is paid (`vN_paid`); a computed amount below the payout threshold is not a
payout and counts as zero on both sides. Up to v0.3 the amounts of the rows were compared whether paid or not; with the
single payout threshold of v0.4 a row can become paid without a change of its amount, and such a row is a changed payout.

v0.4 is compared with the published v0.3: reasons in `registers/change_reasons_v0.4.csv`, result in
`registers/changes_vs_v0.3.csv`. The earlier comparisons — v0.3 with v0.2 (`change_reasons_v0.3.csv` → `changes_vs_v0.2.csv`)
and v0.2 with v0.1 (`change_reasons.csv` → `changes_vs_v0.1.csv`) — are kept in the repository exactly as published; to
reproduce one of them, check out the tag of that version and run its own copy of this script against a checkout of the
version before it.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
PAY = ("gnk", "usdt", "usdc", "dai", "eth")
OPTIONS = ("v1", "v2", "v3")
OLD_LABEL, NEW_LABEL = "v0.3", "v0.4"
REASONS = "change_reasons_v0.4.csv"


def changes(baseline: Path, repo: Path = REPO, reasons: str = REASONS, old_label: str = OLD_LABEL, new_label: str = NEW_LABEL) -> pd.DataFrame:
    old = pd.read_csv(baseline / "registers" / "register_detailed.csv").set_index("payee_eth_address")
    new = pd.read_csv(repo / "registers" / "register_detailed.csv").set_index("payee_eth_address")
    why = pd.read_csv(repo / "registers" / reasons).set_index("address")
    rows = []
    for a in sorted(set(old.index) | set(new.index)):
        for v in OPTIONS:
            for k in PAY:
                was = float(old.at[a, f"{v}_{k}"]) if a in old.index and str(old.at[a, f"{v}_paid"]).lower() == "true" else 0.0
                now = float(new.at[a, f"{v}_{k}"]) if a in new.index and str(new.at[a, f"{v}_paid"]).lower() == "true" else 0.0
                if abs(was - now) > 1e-9:
                    rows.append({"payee_eth_address": a, "option": int(v[1]), "currency": k.upper(), old_label: was, new_label: now, "change": now - was})
    d = pd.DataFrame(rows, columns=["payee_eth_address", "option", "currency", old_label, new_label, "change"])
    missing = sorted(set(d["payee_eth_address"]) - set(why.index))
    stale = sorted(set(why.index) - set(d["payee_eth_address"]))
    if missing or stale:
        raise SystemExit(f"UNEXPLAINED changed payees: {missing}\nlisted in {reasons} but unchanged: {stale}")
    for c in ("thesis", "corrections", "reason"):
        d[c] = d["payee_eth_address"].map(why[c])
    return d.sort_values(["thesis", "payee_eth_address", "option", "currency"]).reset_index(drop=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True, help="checkout of the published v0.3 (tag v0.3-draft)")
    ap.add_argument("--out", default=str(REPO / "registers" / "changes_vs_v0.3.csv"))
    args = ap.parse_args()
    d = changes(Path(args.baseline))
    d.to_csv(args.out, index=False)
    print(f"changed payees: {d['payee_eth_address'].nunique()}; changed cells: {len(d)}; by thesis: {d.groupby('thesis')['payee_eth_address'].nunique().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
