import sys, json
sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd
from lib import *
D = Data()
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
for h, rc in D.rcs.items():
    for lg in rc["logs"]:
        if lg["topics"] and lg["topics"][0].startswith("0x8494fe594cd50870"):
            d = lg["data"][2:]
            w = ["0x" + d[i * 64 + 24:(i + 1) * 64] for i in range(len(d) // 64)]
            base, quote, creator, pool = w[0], w[1], w[2], w[3] if len(w) > 3 else None
            def info(a):
                return {k: (round(reg.loc[a, k], 4) if k != "owner_group" and k != "category" else reg.loc[a, k]) for k in ("category", "owner_group", "net_a_usd", "net_b_usd", "v3_value_usd")} if a in reg.index else None
            print(h[:14], "block", D.block(h), "factory", lg["address"], "\n  base", base, "quote", quote, "\n  creator", creator, info(creator), "\n  pool", pool, info(pool))
