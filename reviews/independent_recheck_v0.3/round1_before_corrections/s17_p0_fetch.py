"""Сеть: время блоков сделок v4 за сутки до T0 (для пересчёта p0 по всем пулам)."""
import csv, json
from lib_rpc import rpc
rows = [r for r in csv.DictReader(open("s13_v4_swaps_chain.csv")) if r["win"] == "pre"]
ts = {}
for b in sorted({int(r["block"]) for r in rows}):
    blk = rpc("eth_getBlockByNumber", [hex(b), False], urls=["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org"])
    ts[b] = int(blk["timestamp"], 16)
json.dump(ts, open("s17_pre_block_ts.json", "w"))
print(len(ts), min(ts.values()), max(ts.values()))
