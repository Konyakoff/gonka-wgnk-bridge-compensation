import pandas as pd
W = "/v3/01_external_review/independent_review/work_base"
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 60)
pos = pd.read_parquet(f"{W}/model/parquet/lp_positions.parquet")
x = pos[pos.pos.str.startswith("v4own") | pos.pos.str.startswith("own:") | pos.pos.str.startswith("npm?")]
print("positions held directly (not via NFT manager):", x.pos.nunique())
print(x.groupby(["owner", "version", "state"]).agg(n=("pos", "nunique"), wgnk=("wgnk", "sum"), usd=("money_usd", "sum")).round(4).to_string())
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet").set_index("entity")
for a in x.owner.unique():
    if a in pt.index:
        print(a, pt.at[a, "category"], {c: round(float(pt.at[a, c]), 4) for c in ("honest_wgnk", "net_a_usd", "net_b_usd", "v1_pay_gnk", "v1_money_usd", "v3_money_usd")})
print(pos[pos.pos.str.startswith("npm?")].to_string())
