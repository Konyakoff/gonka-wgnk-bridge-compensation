import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 70)
pos = pd.read_parquet(f"{W}/model/parquet/lp_positions.parquet")
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet").set_index("entity")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
A = ["0x54e40e6442d7d395d136ff34a6ea9ee788a591e6", "0x9df59ccf737746743b6a1789a954982926d7d0c1", "0xf5e560de074e3610e7daab19d9a093b9e279bc37"]
print(pos[pos.pos.isin(["v4:328189", "v4:327836"]) | pos.owner.isin(A)][["pos", "pool_id", "tick_lower", "tick_upper", "state", "liquidity", "owner", "wgnk", "money_usd", "money_token"]].to_string())
v4m = pd.read_parquet(W + "/raw/eth/v4_modify.parquet")
x = v4m[v4m.salt.map(lambda s: int(s, 16)).isin([328189, 327836])]
print(x[["pool_id", "block_number", "tx_hash", "liquidity_delta", "salt"]].assign(salt=x.salt.map(lambda s: int(s, 16)), pool_id=x.pool_id.str[:12]).to_string())
for a in A:
    if a in pt.index:
        print(a, pt.at[a, "category"], {c: round(float(pt.at[a, c]), 4) for c in ("b0_wallet", "lp_w_before", "honest_wgnk", "lp_u_before", "lp_u_t1", "lp_u_end", "net_a_usd", "net_b_usd", "k_eff", "v1_pay_gnk", "v1_money_usd", "v2_money_usd", "v3_money_usd", "v1_pay_usdt", "v3_pay_usdt")})
    g = dl[dl.address == a]
    print(g.sort_values("block")[["tx_hash", "block", "win", "d_wgnk", "d_usd", "tokens", "is_lp_tx"]].to_string())
