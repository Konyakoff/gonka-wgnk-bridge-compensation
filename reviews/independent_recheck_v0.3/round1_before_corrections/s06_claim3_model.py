import pandas as pd, json
pd.set_option("display.width", 280); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 90)
W = "/v3/01_external_review/independent_review/work_base"
U = "0xa9dc7d2ea9387b9bdfc1852c298a6e35a61089af"
SV = ["0x3bdb21ea8793acbf0ce18954865b7572694d037f", "0x8f10b468b06c6fd214b65f87778827f7d113f996", "0x455c51505e90819abdc691b98aee6a11ed41d618", "0x1111115af63bfbcc151e5753e2ea1a29c79d2f01",
      "0x024860b646a1221a802df406f8a6acadd2c37622", "0x306121f1344ac5f84760998484c0176d7bfb7134", "0x1111110f0f73c0b2ef09ec012eae758b3e03a902"]
TX = ["0x06df1c7442e74ee1704fe5534bc6aed8ef3e3570c94d0df5cb6e0bf63bdfd82b", "0x017bc86e54c92f20216bcc3a6235c76abdf3b25c7f57631527d55f5bf3f2fd89", "0xdfc8519c8c71f3a06f04a21b86ecfb6bd6a93b619d18c5f59d89f5d9e0c3e897"]
d = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
c = ["tx_hash", "block", "address", "d_wgnk", "d_usd", "tokens", "win", "is_lp_tx", "via_third_party", "valued_how"]
print("rows in the 3 txs:"); print(d[d.tx_hash.isin(TX)][c].to_string())
print("\nall rows of user:"); print(d[d.address == U][c].to_string())
for a in SV:
    x = d[d.address == a]
    print(f"\n{a}: rows {len(x)} txs {x.tx_hash.nunique()} sum d_usd {x.d_usd.sum():.6f} sum d_wgnk {x.d_wgnk.sum():.6f} lp_rows {int(x.is_lp_tx.sum())}")
pos = pd.read_parquet(f"{W}/model/parquet/lp_positions.parquet")
print(pos[(pos.owner == U) | pos.owner.isin(SV)].to_string())
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet")
cols = ["entity", "category", "b0_wallet", "lp_w_before", "lp_u_before", "lp_u_t1", "lp_u_end", "honest_wgnk", "net_a_usd", "net_b_usd", "k_eff", "wgnk_end_wallet", "a_n_tx", "b_n_tx"] + [f"{v}_{k}" for v in ("v1", "v2", "v3") for k in ("m_usd", "pay_gnk", "pay_usdt", "pay_usdc", "pay_eth")]
print(pt[pt.entity.isin([U] + SV)][cols].T.to_string())
