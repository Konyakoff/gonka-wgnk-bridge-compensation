"""p0 и K по всем пулам: (1) сделки v4 за 24 ч до T0 по всем 25 пулам против 118 сделок четырёх отслеживаемых пулов в таблице из базы;
(2) сделки v3 из базы против событий Swap в чеках (окна А и Б); (3) сделки в пулах v4 с токеном без цены (AURS, UDS) — в весах K не участвуют."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
sw = pd.read_parquet(W + "/raw/db/swaps.parquet")
meta = json.load(open(W + "/raw/meta.json"))
T0, T1, T2 = 26443607, 26445519, 26475449
TS0 = 1795024859
for c in ("amount_wgnk", "usd_value", "amount_usdt"): sw[c] = sw[c].astype(float)
sw["ts"] = pd.to_datetime(sw.block_time, utc=True).astype("int64") // 10 ** 9
pre = sw[(sw.block_number < T0) & (sw.ts >= TS0 - 86400) & (sw.amount_wgnk > 0)]
print("DB swaps in p0 window:", len(pre), "usd", pre.usd_value.sum(), "wgnk", pre.amount_wgnk.sum(), "p0", pre.usd_value.sum() / pre.amount_wgnk.sum())
print(pre.groupby(["pool_version", "pool_id"]).agg(n=("usd_value", "size"), usd=("usd_value", "sum"), w=("amount_wgnk", "sum")).to_string())
print("DB swaps with amount_wgnk<=0 in window:", int(((sw.block_number < T0) & (sw.ts >= TS0 - 86400) & (sw.amount_wgnk <= 0)).sum()))
ch = pd.read_csv(R + "/s13_v4_swaps_chain.csv")
ts = {int(k): v for k, v in json.load(open(R + "/s17_pre_block_ts.json")).items()}
d = load(W + "/raw")
p = ch[ch.win == "pre"].copy(); p["ts"] = p.block.map(ts); p = p[p.ts >= TS0 - 86400]
px0 = price(d, T0)
def val(r):
    if r.other in (USDT, USDC): return abs(r.other_raw) / 1e6
    if r.other == "0x" + "0" * 40: return abs(float(r.other_raw)) / 1e18 * px0
    return None
p["usd"] = p.apply(val, axis=1); p["w"] = p.wgnk.abs()
tracked = {"0xfa6fed81683775fe31febc8e4eb4da12c2681c0e715ecf090aed6d916a59f07a", "0xb0f4589c8e83891441e527efde02a10e7af5e69f266cd57201b1af0b49e813d6"}
p["tracked"] = p.pool.isin(tracked)
print("\nchain v4 swaps in p0 window:", len(p)); print(p.groupby(["tracked", "pool", "other"]).agg(n=("w", "size"), usd=("usd", "sum"), w=("w", "sum")).to_string())
unt = p[~p.tracked & p.usd.notna()]
usd_all, w_all = pre.usd_value.sum() + unt.usd.sum(), pre.amount_wgnk.sum() + unt.w.sum()
print(f"p0 baseline {meta['p0_vwap24h']:.9f}; with untracked priced v4 pools (+{len(unt)} swaps, +{unt.usd.sum():.2f} USD, +{unt.w.sum():.2f} WGNK): {usd_all / w_all:.9f}")
print("unpriced (AURS/UDS) v4 swaps in p0 window:", int(p.usd.isna().sum()), "wgnk", p[p.usd.isna()].w.sum())
# итоговый p0 по всем пулам (с курсом ETH в блоке каждой сделки) считает s33_p0_whatif.py → s33_p0_all_pools.json
# (2) v3: база против чеков
V3SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
n = u = 0
keys = set()
for h, rc in d["rcs"].items():
    if rc.get("status") != "0x1": continue
    for lg in rc["logs"]:
        if lg["address"] in V3 and lg["topics"] and lg["topics"][0] == V3SWAP:
            keys.add((h, h2i(lg["logIndex"])))
db3 = sw[(sw.block_number >= T0) & (sw.pool_version == "v3")]
dbk = set(zip(db3.tx_hash.str.lower(), db3.log_index))
print("\nv3 swaps after T0: receipts", len(keys), "DB", len(dbk), "only receipts", len(keys - dbk), "only DB", len(dbk - keys))
# (3) пулы без цены
for w_ in "AB":
    x = ch[(ch.win == w_) & ~ch.other.isin([USDT, USDC, "0x" + "0" * 40])]
    print("window", w_, "swaps in v4 pools with unpriced token:", len(x), "WGNK", round(x.wgnk.abs().sum(), 3), "×p0 ≈ USD", round(x.wgnk.abs().sum() * meta["p0_vwap24h"], 2))
