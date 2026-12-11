import pandas as pd, json
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 80)
W = "/v3/01_external_review/independent_review/work_base"
B = "/v3/00_baseline_v0.2"
A_, B_ = "0xf91395985887892886c2b7c23ebeec71a8e58ca0", "0x24cbf0feb93c200487f5ee4bb27495000145c4b5"
d = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
print(d[d.address.isin([A_, B_])][["tx_hash", "block", "address", "d_wgnk", "d_usd", "tokens", "win", "via_third_party", "valued_how", "is_lp_tx"]].to_string())
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet")
cols = ["entity", "category", "b0_wallet", "honest_wgnk", "net_a_usd", "net_b_usd", "wgnk_end_wallet", "burn_pending_post", "g_credited"] + [f"{v}_pay_{k}" for v in ("v1", "v2", "v3") for k in ("gnk", "usdt", "usdc", "eth")]
print(pt[pt.entity.isin([A_, B_])][cols].T.to_string())
reg = pd.read_csv(f"{B}/registers/register_detailed.csv")
print(reg[reg.payee_eth_address.str.lower().isin([A_, B_])].T.to_string())
for f in ("plain_transfer_links_not_applied.csv", "plain_transfer_pairs.csv", "profit_kept.csv", "address_groups.csv"):
    x = pd.read_csv(f"{B}/model/critique/{f}")
    m = x.apply(lambda r: any(a in str(v).lower() for v in r.values for a in (A_, B_)), axis=1)
    print(f, len(x), list(x.columns)); print(x[m].to_string())
