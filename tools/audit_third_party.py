#!/usr/bin/env python3
"""Audit of the "a third party paid / received" rule (v0.2, TZ-2 and TZ-3).

    python tools/audit_third_party.py --work DIR [--out-dir DIR2]      # DIR = work dir produced by tools/run_model.py

Prints and saves three tables:
  1. exclusions.csv  — every counterparty candidate the model refused to count, with the reason
                       (fee_recipient = the block's fee recipient; route_hop = a converter with split addresses; service_fee);
  2. unlisted_hops.csv — converter-like pairs still being counted (must be empty): a third party that pays in one currency
                       right after another one-sided address received the same value in another currency (or the mirror for sales);
  3. multi_party.csv — rows where more than one third party is still counted for one address (for manual review).
Exit code 1 if table 2 is not empty.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out-dir", default="")
    args = ap.parse_args()
    t = pd.read_parquet(Path(args.work) / "model" / "parquet" / "tx_deltas.parquet")
    v = t[t["via_detail"].notna()]
    excl, hops, multi = [], [], []
    for r in v.itertuples():
        d = json.loads(r.via_detail)
        side = "buy" if r.d_wgnk > 0 else "sell"
        for b, usd, cur, why in d.get("excluded") or []:
            excl.append({"tx_hash": r.tx_hash, "block": r.block, "address": r.address, "side": side, "not_counted": b, "usd": usd, "currency": cur, "reason": why})
        for P in d["used"]:
            for Q in d["opposite"]:
                if not P[2] or not Q[2] or set(P[2].split("+")) & set(Q[2].split("+")):
                    continue
                if abs(abs(Q[1]) - abs(P[1])) > max(0.01, 0.03 * abs(P[1])) or P[3] is None or Q[3] is None:
                    continue
                if (Q[3] < P[3]) if side == "buy" else (Q[3] > P[3]):
                    hops.append({"tx_hash": r.tx_hash, "address": r.address, "side": side, "counted": P[0], "usd": P[1], "currency": P[2],
                                 "sibling": Q[0], "sibling_usd": Q[1], "sibling_currency": Q[2]})
        if len(d["used"]) > 1:
            u = sorted(d["used"], key=lambda z: -abs(z[1]))
            multi.append({"tx_hash": r.tx_hash, "block": r.block, "address": r.address, "side": side, "main": u[0][0], "main_usd": u[0][1],
                          "others": ";".join(f"{z[0]}:{z[1]}:{z[2]}" for z in u[1:]), "others_usd": sum(abs(z[1]) for z in u[1:])})
    E, H, M = pd.DataFrame(excl), pd.DataFrame(hops), pd.DataFrame(multi)
    print(f"rows with a third party: {len(v)}; exclusions: {len(E)}; unlisted converter pairs: {len(H)}; rows with 2+ third parties counted: {len(M)}")
    if len(E):
        print(E.groupby("reason").agg(rows=("usd", "size"), usd=("usd", lambda s: round(float(s.abs().sum()), 2))).to_string())
    if args.out_dir:
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        E.to_csv(out / "third_party_exclusions.csv", index=False)
        H.to_csv(out / "third_party_unlisted_hops.csv", index=False)
        M.to_csv(out / "third_party_multi.csv", index=False)
    if len(H):
        print(H.to_string())
    return 1 if len(H) else 0


if __name__ == "__main__":
    sys.exit(main())
