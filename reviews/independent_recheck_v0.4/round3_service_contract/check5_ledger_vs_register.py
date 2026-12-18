#!/usr/bin/env python3
"""C-27 re-check, step 5: every WGNK balance of the snapshot (rebuilt from the raw log) against registers/register_detailed.csv of HEAD.
Which balances are outside the register, and is anything counted twice? Run in the pandas container."""
import csv, re
from collections import defaultdict
import pandas as pd
SNAP = 26443612
U = 10 ** 9
ZERO = "0x" + "0" * 40
fmt = lambda n: ("-" if n < 0 else "") + f"{abs(n) // U}.{abs(n) % U:09d}"
df = pd.read_parquet("/v4/02_work_v0.4/data/raw/eth/wgnk_transfers.parquet")
pre = df[df.block_number <= SNAP]
bal = defaultdict(int)
for f, t, v in zip(pre.from_addr.str.lower(), pre.to_addr.str.lower(), pre.value_raw.map(int)):
    bal[f] -= v; bal[t] += v
supply = -bal.pop(ZERO)
bal = {a: b for a, b in bal.items() if b != 0}
rows = list(csv.DictReader(open("/v4/02_work_v0.4/registers/register_detailed.csv")))
reg_addr = {}
dup = 0
for r in rows:
    for a in re.split(r"[;,|\s]+", r["all_addresses"].strip()):
        if a:
            dup += a in reg_addr
            reg_addr[a.lower()] = r["payee_eth_address"]
print("supply at snapshot:", fmt(supply), "| addresses with a balance:", len(bal), "| register_detailed rows:", len(rows), "| addresses listed in all_addresses:", len(reg_addr), "| listed twice:", dup)
outside = {a: b for a, b in bal.items() if a not in reg_addr}
print("balances of the snapshot whose address is NOT in any row of register_detailed (all_addresses):", len(outside), "sum", fmt(sum(outside.values())))
for a, b in sorted(outside.items(), key=lambda kv: -kv[1]):
    print("   ", a, fmt(b))
inside = sum(b for a, b in bal.items() if a in reg_addr)
s_b0 = sum(round(float(r["b0_wallet_wgnk"]) * U) for r in rows)
s_lp = sum(float(r["lp_wgnk_before"]) for r in rows)
print("sum of ledger balances of addresses inside the register:", fmt(inside), "| sum of b0_wallet_wgnk in the register:", fmt(s_b0), "| difference:", fmt(inside - s_b0))
# per-row comparison of b0_wallet_wgnk with the ledger
by_row = defaultdict(int)
for a, b in bal.items():
    if a in reg_addr:
        by_row[reg_addr[a]] += b
bad = [(r["payee_eth_address"], r["b0_wallet_wgnk"], fmt(by_row.get(r["payee_eth_address"], 0))) for r in rows
       if abs(round(float(r["b0_wallet_wgnk"]) * U) - by_row.get(r["payee_eth_address"], 0)) > 1]
print("rows whose b0_wallet_wgnk differs from the ledger by more than 1 base unit:", len(bad))
for x in bad[:15]:
    print("   ", x)
print("sum of lp_wgnk_before in the register: %.9f" % s_lp)
print("supply - b0_wallet - lp_before - outside-the-register balances that are not pools:")
