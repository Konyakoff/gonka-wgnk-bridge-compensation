"""p0 по всем пулам (v3 из базы + пул v4 WGNK/ETH 0x21da33b7…, оценённый по курсу Chainlink в блоке сделки) и пересчёт выплат с таким p0."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
from lib_whatif import *
import shutil
sw = pd.read_parquet(R / "work_base/raw/db/swaps.parquet")
for c in ("amount_wgnk", "usd_value"): sw[c] = sw[c].astype(float)
sw["ts"] = pd.to_datetime(sw.block_time, utc=True).astype("int64") // 10 ** 9
TS0 = 1795024859
pre = sw[(sw.block_number < 26443607) & (sw.ts >= TS0 - 86400) & (sw.amount_wgnk > 0)]
ch = pd.read_csv(R / "s13_v4_swaps_chain.csv")
ts = {int(k): v for k, v in json.load(open(R / "s17_pre_block_ts.json")).items()}
ep = {int(k): v for k, v in json.load(open(R / "s30_ethusd_pre.json")).items()}
p = ch[ch.win == "pre"].copy(); p["ts"] = p.block.map(ts); p = p[(p.ts >= TS0 - 86400) & (p.other == "0x" + "0" * 40)]
p["usd"] = p.other_raw.astype(float).abs() / 1e18 * p.block.map(ep); p["w"] = p.wgnk.abs()
p0_base = pre.usd_value.sum() / pre.amount_wgnk.sum()
p0_all = (pre.usd_value.sum() + p.usd.sum()) / (pre.amount_wgnk.sum() + p.w.sum())
print(f"v3 (DB): n={len(pre)} usd={pre.usd_value.sum():.2f} wgnk={pre.amount_wgnk.sum():.2f} p0={p0_base:.9f}")
print(f"v4 WGNK/ETH: n={len(p)} usd={p.usd.sum():.2f} wgnk={p.w.sum():.2f} vwap={p.usd.sum() / p.w.sum():.9f}; buys {int((p.wgnk > 0).sum())} sells {int((p.wgnk < 0).sum())}")
print(f"p0 all pools = {p0_all:.9f} ({(p0_all / p0_base - 1) * 100:+.3f}%)")
p[["tx", "block", "ts", "pool", "wgnk", "other_raw", "usd"]].to_csv(R / "s33_p0_v4_swaps.csv", index=False)
work = R / "work_p0"
if work.exists(): shutil.rmtree(work)
shutil.copytree(R / "work_base" / "raw", work / "raw")
m = json.load(open(work / "raw" / "meta.json")); m["p0_vwap24h"] = p0_all; json.dump(m, open(work / "raw" / "meta.json", "w"))
P = Paths(work); exploit_model.build(P); s = comp_variants.compute(P)
d = diff(work, s, "s33_p0")
a = pd.read_parquet(R / "work_base/model/parquet/payees.parquet").set_index("entity"); b = pd.read_parquet(work / "model/parquet/payees.parquet").set_index("entity")
for v in ("v1", "v2", "v3"):
    dg = (b[f"{v}_pay_gnk"] - a[f"{v}_pay_gnk"])
    print(v, "GNK payouts change:", round(dg.sum(), 4), "addresses changed:", int((dg.abs() > 1e-9).sum()), "max single:", round(dg.abs().max(), 4), "| paid total GNK base", round(a.loc[a[f"{v}_paid"], f"{v}_pay_gnk"].sum(), 3), "new", round(b.loc[b[f"{v}_paid"], f"{v}_pay_gnk"].sum(), 3))
json.dump({"p0_base": p0_base, "p0_all_pools": p0_all, "v4_eth_pool_swaps": int(len(p)), "v4_usd": float(p.usd.sum()), "v4_wgnk": float(p.w.sum())}, open(R / "s33_p0_all_pools.json", "w"), indent=1)
