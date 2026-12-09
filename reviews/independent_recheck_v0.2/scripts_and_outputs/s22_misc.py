import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
D = Data()
blocks = {D.block(h) for h in D.txs}
print("tx blocks", len(blocks), "with miner", sum(1 for b in blocks if str(b) in D.miner), "missing", [b for b in blocks if str(b) not in D.miner][:10])
print("miner lowercase:", all(v == v.lower() for v in D.miner.values()), "block_ts coverage", sum(1 for b in blocks if str(b) in D.bts))
# v3 legs: receipts vs db
sw = pd.read_parquet(R + "db/swaps.parquet"); sw = sw[(sw.block_number >= KEY_BLOCK)]
db3 = sw[sw.pool_version == "v3"].groupby("tx_hash").agg(usd=("usd_value", lambda x: x.astype(float).sum()), w=("amount_wgnk", lambda x: x.astype(float).abs().sum()))
mis = []; n3 = 0
for h in D.txs:
    legs = [l for l in D.pool_legs(h) if l["ver"] == "v3"]
    if not legs and h not in db3.index: continue
    n3 += 1
    u = sum(l["usd"] for l in legs); w = sum(abs(l["wgnk"]) for l in legs)
    du, dw_ = (db3.loc[h, "usd"], db3.loc[h, "w"]) if h in db3.index else (0, 0)
    if abs(u - du) > 0.01 or abs(w - dw_) > 0.01: mis.append((h, u, du, w, dw_))
print("txs with v3 legs", n3, "mismatch receipts vs db:", len(mis), mis[:5])
print("db v3 swap txs not in receipts:", len(set(db3.index) - set(D.txs)), "max block db", sw.block_number.max())
# v4 legs: db (1 pool) vs logs
db4 = sw[sw.pool_version == "v4"]; print("db v4 rows", len(db4), db4.pool_id.unique())
v4tx = collections.defaultdict(float)
for h in D.txs:
    for l in D.pool_legs(h):
        if l["ver"] == "v4": v4tx[l["pool"]] += l["usd"] or 0
print("v4 pools with swaps after attack:", {k[:12]: round(v, 2) for k, v in v4tx.items()})
print("v4 legs without price:", sum(1 for h in D.txs for l in D.pool_legs(h) if l["ver"] == "v4" and l["usd"] is None))
# transactions in window: any after T2?
print("blocks range", min(blocks), max(blocks), "after T2:", sum(1 for b in blocks if b > END_BLOCK), "before key:", sum(1 for b in blocks if b < KEY_BLOCK))
