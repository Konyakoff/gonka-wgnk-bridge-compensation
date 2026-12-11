import pandas as pd, json, gzip
W = "/data/v0.3_corrections/02_work_v0.3/"; B = "/data/v0.3_corrections/00_baseline_v0.2/"
try:
    x = pd.read_excel(W + "registers/Gonka_Compensation_Register_3_Options.xlsx", sheet_name=None, dtype=str)
except Exception as e:
    print("xlsx not readable here:", repr(e)[:200]); x = {}
n = pd.read_csv(W + "registers/register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
for name, df in x.items():
    print("sheet", repr(name), df.shape, list(df.columns)[:8])
for name, df in x.items():
    key = next((c for c in df.columns if c in ("payee_eth_address",)), None)
    if key is None: continue
    df = df.fillna("").set_index(key); cols = [c for c in df.columns if c in n.columns]
    if not cols: 
        # option sheets / register sheet with other column names
        continue
    bad = 0; tot = 0
    for c in cols:
        for a in df.index:
            if a not in n.index: bad += 1; continue
            tot += 1; u, v = df.at[a, c], n.at[a, c]
            if u == v: continue
            try:
                if abs(float(u) - float(v)) <= 1e-9 * max(1.0, abs(float(v))): continue
            except Exception: pass
            if {u, v} <= {"", "nan"} or (u in ("True", "False", "1", "0", "1.0", "0.0") and str(v) in ("True", "False") and (u in ("True", "1", "1.0")) == (v == "True")): continue
            bad += 1
            if bad <= 3: print("   diff", name, a, c, repr(u), repr(v))
    print(f"sheet {name!r}: rows {len(df)}, columns shared with register_detailed {len(cols)}, cells compared {tot}, differing {bad}")
# p0: transactions that have both a v3 swap and a v4 swap in the 24h window
sw = pd.read_parquet(W + "data/raw/db/swaps.parquet"); pre = json.load(gzip.open(W + "data/raw/eth/v4_swaps_before_attack.json.gz"))
t3 = set(sw[(sw.block_number < 26443607) & (sw.block_number >= 26436207) & (sw.pool_version == "v3")].tx_hash.str.lower()); t4 = {s["tx_hash"] for s in pre["swaps"]}
print("p0 window: v4 swap txs", len(t4), "| also contain a v3 WGNK swap (arbitrage between the pools, both legs are trades):", len(t3 & t4))
