"""Позиции ликвидности в пулах v4 с токеном без цены (AURS, UDS): что было у владельцев на снимке/T1/T2 и что модель им платит."""
import sys, json
import pandas as pd
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 70)
pos = pd.read_parquet(f"{W}/model/parquet/lp_positions.parquet")
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet").set_index("entity")
x = pos[pos.money_token.isin(["AURS", "UDS"])]
t = x.pivot_table(index=["pool_id", "money_token", "pos", "owner"], columns="state", values=["wgnk", "money_amount"], aggfunc="sum").fillna(0)
t = t[(t.abs().sum(axis=1) > 1e-6)]
t.columns = [f"{a}_{b}" for a, b in t.columns]
t = t.reset_index(); t["pool_id"] = t.pool_id.str[:12]
t["v1_gnk"] = [float(pt.at[o, "v1_pay_gnk"]) if o in pt.index else None for o in t.owner]
t["v3_money"] = [float(pt.at[o, "v3_money_usd"]) if o in pt.index else None for o in t.owner]
print(t.round(4).to_string())
t.to_csv(R + "/s38_unpriced_lp.csv", index=False)
print(pos.groupby("money_token").agg(n=("pos", "nunique")).to_string())
