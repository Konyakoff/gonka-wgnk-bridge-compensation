import json, collections, hashlib
b = json.load(open("/work/base/raw/eth/post_internal.json")); c = json.load(open("/work/cand/raw/eth/post_internal.json"))
print("base keys", len(b), "nonempty", sum(1 for v in b.values() if v), "cand keys", len(c), "nonempty", sum(1 for v in c.values() if v))
norm = lambda v: sorted((x["from"], x["to"], str(x["value"]), str(x.get("isError"))) for x in (v or []))
diff = [h for h in b if norm(b[h]) != norm(c.get(h))]
print("txs present in base whose internal list differs in cand:", len(diff), diff[:5])
new = [h for h in c if h not in b]; print("new keys", len(new), "of them nonempty", sum(1 for h in new if c[h]))
# other raw files identical?
import os
for f in ("eth/post_receipts.json", "eth/post_txs.json", "eth/eth_usd.json", "db/swaps.parquet", "eth/wgnk_transfers.parquet", "eth/v4_extra.json", "eth/v4_modify.parquet", "db/lp_events.parquet", "db/pools.parquet", "db/bridge_events.parquet", "db/bridge_requests_status.parquet", "gonka/gonka.json", "meta.json", "return.json", "eth/lp_extra.json", "eth/lp_fees.json", "eth/block_ts.json"):
    hb = hashlib.sha256(open("/work/base/raw/" + f, "rb").read()).hexdigest() if os.path.exists("/work/base/raw/" + f) else None
    hc = hashlib.sha256(open("/work/cand/raw/" + f, "rb").read()).hexdigest() if os.path.exists("/work/cand/raw/" + f) else None
    print(f, "same" if hb == hc else f"DIFF {hb and hb[:8]} {hc and hc[:8]}")
import pandas as pd
for t in ("lp_positions", "participants"):
    x = pd.read_parquet(f"/work/base/model/parquet/{t}.parquet"); y = pd.read_parquet(f"/work/cand/model/parquet/{t}.parquet")
    print(t, x.shape, y.shape, "equal" if x.equals(y) else "differs")
x = pd.read_parquet("/work/base/model/parquet/participants.parquet").set_index("entity"); y = pd.read_parquet("/work/cand/model/parquet/participants.parquet").set_index("entity")
for col in ("honest_wgnk", "g_credited", "b0_wallet", "lp_w_before", "lp_u_before", "lp_u_end", "addresses", "is_hacker"):
    j = x[[col]].join(y[[col]], lsuffix="_b", rsuffix="_c", how="outer")
    d = j[j[col + "_b"].astype(str) != j[col + "_c"].astype(str)]
    print(col, "diff rows", len(d))
