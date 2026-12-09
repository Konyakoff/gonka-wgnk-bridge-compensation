import pandas as pd, json, numpy as np
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 14); pd.set_option("display.max_rows", 800)
t = pd.read_csv("/out/cross_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
t["v3"] = t.address.map(reg.v3_value_usd).round(1); t["cat"] = t.address.map(reg.category)
t["a"] = t.address.str[:10]; t["h"] = t.tx.str[:12]; t["via_"] = t.via.fillna("").str[:8]
cols = ["h","block","win","a","d_wgnk","model_usd","own_usd","pool_usd","pool_w","n_legs","n_movers","via_","pool_flag","ratio","gap_usd","v3","cat"]
m = t[t.model_usd.abs() >= 0.01]
big = m[(m.n_legs > 0) & ((m.ratio > 1.05) | (m.ratio < 0.95)) & (m.gap_usd.abs() > 0.5)].sort_values("gap_usd", key=abs, ascending=False)
with open("/out/cross_big.txt", "w") as f:
    f.write(big[cols].round(3).to_string())
print(len(big))
# per address summary of gaps
s = big.groupby("address").agg(n=("tx","count"), gap=("gap_usd","sum"), absgap=("gap_usd", lambda x: x.abs().sum()), v3=("v3","first"), cat=("cat","first")).sort_values("absgap", ascending=False)
pd.set_option("display.max_colwidth", 46)
print(s.head(60).to_string())
