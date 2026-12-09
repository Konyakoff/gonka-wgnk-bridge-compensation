import pandas as pd, json
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 500)
o = pd.read_csv("/out/scan_rows.csv")
ch = o[(o.model_usd - o.base_usd).abs() > 0.005].copy()
ch["delta"] = ch.model_usd - ch.base_usd
print(ch[["tx","win","address","d_wgnk","base_usd","model_usd","own_usd","delta","via","pool_flag","base_pool_flag","n_legs","pool_usd","pool_w","n_movers"]].sort_values("address").to_string())
print(ch.address.nunique(), ch.entity.nunique())
