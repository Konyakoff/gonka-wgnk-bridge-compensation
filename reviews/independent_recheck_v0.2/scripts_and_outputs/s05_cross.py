import pandas as pd, json, numpy as np, bisect
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 46); pd.set_option("display.max_rows", 800)
o = pd.read_csv("/out/scan_rows.csv")
sw = pd.read_parquet("/work/cand/raw/db/swaps.parquet"); sw = sw[sw.block_number >= 26443607].copy()
sw["p"] = sw.usd_value.astype(float) / sw.amount_wgnk.astype(float).abs()
sw = sw[sw.amount_wgnk.astype(float).abs() > 1].sort_values("block_number")
blocks = sw.block_number.values; ps = sw.p.values
def ref(b):
    i = bisect.bisect_left(blocks, b); lo, hi = max(0, i - 5), min(len(blocks), i + 5)
    return float(np.median(ps[lo:hi]))
o["ref_p"] = o.block.map(ref)
o["imp_p"] = (o.model_usd.abs() / o.d_wgnk.abs()).where(o.d_wgnk.abs() >= 1)
o["tx_p"] = (o.pool_usd / o.pool_w).where(o.pool_w > 0)
o["cmp_p"] = o.tx_p.fillna(o.ref_p)
o["ratio"] = o.imp_p / o.cmp_p
o["gap_usd"] = (o.model_usd.abs() - o.d_wgnk.abs() * o.cmp_p)
t = o[(~o.is_lp) & (o.d_wgnk.abs() >= 1)].copy()
t.to_csv("/out/cross_rows.csv", index=False)
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
t["v3_val"] = t.address.map(reg.v3_value_usd); t["cat"] = t.address.map(reg.category)
cols = ["tx","block","win","address","d_wgnk","model_usd","own_usd","pool_usd","pool_w","n_legs","n_movers","via","pool_flag","ratio","gap_usd","v3_val","cat"]
m = t[t.model_usd.abs() >= 0.01]
print("money rows", len(m), "with same-tx pool legs", (m.n_legs > 0).sum())
print("ratio distribution (same-tx legs):"); print(m[m.n_legs > 0].ratio.describe(percentiles=[.01,.05,.25,.5,.75,.95,.99]))
big = m[(m.n_legs > 0) & ((m.ratio > 1.05) | (m.ratio < 0.95)) & (m.gap_usd.abs() > 0.5)].sort_values("gap_usd", key=abs, ascending=False)
print("\n== same-tx pool legs, gap>5% and >$0.5:", len(big), "sum |gap|", big.gap_usd.abs().sum())
print(big[cols].head(150).to_string())
