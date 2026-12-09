import pandas as pd, json, numpy as np
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 16); pd.set_option("display.max_rows", 800)
t = pd.read_csv("/out/cross_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
gv = reg.groupby("owner_group").v3_value_usd.sum()
t["v3"] = t.address.map(reg.owner_group).map(gv).round(1); t["cat"] = t.address.map(reg.category); t["honest"] = t.address.map(reg.honest_wgnk).round(0)
s = t[(t.n_legs == 1) & (t.n_model_rows == 1) & ((t.pool_w - t.d_wgnk.abs()).abs() <= 0.005 * t.d_wgnk.abs()) & (t.legs_nopx == 0)].copy()
s["side"] = np.where(s.d_wgnk > 0, "buy", "sell")
s["gap"] = s.model_usd.abs() - s.pool_usd; s["gap_pct"] = s.gap / s.pool_usd
s["kind"] = np.where(s.pool_flag, "pool", np.where(s.via.notna(), "via", np.where((s.model_usd - s.own_usd).abs() < 0.01, "own", "other")))
print("single-mover single-leg rows:", len(s), "| |gap|>5%:", (s.gap_pct.abs() > 0.05).sum())
print(pd.crosstab([s.side, s.kind], [np.where(s.gap_pct > 0.05, ">+5%", np.where(s.gap_pct < -0.05, "<-5%", "within"))]))
print("sum gap by class (USD):"); print(s[s.gap_pct.abs() > 0.05].groupby(["side", "kind", np.where(s[s.gap_pct.abs() > 0.05].gap > 0, "model>pool", "model<pool")]).gap.agg(["count", "sum"]).round(2))
# suspicious directions: buy & model<pool (omission), sell & model>pool (double count)
sus = s[((s.side == "buy") & (s.gap_pct < -0.05)) | ((s.side == "sell") & (s.gap_pct > 0.05))].copy()
sus["h"] = sus.tx.str[:14]; sus["a"] = sus.address.str[:12]
print("SUSPICIOUS direction rows:", len(sus)); print(sus.sort_values("gap", key=abs, ascending=False)[["h","block","win","a","side","kind","d_wgnk","model_usd","own_usd","pool_usd","gap","gap_pct","v3","cat","honest","tx_from"]].round(3).to_string())
exp = s[((s.side == "buy") & (s.gap_pct > 0.05)) | ((s.side == "sell") & (s.gap_pct < -0.05))].copy()
exp["h"] = exp.tx.str[:14]; exp["a"] = exp.address.str[:12]
print("EXPECTED direction (fees) rows:", len(exp), "sum |gap|", exp.gap.abs().sum(), " of which paid entities:", exp[exp.v3 > 0.01].gap.abs().sum())
print(exp[exp.v3 > 0.01].sort_values("gap", key=abs, ascending=False)[["h","block","win","a","side","kind","d_wgnk","model_usd","pool_usd","gap","gap_pct","v3","cat"]].round(3).head(40).to_string())
