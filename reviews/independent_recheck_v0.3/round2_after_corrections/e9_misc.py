"""Item 7: other consistency checks of data and results (v0.3 vs baseline v0.2)."""
import sys, json, gzip, collections; sys.path.insert(0, "/out")
import pandas as pd
W = "/data/v0.3_corrections/02_work_v0.3/"; B = "/data/v0.3_corrections/00_baseline_v0.2/"
KEY_BLOCK, T1, END = 26443607, 26445519, 26475449
ch = pd.read_csv(W + "registers/changes_vs_v0.2.csv"); la = set(ch.payee_eth_address) | {"0xa9dc7d2ea9387b9bdfc1852c298a6e35a61089af", "0x5ec2ea4ecfa01e864c3c115c96613e93d99adaa7"}
new3 = {"0xabfee62711e1529dc37a53b2125d1070f686715b48153c3bc6631ff511cbd997", "0x3f28c4a799e8d6ff86b0821f83d587250e6af3b90252e81b36d7d0fabfa1f868", "0xbc4ac79f5078977119bf260e03abaabcd04fad2b7007c19534ce51841a001b1d"}
# 1. journal
jn = pd.read_csv(W + "model/tx_deltas_windows.csv", dtype=str, keep_default_na=False); jb = pd.read_csv(B + "model/tx_deltas_windows.csv", dtype=str, keep_default_na=False)
kn = {(r.tx_hash, r.address): r for r in jn.itertuples(index=False)}; kb = {(r.tx_hash, r.address): r for r in jb.itertuples(index=False)}
common_cols = [c for c in jb.columns if c in jn.columns]
dif = [k for k in set(kn) & set(kb) if any(getattr(kn[k], c) != getattr(kb[k], c) for c in common_cols)]
print("journal rows:", len(jb), "->", len(jn), "| new columns:", [c for c in jn.columns if c not in jb.columns], "| removed rows:", sorted(set(kb) - set(kn)), "| added rows:", sorted(set(kn) - set(kb)), "| common rows changed:", len(dif), "| rows of the 3 new transactions:", int(jn.tx_hash.isin(new3).sum()), "| lp_via_service filled:", int((jn.lp_via_service != "").sum()))
for k in sorted(set(kb) - set(kn)): print("   removed:", k[0][:12], k[1], "d_wgnk", kb[k].d_wgnk, "d_usd", kb[k].d_usd, "tokens", kb[k].tokens)
for k in sorted(set(kn) - set(kb)): print("   added:  ", k[0][:12], k[1], "d_wgnk", kn[k].d_wgnk, "d_usd", kn[k].d_usd, "tokens", kn[k].tokens, "service", kn[k].lp_via_service)
# 2. v3 completeness and the DB-tracked v4 pools
txs = json.load(gzip.open(W + "data/raw/eth/post_txs.json.gz")); sw = pd.read_parquet(W + "data/raw/db/swaps.parquet"); lp = pd.read_parquet(W + "data/raw/db/lp_events.parquet"); ev = json.load(gzip.open(W + "data/raw/eth/v4_swap_events.json.gz"))
p = sw[(sw.block_number >= KEY_BLOCK) & (sw.block_number <= END)]
print("swaps.parquet T0..T2:", p.groupby("pool_version").size().to_dict(), "| v3 swap txs:", p[p.pool_version == "v3"].tx_hash.nunique(), "missing in the tx set:", int((~p[p.pool_version == "v3"].tx_hash.str.lower().isin(txs)).sum()),
      "| v3 lp events T0..T2:", lp[(lp.block_number >= KEY_BLOCK) & (lp.block_number <= END) & (lp.pool_version == "v3")].groupby("event").size().to_dict(), "missing in the tx set:", int((~lp[(lp.block_number >= KEY_BLOCK) & (lp.block_number <= END) & (lp.pool_version == "v3")].tx_hash.str.lower().isin(txs)).sum()))
v4db = p[p.pool_version == "v4"]; have = {(s["tx_hash"], s["log_index"]) for s in ev["swap"]}; dbpools = set(v4db.pool_id)
evdb = [s for s in ev["swap"] if s["pool_id"] in set(sw[sw.pool_version == "v4"].pool_id)]
print("DB-tracked v4 pools:", sw[sw.pool_version == "v4"].pool_id.nunique(), "| their swaps T0..T2 in swaps.parquet:", len(v4db), "| in v4_swap_events for the same pools:", len(evdb), "| swaps.parquet rows missing in the events file:", sum((r.tx_hash.lower(), int(r.log_index)) not in have for r in v4db.itertuples()),
      "| events missing in swaps.parquet:", len({(s["tx_hash"], s["log_index"]) for s in evdb} - {(r.tx_hash.lower(), int(r.log_index)) for r in v4db.itertuples()}))
tr = pd.read_parquet(W + "data/raw/eth/wgnk_transfers.parquet"); t = tr[(tr.block_number >= KEY_BLOCK) & (tr.block_number <= END)]
print("WGNK transfer txs T0..T2:", t.tx_hash.nunique(), "missing in the tx set:", int((~pd.Series(t.tx_hash.unique()).isin(txs)).sum()), "| tx set:", len(txs), "| txs of the set without any WGNK transfer:", len(set(txs) - set(t.tx_hash)), "| tx blocks range:", min(int(x["blockNumber"], 16) for x in txs.values()), max(int(x["blockNumber"], 16) for x in txs.values()))
# 3. json leaves changed
def leaves(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, path + "/" + str(k))
    elif isinstance(x, list):
        if len(x) > 30: yield path + "[len]", len(x)
        else:
            for i, v in enumerate(x): yield from leaves(v, path + f"[{i}]")
    else: yield path, x
for f in ("model/critique.json", "model/checks_reconciliation.json", "model/summary_three_options.json"):
    a, b = dict(leaves(json.load(open(W + f)))), dict(leaves(json.load(open(B + f))))
    chg = {k: (b[k], a[k]) for k in a if k in b and a[k] != b[k] and not (isinstance(a[k], float) and isinstance(b[k], float) and abs(a[k] - b[k]) <= 1e-9 * max(1, abs(b[k])))}
    print(f"== {f}: leaves {len(b)} -> {len(a)} | added {len(set(a) - set(b))} | removed {len(set(b) - set(a))} | changed {len(chg)}")
    tops = collections.Counter("/".join(k.split("/")[:3]) for k in chg); print("   changed by section:", dict(tops))
    tops = collections.Counter("/".join(k.split("/")[:3]) for k in set(a) - set(b)); print("   added by section:", dict(tops)); print("   removed:", sorted(set(b) - set(a))[:10])
    if f.endswith("critique.json") or f.endswith("reconciliation.json"):
        for k, (x, y) in sorted(chg.items())[:70]: print("     ", k, x, "->", y)
