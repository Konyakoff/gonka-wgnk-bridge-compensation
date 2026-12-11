"""Notes to C-20: how much of the v4 WGNK/ETH volume is the second leg of an arbitrage with the v3 pools; boundary sensitivity."""
import json, gzip
import pandas as pd
W = "/data/v0.3_corrections/02_work_v0.3/"; KEY_BLOCK = 26443607; KEY_TS = 1795024859; lo = KEY_TS - 86400
sw = pd.read_parquet(W + "data/raw/db/swaps.parquet"); sw["ts"] = sw.block_time.map(lambda t: int(t.timestamp())); sw["tx"] = sw.tx_hash.str.lower()
m3 = sw[(sw.pool_version == "v3") & (sw.ts >= lo) & (sw.ts < KEY_TS)]; pre = json.load(gzip.open(W + "data/raw/eth/v4_swaps_before_attack.json.gz"))["swaps"]
v4 = pd.DataFrame([dict(tx=s["tx_hash"], usd=abs(int(s["amount0"])) / 1e18 * s["eth_usd"], w=abs(int(s["amount1"])) / 1e9, ts=s["ts"], buy=int(s["amount1"]) > 0) for s in pre])
both = set(m3.tx) & set(v4.tx)
u3, w3 = float(m3.usd_value.astype(float).sum()), float(m3.amount_wgnk.astype(float).sum()); u4, w4 = v4.usd.sum(), v4.w.sum()
a3 = m3[m3.tx.isin(both)]; a4 = v4[v4.tx.isin(both)]
print(f"v3: {len(m3)} swaps in {m3.tx.nunique()} txs, ${u3:.2f}; v4: {len(v4)} swaps in {v4.tx.nunique()} txs, ${u4:.2f}")
print(f"transactions with a swap in both a v3 pool and the v4 pool: {len(both)} | their v4 legs: {len(a4)} swaps ${a4.usd.sum():.2f} ({a4.usd.sum() / u4:.1%} of v4 volume), {a4.w.sum():.3f} WGNK | their v3 legs: {len(a3)} swaps ${a3.usd_value.astype(float).sum():.2f} ({a3.usd_value.astype(float).sum() / u3:.1%} of v3 volume), {a3.amount_wgnk.astype(float).sum():.3f} WGNK")
p_all = (u3 + u4) / (w3 + w4)
p_no_v4arb = (u3 + u4 - a4.usd.sum()) / (w3 + w4 - a4.w.sum())
p_no_arb = (u3 + u4 - a4.usd.sum() - a3.usd_value.astype(float).sum()) / (w3 + w4 - a4.w.sum() - a3.amount_wgnk.astype(float).sum())
print(f"p0 all pools {p_all:.10f} | v3 only {u3 / w3:.10f} | without the v4 legs of two-pool transactions {p_no_v4arb:.10f} | without both legs of two-pool transactions {p_no_arb:.10f}")
# window boundary: one more / one less trade at the start
e = sw[(sw.pool_version == "v3") & (sw.ts >= lo - 3600) & (sw.ts < lo)]
print("v3 swaps in the hour before the window start:", len(e), "| p0 with a 25-hour window (v3 part only extended):", (u3 + u4 + float(e.usd_value.astype(float).sum())) / (w3 + w4 + float(e.amount_wgnk.astype(float).sum())))
# direction of the two legs in the two-pool transactions: same direction = one order split between pools; opposite = arbitrage between pools
d3 = a3.groupby("tx").direction.agg(lambda s: "/".join(sorted(set(s)))); d4 = a4.groupby("tx").buy.agg(lambda s: "/".join(sorted({"buy" if x else "sell" for x in s})))
import collections
print("two-pool transactions by (v3 direction, v4 direction):", dict(collections.Counter(zip(d3.reindex(sorted(both)), d4.reindex(sorted(both))))))
