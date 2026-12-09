import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, numpy as np, collections
from lib import *
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 44); pd.set_option("display.max_rows", 800)
D = Data()
BUILDERS = {"0x4838b106fce9647bdf1e7877bf73ce8b0bad5f97", "0x95222290dd7278aa3ddd389cc1e1d165cc4bafe5", "0xdafea492d9c6733ae3d56b7ed1adb60692c98bc5",
            "0x1f9090aae28b8a3dceadf281b0f12828e676c326", "0x388c818ca8b9251b393131c08a736a67ccb19297", "0xdf1fb1568b77207524d6f0cffff7a269d0aa9cc1"}
t = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
v = t[t.via.notna() & (~t.is_lp)].copy()
out = []
for h, g in v.groupby("tx"):
    b = D.block(h); miner = D.miner.get(str(b)); px = D.price(b); n = D.nets(h)
    bset = BUILDERS | {miner}
    b_in = sum(d.get("ETH", 0) + d.get("WETH", 0) for a, d in n.items() if a in bset)
    if b_in <= 1e-9: continue
    for r in g.itertuples():
        used = r.via.split(";")
        outs = {u: (n[u].get("ETH", 0) + n[u].get("WETH", 0)) for u in used}
        out.append(dict(tx=h, block=b, win=r.win, address=r.address, d_wgnk=round(r.d_wgnk, 3), model_usd=round(r.model_usd, 4), model_tok=r.model_tok, builder_in_eth=round(b_in, 9), builder_usd=round(b_in * px, 4),
                        used_eth=json.dumps({u[:10]: round(x, 9) for u, x in outs.items()}), pool_usd=round(r.pool_usd, 3), pool_w=round(r.pool_w, 2), v3=reg.v3_value_usd.get(r.address), v3_eth=reg.v3_eth.get(r.address), cat=reg.category.get(r.address)))
o = pd.DataFrame(out)
o.to_csv("/out/tips_rows.csv", index=False)
o["a"] = o.address.str[:12]; o["h"] = o.tx.str[:14]
print(o[["h","block","win","a","d_wgnk","model_usd","model_tok","builder_in_eth","builder_usd","used_eth","pool_usd","pool_w","v3","cat"]].sort_values(["a","block"]).to_string())
