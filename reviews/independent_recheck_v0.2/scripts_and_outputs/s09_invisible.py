import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, numpy as np
from lib import *
pd.set_option("display.width", 280); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 20); pd.set_option("display.max_rows", 800)
D = Data()
t = pd.read_csv("/out/cross_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
t["v3"] = t.address.map(reg.v3_value_usd).round(1); t["cat"] = t.address.map(reg.category); t["honest"] = t.address.map(reg.honest_wgnk).round(0)
t["grp"] = t.address.map(reg.group_size)
t["refval"] = t.d_wgnk.abs() * t.cmp_p
# tx-level features
feat = {}
for h in t.tx.unique():
    mv = D.ledger(h)
    money = any(m[1] in ("USDT","USDC","DAI","WETH","ETH") and m[4] > 0 for m in mv)
    other = any(m[1].startswith("0x") for m in mv)
    feat[h] = (money, other)
t["tx_money"] = t.tx.map(lambda h: feat[h][0]); t["tx_other"] = t.tx.map(lambda h: feat[h][1])
z = t[(t.refval >= 2) & (t.model_usd.abs() < 0.5 * t.refval) & (t.tx_money | t.tx_other | (t.n_legs > 0))].copy()
z["a"] = z.address.str[:12]; z["h"] = z.tx.str[:14]; z["via_"] = z.via.fillna("").str[:8]
print(len(z), "rows; refval sum", z.refval.sum())
cols = ["h","block","win","a","d_wgnk","model_usd","own_usd","refval","own_other","n_legs","pool_w","n_movers","via_","tx_money","tx_other","v3","honest","cat","grp"]
z.sort_values("refval", ascending=False)[cols].round(2).to_csv("/out/invisible_rows.csv", index=False)
with open("/out/invisible_rows.txt", "w") as f: f.write(z.sort_values("refval", ascending=False)[cols].round(2).to_string())
s = z.groupby("address").agg(n=("tx","count"), buy_ref=("refval", lambda x: x[z.loc[x.index,"d_wgnk"]>0].sum()), sell_ref=("refval", lambda x: x[z.loc[x.index,"d_wgnk"]<0].sum()), v3=("v3","first"), honest=("honest","first"), cat=("cat","first")).sort_values("n", ascending=False)
pd.set_option("display.max_colwidth", 46)
print(s.sort_values(["buy_ref"], ascending=False).head(40).to_string())
print(s.sort_values(["sell_ref"], ascending=False).head(40).to_string())
