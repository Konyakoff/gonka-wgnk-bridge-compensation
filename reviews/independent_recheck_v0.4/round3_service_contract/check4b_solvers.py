#!/usr/bin/env python3
"""C-27 re-check, step 4b: the caller of settle() in each transaction is the `solver` of the Settlement event (msg.sender of the settlement
contract), not necessarily the sender of the transaction. Was each of them on the allow-list at the block of its transaction?
Uses the receipts cached by check4_chain_history.py; one isSolver call per (solver, block)."""
import csv, json
from collections import Counter, defaultdict
from rpc import call, sel, pad, topic
SNAP = 26443612
C = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"
NODE = "https://rpc.mevblocker.io"
AUTH = "0x2c4c28ddbdac9c5e7055b4c863b72ea0149d8afe"
T_SETTLEMENT = topic("Settlement(address)")
cache = json.load(open("chain_cache.json"))
rows = list(csv.DictReader(open("out4_trades.csv")))
res = []
for r in rows:
    rc = cache["rc_" + r["tx"]]
    tx = cache["tx_" + r["tx"]]
    solver = ["0x" + l["topics"][1][-40:] for l in rc["logs"] if l["address"] == C and l["topics"][0] == T_SETTLEMENT]
    assert len(solver) == 1
    s, b = solver[0], int(r["block"])
    key = f"isSolverAt_{s}_{b}"
    if key not in cache:
        cache[key] = call(AUTH, sel("isSolver(address)") + pad(s), b, NODE)[0]
        json.dump(cache, open("chain_cache.json", "w"))
    res.append(dict(tx=r["tx"], block=b, tx_sender=tx["from"].lower(), tx_to=(tx["to"] or "").lower(), solver=s, is_solver=bool(int(cache[key], 16)), direct=tx["from"].lower() == s))
pre = [x for x in res if x["block"] <= SNAP]
print("pre-snapshot transactions:", len(pre), "| Settlement.solver was on the allow-list at the block of the transaction:", sum(x["is_solver"] for x in pre),
      "| solver == transaction sender (direct call):", sum(x["direct"] for x in pre), "| solver is another address (a contract called by the sender, or the sender's own delegated address):", sum(not x["direct"] for x in pre))
print("distinct solvers (callers of settle):", len({x["solver"] for x in pre}), "| distinct transaction senders:", len({x["tx_sender"] for x in pre}))
for s, n in Counter(x["solver"] for x in pre).most_common():
    print("   solver", s, n, "tx")
print("post-snapshot transactions that drew from the balance:")
for x in res:
    if x["block"] > SNAP:
        print("   ", x["tx"], "block", x["block"], "solver", x["solver"], "on the allow-list:", x["is_solver"])
