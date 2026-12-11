import pandas as pd, json
W = "/v3/01_external_review/independent_review/work_base"
P = ["0xfeb94ae4574318315486a0d73d1c6cbd132b554b", "0xfaa8177f2041bef63bb6c4ec4dfd3e80394fd8c2"]
tr = pd.read_parquet(W + "/raw/eth/wgnk_transfers.parquet")
for p in P:
    x = tr[(tr.from_addr == p) | (tr.to_addr == p)]
    bal = lambda upto: (x[(x.to_addr == p) & (x.block_number <= upto)].value_wgnk.sum() - x[(x.from_addr == p) & (x.block_number <= upto)].value_wgnk.sum())
    print(p, "transfers:", len(x), "first/last block:", (x.block_number.min(), x.block_number.max()) if len(x) else None, "balance snap:", bal(26443612) if len(x) else 0, "end:", bal(26475449) if len(x) else 0,
          "after T0:", int((x.block_number >= 26443607).sum()))
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet")
print(pt[pt.entity.isin(P)][["entity", "category", "b0_wallet", "net_a_usd", "net_b_usd", "v1_pay_gnk", "v3_money_usd"]].to_string())
