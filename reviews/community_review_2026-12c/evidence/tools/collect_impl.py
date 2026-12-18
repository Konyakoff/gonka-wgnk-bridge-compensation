#!/usr/bin/env python3
"""Шаг 3б (сеть): у контрактов без опубликованного кода — куда они делегируют вызовы (реализация за нестандартным прокси).

По одной-двум транзакциям каждого контракта читается трассировка; адреса, которым контракт передаёт исполнение через
DELEGATECALL, — его реализации. Для каждой запрашивается опубликованный код (Etherscan). Результат: 01_raw/eth/impl/<адрес>.json.
"""
import csv, json, sys
sys.dont_write_bytecode = True
from lib import ROOT, etherscan, load, rpc, save                                   # noqa: E402
from collect_basics import source                                                # noqa: E402


def delegates(node, a, out):
    if (node.get("from") or "").lower() == a and node.get("type") == "DELEGATECALL":
        out.add((node.get("to") or "").lower())
    for c in node.get("calls") or []:
        delegates(c, a, out)


def main():
    notes = list(csv.DictReader(open(ROOT / "00_inputs" / "v0.3_c9a0b34" / "contract_payee_notes.csv")))
    for r in notes:
        a = r["payee_eth_address"].lower()
        b = load(f"eth/basics/{a}.json")
        if b["source"]["published"] or (b.get("implementation_source") or {}).get("published"):
            continue
        tr = load(f"eth/transfers/{a}.json")
        txs = [x["tx"] for x in (tr["out_transfers"][-2:] + tr["in_transfers"][-2:])]
        found = set()
        for h in dict.fromkeys(txs):
            t = rpc("eth", "debug_traceTransaction", [h, {"tracer": "callTracer"}], soft=True)
            if isinstance(t, dict) and "calls" in t or (isinstance(t, dict) and t.get("to")):
                delegates(t, a, found)
        rec = {"address": a, "transactions_traced": list(dict.fromkeys(txs)), "delegatecall_targets": {}}
        for d in sorted(found):
            s = source(d)
            rec["delegatecall_targets"][d] = {"published": s["published"], "name": s["name"], "code_bytes": (len(rpc("eth", "eth_getCode", [d, "latest"])) - 2) // 2}
        save(f"eth/impl/{a}.json", rec)
        print(a, b["code_bytes"]["now"], "bytes ->", rec["delegatecall_targets"] or "делегирования нет", flush=True)


if __name__ == "__main__":
    main()
