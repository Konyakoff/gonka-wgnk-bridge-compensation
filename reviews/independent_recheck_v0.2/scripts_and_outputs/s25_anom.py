import pandas as pd, json
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 50); pd.set_option("display.max_rows", 500)
o = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
o["v3"] = o.address.map(reg.v3_value_usd); o["v1"] = o.address.map(reg.v1_value_usd); o["cat"] = o.address.map(reg.category); o["honest"] = o.address.map(reg.honest_wgnk); o["grp"] = o.address.map(reg.owner_group)
gv = reg.groupby("owner_group").v3_value_usd.sum(); o["grp_v3"] = o.grp.map(gv)
n = o[~o.is_lp]
a = n[((n.d_wgnk <= -1) & (n.model_usd < -1)) | ((n.d_wgnk >= 1) & (n.model_usd > 1))].copy()
a["h"] = a.tx.str[:16]; a["a"] = a.address.str[:12]
print("wrong-sign rows (gave WGNK and paid money, or got WGNK and got money):", len(a), "paid entities:", a[a.grp_v3 > 0.01].address.nunique())
print(a[a.grp_v3 > 0.01].sort_values("model_usd", key=abs, ascending=False)[["h","block","win","a","d_wgnk","model_usd","own_usd","model_tok","via","n_legs","pool_usd","pool_w","n_movers","grp_v3","cat","honest"]].round(3).head(60).to_string())
# rows with money but no WGNK change (address is cand only via CLUSTERS or lp touch) in non-LP tx
z = n[(n.d_wgnk.abs() < 1) & (n.model_usd.abs() > 0.01)]
print("non-LP rows with money but |WGNK|<1:", len(z)); print(z[["tx","address","d_wgnk","model_usd","grp_v3","cat"]].head(20).to_string())
# LP rows summary
l = o[o.is_lp]; print("LP tx rows", len(l), "sum |usd|", l.model_usd.abs().sum(), "rows changed vs base", ((l.model_usd - l.base_usd).abs() > 0.005).sum())
