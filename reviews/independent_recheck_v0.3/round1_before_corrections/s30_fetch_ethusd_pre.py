"""Сеть: курс Chainlink ETH/USD в блоках сделок v4 за сутки до T0 (для оценки пула WGNK/ETH при пересчёте p0) + текущая цена газа."""
import json, csv
from lib_rpc import rpc
CL = "0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419"
ts = json.load(open("s17_pre_block_ts.json"))
out = {}
for b in sorted(int(x) for x in ts):
    r = rpc("eth_call", [{"to": CL, "data": "0xfeaf968c"}, hex(b)], urls=["https://eth.drpc.org", "https://ethereum-rpc.publicnode.com", "https://rpc.mevblocker.io"])
    out[b] = int(r[2 + 64: 2 + 128], 16) / 1e8
json.dump(out, open("s30_ethusd_pre.json", "w"))
print(len(out), min(out.values()), max(out.values()))
g = rpc("eth_gasPrice", [], cache=False); bn = rpc("eth_blockNumber", [], cache=False)
json.dump({"block": int(bn, 16), "gas_price_gwei": int(g, 16) / 1e9}, open("s30_gas_now.json", "w"))
print("gas now:", int(g, 16) / 1e9, "gwei at block", int(bn, 16))
