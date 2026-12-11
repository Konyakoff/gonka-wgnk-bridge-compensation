#!/usr/bin/env python3
"""k2d: who initiated the WGNK transfers of the contracts (tx.from / tx.to of every transfer transaction that the package
does not carry), and what the counterparties are (code, nonce). Tenderly public gateway. Output k2d_tx.json, k2d_addr.json."""
import csv, json, os, sys, time
sys.dont_write_bytecode = True
from klib import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))
N = TENDERLY
rows = list(csv.DictReader(open(f"{HERE}/k2_transfers.csv")))
txp = f"{HERE}/k2d_tx.json"
tx = json.load(open(txp)) if os.path.exists(txp) else {}
need = list(dict.fromkeys(r["tx_hash"] for r in rows if not r["tx_from"]))
print("transfers:", len(rows), "transactions without tx_from in the package:", len(need), flush=True)
for i, h in enumerate(need):
    if h in tx:
        continue
    t = rpc(N, "eth_getTransactionByHash", [h])
    tx[h] = {"from": t["from"].lower(), "to": (t.get("to") or "").lower(), "input4": t["input"][:10], "value": int(t["value"], 16), "block": int(t["blockNumber"], 16)}
    if i % 40 == 0:
        json.dump(tx, open(txp, "w")); print(i, flush=True)
    time.sleep(0.08)
json.dump(tx, open(txp, "w"))
print("done", len(tx))
