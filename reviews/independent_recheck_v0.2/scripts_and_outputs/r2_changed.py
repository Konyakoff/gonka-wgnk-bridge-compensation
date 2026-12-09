import pandas as pd, json
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 44); pd.set_option("display.max_rows", 900)
o = pd.read_csv("/out/r2_scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address"); regb = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address")
plain = o[o.via.isna() & (~o.pool_flag)]
print(plain[plain.model_tok != plain.own_tok][["tx","address","d_wgnk","model_tok","own_tok","cand_tok","excl","replaced"]].to_string())
ch = o[o.model_tok != o.cand_tok].copy()
ch["delta"] = ch.model_usd - ch.cand_usd; ch["h"] = ch.tx.str[:12]; ch["a"] = ch.address.str[:10]; ch["via_"] = ch.via.fillna("").str[:8]; ch["cvia"] = ch.cand_via.fillna("").str[:8]
ch["v3"] = ch.address.map(reg.v3_value_usd).round(2)
ch["pleg"] = ch.apply(lambda r: r.buy_usd if r.d_wgnk > 0 else r.sell_usd, axis=1).round(3); ch["plw"] = ch.apply(lambda r: r.buy_w if r.d_wgnk > 0 else r.sell_w, axis=1).round(1)
cols = ["h","block","win","a","d_wgnk","cand_usd","model_usd","delta","own_usd","model_tok","via_","cvia","how","replaced","pleg","plw","n_rows","v3","excl"]
print("how/replaced counts:", ch.how.value_counts(dropna=False).to_dict(), ch.replaced.value_counts(dropna=False).to_dict())
with open("/out/r2_changed_rows.txt", "w") as f: f.write(ch.sort_values(["a","block"])[cols].round(4).to_string())
print(len(ch), "rows, addresses", ch.address.nunique(), "sum |delta|", ch.delta.abs().sum())
s = ch.groupby("address").agg(n=("tx","count"), delta=("delta","sum"), absd=("delta", lambda x: x.abs().sum()), v3=("v3","first")).sort_values("absd", ascending=False)
s["cat"] = s.index.map(reg.category)
print(s.round(3).to_string())
