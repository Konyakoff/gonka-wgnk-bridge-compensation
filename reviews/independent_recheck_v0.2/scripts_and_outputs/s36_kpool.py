import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json
from lib import *
from pay import k_of, T1_BLOCK
D = Data()
sw = pd.read_parquet(R + "db/swaps.parquet"); sw = sw[sw.block_number > T1_BLOCK].copy()
ts = pd.to_datetime(sw.block_time, utc=True).astype("int64") // 10 ** 9; u = sw.usd_value.astype(float)
num, den = float((ts.map(k_of) * u).sum()), float(u.sum())
print("k_pool model (db swaps):", num / den, "volume B", den, "rows", len(sw), sw.pool_version.value_counts().to_dict())
n4 = d4 = 0.0; c = 0
for h in D.txs:
    b = D.block(h)
    if b <= T1_BLOCK: continue
    t = float(D.bts[str(b)])
    for l in D.pool_legs(h):
        if l["ver"] == "v4" and l["usd"]:
            n4 += k_of(t) * l["usd"]; d4 += l["usd"]; c += 1
print("v4 legs in window B:", c, "volume", d4, "k of v4 volume", n4 / d4 if d4 else None)
print("k_pool incl. v4:", (num + n4) / (den + d4))
v = pd.read_parquet("/work/cand/model/parquet/variants.parquet")
x = v[(v.lp_u_t1 - v.lp_u_end) > 0.01]
print("owners with LP money drain in window B:", len(x), "sum drain", (x.lp_u_t1 - x.lp_u_end).sum())
