"""Сеть: события PoolManager v4 по всем пулам с WGNK. 1) Initialize с WGNK за всё время — сверка списка пулов;
2) все события (Swap, ModifyLiquidity, Donate…) этих пулов от 24 ч до T0 до T2 (+ хвост после T2 для справки)."""
import json, gzip, sys
from lib_rpc import get_logs, h2i
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
WG = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
W32 = "0x" + WG[2:].rjust(64, "0")
INIT = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
DEPLOY, T0, T2 = 25_080_000, 26_443_607, 26_475_449
pools = []
for topics in ([INIT, None, W32], [INIT, None, None, W32]):
    for lg in get_logs(PM, topics, DEPLOY, T2 + 5000, step=200_000):
        d = lg["data"][2:]
        pools.append({"pool_id": lg["topics"][1].lower(), "block": h2i(lg["blockNumber"]), "currency0": "0x" + lg["topics"][2][-40:], "currency1": "0x" + lg["topics"][3][-40:],
                      "fee": int(d[0:64], 16), "hooks": "0x" + d[128:192][-40:], "tx": lg["transactionHash"]})
print("v4 pools with WGNK:", len(pools), "after T2:", sum(p["block"] > T2 for p in pools), "with hooks:", sum(int(p["hooks"], 16) != 0 for p in pools))
json.dump(pools, open("s04_v4_pools_chain.json", "w"), indent=1)
ids = [p["pool_id"] for p in pools]
ev = get_logs(PM, [None, ids], T0 - 7400, T2 + 5000, step=4000)
print("events:", len(ev))
from collections import Counter
print(Counter(e["topics"][0][:10] for e in ev))
with gzip.open("s04_v4_events_chain.json.gz", "wt") as f:
    json.dump(ev, f)
