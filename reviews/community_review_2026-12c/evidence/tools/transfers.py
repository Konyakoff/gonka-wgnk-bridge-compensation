#!/usr/bin/env python3
"""Шаг 2 (без сети): история переводов WGNK каждого контракта по данным пакета (data/raw/eth/wgnk_transfers.parquet).

Для каждого контракта: переводы в контракт и из него до снимка и после, остаток на снимке (сверяется с моделью),
получатели исходящих переводов, отправители входящих, список транзакций с исходящими переводами (их потом читает
collect_txs.py: кто отправил транзакцию и какой вызов вывел токен).
Результат: 01_raw/eth/transfers/<адрес>.json и сводка 01_raw/eth/transfers_summary.csv.
"""
from __future__ import annotations

import csv
import sys
from collections import Counter

sys.dont_write_bytecode = True
import pandas as pd                                                              # noqa: E402

from lib import FREEZE, RAW, REPO, ROOT, SNAP, save                               # noqa: E402


def main() -> int:
    t = pd.read_parquet(REPO / "data" / "raw" / "eth" / "wgnk_transfers.parquet")
    t["v"] = t["value_raw"].astype(object).map(int)
    notes = list(csv.DictReader(open(ROOT / "00_inputs" / "v0.3_c9a0b34" / "contract_payee_notes.csv")))
    payees = {r["payee_eth_address"].lower(): r for r in csv.DictReader(open(ROOT / "00_inputs" / "v0.3_c9a0b34" / "contract_payees.csv"))}
    rows = []
    for r in notes:
        a = r["payee_eth_address"].lower()
        i, o = t[t.to_addr == a], t[t.from_addr == a]
        bal_snap = int(i[i.block_number <= SNAP].v.sum()) - int(o[o.block_number <= SNAP].v.sum())
        bal_end = int(i.v.sum()) - int(o.v.sum())

        def side(df, col):
            return [{"address": k, "transfers": int(n), "units": str(int(df[df[col] == k].v.sum())),
                     "before_snapshot": int((df[df[col] == k].block_number <= SNAP).sum())} for k, n in Counter(df[col]).most_common(40)]
        out_txs = [{"tx": h, "block": int(b), "to": to, "units": str(v), "before_snapshot": bool(b <= SNAP)}
                   for h, b, to, v in zip(o.tx_hash, o.block_number, o.to_addr, o.v)]
        in_txs = [{"tx": h, "block": int(b), "from": f, "units": str(v), "before_snapshot": bool(b <= SNAP)}
                  for h, b, f, v in zip(i.tx_hash, i.block_number, i.from_addr, i.v)]
        # транзакции, где контракт и получил, и отдал WGNK (проход насквозь), и чистый приток за транзакцию
        net_by_tx = Counter()
        for x in in_txs:
            net_by_tx[x["tx"]] += int(x["units"])
        for x in out_txs:
            net_by_tx[x["tx"]] -= int(x["units"])
        kept = [{"tx": h, "net_units": str(n)} for h, n in net_by_tx.items() if n != 0]
        rec = {"address": a, "first_block": int(min(list(i.block_number) + list(o.block_number))) if len(i) + len(o) else None,
               "in": {"transfers": len(i), "before_snapshot": int((i.block_number <= SNAP).sum()), "senders": side(i, "from_addr")},
               "out": {"transfers": len(o), "before_snapshot": int((o.block_number <= SNAP).sum()), "recipients": side(o, "to_addr")},
               "balance_units": {"snapshot_from_transfers": str(bal_snap), "data_freeze_from_transfers": str(bal_end)},
               "model_wgnk_v2_option1": payees.get(a, {}).get("v1_wgnk_v2"),
               "transactions_with_net_change": kept, "out_transfers": out_txs, "in_transfers": in_txs,
               "data_through_block": FREEZE}
        save(f"eth/transfers/{a}.json", rec)
        rows.append({"address": a, "decision_v0.3": r["decision"], "reason_v0.3": r["reason"], "in": len(i), "in_before": rec["in"]["before_snapshot"],
                     "out": len(o), "out_before": rec["out"]["before_snapshot"], "senders": i.from_addr.nunique(), "recipients": o.to_addr.nunique(),
                     "balance_snapshot": bal_snap / 1e9, "balance_freeze": bal_end / 1e9, "model_v1_wgnk_v2": payees.get(a, {}).get("v1_wgnk_v2"),
                     "txs_with_net_change": len(kept)})
    with open(RAW / "eth" / "transfers_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(pd.DataFrame(rows).drop(columns=["reason_v0.3"]).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
