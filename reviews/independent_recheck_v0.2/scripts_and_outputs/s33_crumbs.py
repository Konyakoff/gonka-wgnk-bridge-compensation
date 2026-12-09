import pandas as pd, json, numpy as np
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 46); pd.set_option("display.max_rows", 400)
o = pd.read_csv("/out/scan_rows.csv"); reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
o["v3"] = o.address.map(reg.v3_value_usd)
v = o[o.via.notna() & (o.d_wgnk > 0) & (~o.is_lp)].copy()
g = v.groupby(["tx", "via"]).agg(n=("address", "count"), w=("d_wgnk", "sum"), usd=("model_usd", "sum"))
v = v.join(g, on=["tx", "via"], rsuffix="_tx")
v["share"] = v.d_wgnk / v.w
cr = v[(v.n > 1) & (v.share < 0.2)]
print("buy-side third-party txs with >1 receiver:", (g.n > 1).sum(), "| crumb rows (share<20%):", len(cr), "money attributed to crumb receivers USD:", round(-cr.model_usd.sum(), 4))
s = cr.groupby("address").agg(n=("tx", "count"), usd=("model_usd", lambda x: -x.sum()), wgnk=("d_wgnk", "sum"), v3=("v3", "first")).sort_values("usd", ascending=False)
s["cat"] = s.index.map(reg.category); s["v3_usdt"] = s.index.map(reg.v3_usdt); s["v3_usdc"] = s.index.map(reg.v3_usdc); s["v3_eth"] = s.index.map(reg.v3_eth); s["honest"] = s.index.map(reg.honest_wgnk)
print(s.round(4).to_string())
# main buyers who lost that share
mn = v[(v.n > 1) & (v.share >= 0.2)]
print("main receivers in those txs:", len(mn), "addresses", mn.address.nunique())
# sell side crumbs
vs = o[o.via.notna() & (o.d_wgnk < 0) & (~o.is_lp)].copy()
gs = vs.groupby(["tx", "via"]).agg(n=("address", "count"), w=("d_wgnk", "sum"))
print("sell-side third-party txs with >1 seller:", (gs.n > 1).sum())
# pool-flag pro-rata shortfall for buyers
p = o[o.pool_flag & (o.d_wgnk > 0) & (o.pool_w > 0)].copy()
p["short"] = p.pool_usd - p.model_usd.abs()
print("pool-leg valued buys where the buyer is credited less than the pool leg (fee in WGNK skimmed):", (p.short > 0.005).sum(), "sum USD", round(p[p.short > 0.005].short.sum(), 4))
p["a"] = p.address.str[:12]; p["h"] = p.tx.str[:14]
print(p[p.short > 0.005][["h", "a", "win", "d_wgnk", "model_usd", "pool_usd", "pool_w", "short", "v3"]].round(4).to_string())
