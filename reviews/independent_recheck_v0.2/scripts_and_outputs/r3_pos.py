import pandas as pd
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 70)
pos = pd.read_parquet("/work/f1/model/parquet/lp_positions.parquet")
print(pos[pos.owner == "0x54e40e6442d7d395d136ff34a6ea9ee788a591e6"].T)
print(pos.money_token.value_counts(dropna=False)); print(pos[~pos.money_token.isin(["USDT","USDC","DAI","WETH","ETH"])][["owner","state","pair","wgnk","money_token","money_amount","unpriced"]].to_string())
