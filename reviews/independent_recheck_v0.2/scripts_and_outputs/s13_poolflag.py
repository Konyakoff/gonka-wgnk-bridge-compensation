import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 70); pd.set_option("display.max_rows", 500)
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
p = o[o.pool_flag].copy()
p["v3"] = p.address.map(reg.v3_value_usd).round(2)
p["share"] = (p.d_wgnk.abs() / p.pool_w).round(4)
# money that others (with WGNK same direction) have in the tx, and sum of all model money in tx on that side
tx_side = o.groupby("tx").apply(lambda g: pd.Series({"buy_usd": -g[g.d_wgnk > 0].model_usd.sum(), "sell_usd": g[g.d_wgnk < 0].model_usd.sum(), "buy_w": g[g.d_wgnk > 0].d_wgnk.sum(), "sell_w": -g[g.d_wgnk < 0].d_wgnk.sum()}))
p = p.join(tx_side, on="tx")
# stable-like untracked token flows for the address: token, amount raw
def other(h, a):
    n = D.nets(h).get(a, {})
    return json.dumps({k[:10]: v for k, v in n.items() if k.startswith("0x") and abs(v) > 0})
p["own_other_tok"] = [other(r.tx, r.address) for r in p.itertuples()]
p["h"] = p.tx.str[:14]; p["a"] = p.address.str[:10]; p["new"] = p.base_pool_flag != True
cols = ["h","block","win","a","d_wgnk","model_usd","base_usd","pool_usd","pool_w","share","legs_v","n_movers","buy_usd","sell_usd","buy_w","sell_w","v3","new","own_other_tok"]
print(p.sort_values(["a","block"])[cols].round(3).to_string())
print("sum model", p.model_usd.abs().sum(), "new", p[p.new].model_usd.abs().sum())
