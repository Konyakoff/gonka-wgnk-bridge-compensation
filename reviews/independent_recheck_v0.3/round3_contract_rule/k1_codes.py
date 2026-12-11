#!/usr/bin/env python3
"""k1: which payees are contracts. Every address paid in any option before the rule (commit 801700e) + the beneficiaries.
Code at the snapshot block and at a recent block (Tenderly public gateway = main source; Blast public API = second source for both blocks), number of transactions sent at the recent block. Output: k1_codes.json, out_k1.txt."""
import csv, json, os, sys, time
sys.dont_write_bytecode = True
from klib import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "<work-root>/02_work_v0.3"
rows = list(csv.DictReader(open(f"{HERE}/before_register_detailed.csv")))
paid = [r["payee_eth_address"] for r in rows if "True" in (r["v1_paid"], r["v2_paid"], r["v3_paid"])]
bens = sorted({r["beneficiary_eth_address"] for r in csv.DictReader(open(f"{PKG}/registers/contract_beneficiaries.csv"))})
addrs = list(dict.fromkeys(paid + bens))
print("paid before the rule:", len(paid), "beneficiaries:", len(bens), "to read:", len(addrs), flush=True)
out_path = f"{HERE}/k1_codes.json"
res = json.load(open(out_path)) if os.path.exists(out_path) else {"now_block": None, "addr": {}}
if not res["now_block"]:
    res["now_block"] = int(rpc(TENDERLY, "eth_blockNumber", []), 16) - 20
now = res["now_block"]
for n, a in enumerate(addrs):
    if a in res["addr"]:
        continue
    cs = rpc(TENDERLY, "eth_getCode", [a, hex(SNAP)])
    cn = rpc(TENDERLY, "eth_getCode", [a, hex(now)])
    nn = int(rpc(TENDERLY, "eth_getTransactionCount", [a, hex(now)]), 16)
    cs2 = rpc(BLAST, "eth_getCode", [a, hex(SNAP)])
    cn2 = rpc(BLAST, "eth_getCode", [a, hex(now)])
    res["addr"][a] = {"code_snap": cs if len(cs) <= 60 else cs[:20] + "…", "len_snap": (len(cs) - 2) // 2, "kind_snap": kind(cs),
                      "code_now": cn if len(cn) <= 60 else cn[:20] + "…", "len_now": (len(cn) - 2) // 2, "kind_now": kind(cn), "nonce_now": nn,
                      "len_snap_node2": (len(cs2) - 2) // 2, "kind_snap_node2": kind(cs2), "same_snap_two_nodes": cs == cs2, "same_now_two_nodes": cn == cn2, "paid_before": a in paid}
    if n % 50 == 0:
        json.dump(res, open(out_path, "w"), indent=1)
        print(n, a, res["addr"][a]["kind_snap"], res["addr"][a]["kind_now"], flush=True)
    time.sleep(0.05)
json.dump(res, open(out_path, "w"), indent=1)
print("done", len(res["addr"]))
