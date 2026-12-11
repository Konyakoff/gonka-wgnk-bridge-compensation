#!/usr/bin/env python3
"""k2e: for every contract of the notes — who sent the transactions in which its WGNK moved (package tx_from where
present, otherwise k2d_tx.json read from the node), compared with owner(); what the counterparties are (code, nonce)."""
import csv, json, os, sys, time, collections
sys.dont_write_bytecode = True
from klib import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "<work-root>/02_work_v0.3"
N = TENDERLY
now = int(rpc(N, "eth_blockNumber", []), 16) - 20
notes = {r["payee_eth_address"]: r for r in csv.DictReader(open(f"{PKG}/registers/contract_payee_notes.csv"))}
ev = json.load(open(f"{HERE}/k2c_evidence.json"))["contracts"]
tx = json.load(open(f"{HERE}/k2d_tx.json"))
rows = list(csv.DictReader(open(f"{HERE}/k2_transfers.csv")))
for r in rows:
    if not r["tx_from"]:
        r["tx_from"], r["tx_to"] = tx[r["tx_hash"]]["from"], tx[r["tx_hash"]]["to"]
cache_p = f"{HERE}/k2e_addr.json"
cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
def desc(a):
    if a not in cache:
        c = rpc(N, "eth_getCode", [a, hex(now)])
        cache[a] = {"kind": kind(c), "bytes": (len(c) - 2) // 2, "nonce": int(rpc(N, "eth_getTransactionCount", [a, hex(now)]), 16)}
        json.dump(cache, open(cache_p, "w")); time.sleep(0.05)
    d = cache[a]
    return f"{d['kind']}" + (f"({d['bytes']}b)" if d["kind"] == "contract" else f"(n={d['nonce']})")
for a, n in notes.items():
    owner = ev[a].get("owner_now")
    o = [r for r in rows if r["from_addr"] == a]
    i = [r for r in rows if r["to_addr"] == a]
    print(f"\n{a} {n['decision']}/{n['reason']} | owner() {owner}")
    for lab, rs, cp in (("OUT", o, "to_addr"), ("IN ", i, "from_addr")):
        if not rs:
            print(f"   {lab}: no transfers"); continue
        snd = collections.Counter(r["tx_from"] for r in rs)
        print(f"   {lab}: {len(rs)} transfers in {len({r['tx_hash'] for r in rs})} transactions; counterparties {len({r[cp] for r in rs})}; distinct tx senders {len(snd)}; sent by owner(): {snd.get(owner, 0) if owner else '-'}")
        for s_, k in snd.most_common(8):
            print(f"        tx.from {s_} x{k} {desc(s_)}{'  <- owner()' if s_ == owner else ''}; tx.to {dict(collections.Counter(r['tx_to'] for r in rs if r['tx_from'] == s_).most_common(3))}")
        cps = collections.Counter(r[cp] for r in rs)
        print("        counterparties: " + "; ".join(f"{c_[:12]}… x{k} {desc(c_)}" for c_, k in cps.most_common(10)))
        same = sum(1 for r in rs if r["tx_from"] == r[cp])
        print(f"        transfers where the counterparty is the tx sender itself: {same}")
