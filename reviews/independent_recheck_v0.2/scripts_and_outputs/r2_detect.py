import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, numpy as np, bisect, collections
from lib import *
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 30); pd.set_option("display.max_rows", 900)
D = Data()
o = pd.read_csv("/out/r2_scan_rows.csv"); reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
gv = reg.groupby("owner_group").v3_value_usd.sum(); o["v3"] = o.address.map(reg.owner_group).map(gv).round(2); o["cat"] = o.address.map(reg.category); o["honest"] = o.address.map(reg.honest_wgnk).round(1)
sw = pd.read_parquet("/work/c5/raw/db/swaps.parquet"); sw = sw[sw.block_number >= 26443607].copy(); sw["p"] = sw.usd_value.astype(float) / sw.amount_wgnk.astype(float).abs()
sw = sw[sw.amount_wgnk.astype(float).abs() > 1].sort_values("block_number"); bl = sw.block_number.values; ps = sw.p.values
def ref(b):
    i = bisect.bisect_left(bl, b); return float(np.median(ps[max(0, i - 5):min(len(bl), i + 5)]))
n = o[(~o.is_lp) & (o.d_wgnk.abs() >= 1)].copy()
n["leg"] = np.where(n.d_wgnk > 0, n.buy_usd, n.sell_usd); n["legw"] = np.where(n.d_wgnk > 0, n.buy_w, n.sell_w)
n["refp"] = np.where(n.legw > 0, n.leg / n.legw.replace(0, np.nan), n.block.map(ref)); n["refval"] = n.d_wgnk.abs() * n.refp
n["h"] = n.tx.str[:14]; n["a"] = n.address.str[:12]; n["via_"] = n.via.fillna("").str[:8]
BUILD = {"0x4838b106fce9647bdf1e7877bf73ce8b0bad5f97", "0x95222290dd7278aa3ddd389cc1e1d165cc4bafe5", "0xdafea492d9c6733ae3d56b7ed1adb60692c98bc5", "0x1f9090aae28b8a3dceadf281b0f12828e676c326", "0x388c818ca8b9251b393131c08a736a67ccb19297"}
# 1. third-party payers whose own ETH outflow <= builder receipts (possible tips) still counted
rows = []
for r in n[n.via.notna() & (n.d_wgnk > 0)].itertuples():
    nets = D.nets(r.tx); b = D.block(r.tx); px = D.price(b); fs = BUILD | {D.miner.get(str(b))}
    tips = sum((d.get("ETH", 0) + d.get("WETH", 0)) for a, d in nets.items() if a in fs)
    if tips <= 1e-9: continue
    pay = sum(-(nets[u].get("ETH", 0) + nets[u].get("WETH", 0)) for u in r.via.split(";"))
    rows.append(dict(h=r.h, a=r.a, d_wgnk=round(r.d_wgnk, 2), model=round(r.model_usd, 4), payer_eth=round(pay, 9), tips_eth=round(tips, 9), tip_share=round(tips / pay, 3) if pay > 0 else None, refval=round(r.refval, 3), v3=r.v3))
t = pd.DataFrame(rows); print("buy rows with a third-party payer in txs that also pay the block builder:", len(t)); print(t[t.tip_share > 0.2].to_string() if len(t) else "")
# 2. invisible money
def nonplain(h): return any(m[1] != "WGNK" for m in D.ledger(h))
z = n[(n.refval >= 2) & (n.model_usd.abs() < 0.5 * n.refval)]; z = z[z.tx.map(nonplain)]
cr = n.groupby(["tx", np.sign(n.d_wgnk)]).d_wgnk.transform(lambda x: x.abs().sum()); z = z.assign(share=(z.d_wgnk.abs() / cr.loc[z.index]).round(3))
print("\nrows with value >= $2 and < 50% of it in money (non-plain txs):", len(z), "| not crumbs (share >= 10%):", (z.share >= 0.1).sum())
print(z[z.share >= 0.1].sort_values("refval", ascending=False)[["h", "win", "a", "d_wgnk", "model_usd", "own_usd", "refval", "share", "own_other", "via_", "how", "n_rows", "v3", "cat", "honest"]].round(3).to_string())
# 3. attribution rows far from reference for paid entities
q = n[(n.via.notna() | n.how.notna()) & (n.refval >= 1)].copy(); q["ratio"] = q.model_usd.abs() / q.refval
qq = q[((q.ratio < 0.75) | (q.ratio > 1.35)) & (q.v3 > 0.01)]
print("\nattributed/valued rows of paid entities with ratio outside 0.75..1.35:", len(qq)); print(qq.sort_values("refval", ascending=False)[["h", "win", "a", "d_wgnk", "model_usd", "refval", "ratio", "via_", "how", "legw", "n_rows", "v3"]].round(3).to_string())
# 4. wrong-sign rows
ws_ = n[((n.d_wgnk <= -1) & (n.model_usd < -0.5)) | ((n.d_wgnk >= 1) & (n.model_usd > 0.5))]
print("\nwrong-sign rows:", len(ws_)); print(ws_[["h", "a", "entity", "d_wgnk", "model_usd", "v3"]].round(3).to_string())
