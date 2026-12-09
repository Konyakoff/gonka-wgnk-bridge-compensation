import pandas as pd, json, numpy as np
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 14); pd.set_option("display.max_rows", 800)
t = pd.read_csv("/out/cross_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
t["v3"] = t.address.map(reg.v3_value_usd).round(1); t["cat"] = t.address.map(reg.category)
t["a"] = t.address.str[:10]; t["h"] = t.tx.str[:12]; t["via_"] = t.via.fillna("").str[:8]
cols = ["h","block","win","a","d_wgnk","model_usd","base_usd","own_usd","pool_usd","pool_w","n_legs","n_movers","via_","pool_flag","ratio","gap_usd","v3","cat"]
tight = t[(t.n_legs > 0) & ((t.pool_w - t.d_wgnk.abs()).abs() <= 0.02 * t.d_wgnk.abs())].copy()
print("tight rows", len(tight), "zero-money", (tight.model_usd.abs() < 0.01).sum())
z = tight[tight.model_usd.abs() < 0.01]
print("== tight rows with NO money attributed:"); print(z[cols].round(3).to_string())
g = tight[(tight.model_usd.abs() >= 0.01) & ((tight.ratio > 1.05) | (tight.ratio < 0.95))].sort_values("gap_usd", key=abs, ascending=False)
print("== tight rows, gap > 5%:", len(g), "sum gap", g.gap_usd.sum(), "abs", g.gap_usd.abs().sum())
print(g[cols].round(3).to_string())
