#!/usr/bin/env python3
"""Шаг 3в (сеть): отправители ВСЕХ транзакций, в которых контракт отдавал WGNK (для 17 контрактов без выплаты в v0.3).
Результат: 01_raw/eth/senders/<адрес>.json — число транзакций и ключей до снимка и после."""
import csv, sys
from collections import Counter
sys.dont_write_bytecode = True
from lib import ROOT, load, rpc, save                                              # noqa: E402

for r in csv.DictReader(open(ROOT / "00_inputs" / "v0.3_c9a0b34" / "contract_payee_notes.csv")):
    a = r["payee_eth_address"].lower()
    if r["decision"] != "not_paid" or load(f"eth/senders/{a}.json"):
        continue
    tr = load(f"eth/transfers/{a}.json")
    seen, rows = {}, []
    for x in tr["out_transfers"]:
        if x["tx"] not in seen:
            t = rpc("eth", "eth_getTransactionByHash", [x["tx"]])
            seen[x["tx"]] = {"tx": x["tx"], "block": x["block"], "before_snapshot": x["before_snapshot"], "from": t["from"].lower(), "to": (t.get("to") or "").lower(),
                             "direct_call_to_contract": (t.get("to") or "").lower() == a}
    rows = list(seen.values())
    b = [x for x in rows if x["before_snapshot"]]
    rec = {"address": a, "out_transactions": len(rows), "out_transactions_before_snapshot": len(b),
           "senders_before_snapshot": Counter(x["from"] for x in b).most_common(), "senders_all": Counter(x["from"] for x in rows).most_common(),
           "direct_calls_before_snapshot": sum(x["direct_call_to_contract"] for x in b), "transactions": rows}
    save(f"eth/senders/{a}.json", rec)
    print(a, "out tx", len(rows), "до снимка", len(b), "| ключей до снимка", len(rec["senders_before_snapshot"]), "| прямых вызовов", rec["direct_calls_before_snapshot"],
          "|", [(s[:10], n) for s, n in rec["senders_before_snapshot"][:4]], flush=True)
