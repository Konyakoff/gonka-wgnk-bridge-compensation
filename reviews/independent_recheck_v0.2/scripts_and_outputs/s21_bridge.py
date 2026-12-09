import pandas as pd, json, collections
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 70); pd.set_option("display.max_rows", 300)
R = "/work/cand/raw/"
ids = json.load(open(R + "gonka/bridge_request_ids.json"))
k = next(iter(ids)); print({kk: (str(v)[:150]) for kk, v in ids[k].items()})
rq = pd.read_parquet(R + "db/bridge_requests_status.parquet")
be = pd.read_parquet(R + "db/bridge_events.parquet"); bm = be[be.kind == "mint"]
me = json.load(open(R + "eth/wgnk_mint_events.json"))["logs"]
print("requests", len(rq), "success", rq.success.sum(), "ids", len(ids), "db mints", len(bm), "eth mint events", len(me))
# mint events decoded
M = {}
dup = collections.Counter()
for x in me:
    rid = x["topics"][2].lower(); dup[rid] += 1
    rec = "0x" + x["topics"][3][-40:] if len(x["topics"]) > 3 else None
    amt = int(x["data"][2:66], 16) if x.get("data") and len(x["data"]) >= 66 else None
    M[rid] = dict(block=x["block"], ts=x.get("ts"), tx=x["tx_hash"], epoch=int(x["topics"][1], 16), recipient=rec, amount=amt)
print("duplicate request ids in mint events:", [k for k, v in dup.items() if v > 1])
print("sample mint", list(M.items())[0], "data len", len(me[0].get("data", "")))
dbm = set(bm.request_id.dropna().str.lower())
print("db mints not in eth events:", len(dbm - set(M)), "eth events not in db:", len(set(M) - dbm), [(M[r]["block"], M[r]["tx"][:12], M[r]["amount"]) for r in set(M) - dbm])
# ids coverage
rq["txl"] = rq.tx_hash.str.lower()
idl = {h.lower(): v for h, v in ids.items()}
print("requests without id entry:", (~rq.txl.isin(idl)).sum(), "; id entries not in requests:", len(set(idl) - set(rq.txl)))
rq["rid"] = rq.txl.map(lambda h: (idl.get(h) or {}).get("request_id")); rq["code"] = rq.txl.map(lambda h: (idl.get(h) or {}).get("code")); rq["idh"] = rq.txl.map(lambda h: (idl.get(h) or {}).get("height"))
print("success vs code:", pd.crosstab(rq.success, rq.code.fillna(-1)))
print("height mismatch:", (rq.height != rq.idh).sum(), "rid missing for successful:", rq[rq.success].rid.isna().sum(), "rid dup among requests:", rq[rq.success].rid.str.lower().duplicated().sum())
ok = rq[rq.success].copy(); ok["ridl"] = ok.rid.str.lower()
ok["minted"] = ok.ridl.isin(M)
ok["m_rec"] = ok.ridl.map(lambda r: M.get(r, {}).get("recipient")); ok["m_amt"] = ok.ridl.map(lambda r: M.get(r, {}).get("amount")); ok["m_block"] = ok.ridl.map(lambda r: M.get(r, {}).get("block"))
mm = ok[ok.minted]
print("minted", len(mm), "dest mismatch", (mm.dest.str.lower() != mm.m_rec).sum(), "amount mismatch", ((mm.gnk.astype(float) * 1e9).round() != mm.m_amt).sum())
print(mm[(mm.dest.str.lower() != mm.m_rec) | ((mm.gnk.astype(float) * 1e9).round() != mm.m_amt)][["height","signer","dest","gnk","m_rec","m_amt","ridl"]].to_string())
un = ok[~ok.minted].copy()
print("UNMINTED successful requests:", len(un), "gnk", un.gnk.astype(float).sum(), "senders", un.signer.nunique(), "zero-amount:", (un.gnk.astype(float) == 0).sum())
un["after"] = pd.to_datetime(un.block_time, utc=True).astype("int64") // 10**9 >= 1795024859
print("after attack:", un.after.sum(), un[un.after].gnk.astype(float).sum())
# mint events without request
rq_ids = set(ok.ridl)
orphan = [(r, M[r]) for r in M if r not in rq_ids]
print("mint events with no successful request:", len(orphan)); print(orphan[:10])
# compare lists
c = pd.read_csv("/v/02_work_v0.2/registers/bridge_requests_in_flight.csv"); b = pd.read_csv("/v/00_baseline_v0.1/registers/bridge_requests_in_flight.csv")
mine = set(un.txl); cset = set(c.gonka_tx.str.lower()); bset = set(b.gonka_tx.str.lower())
print("mine", len(mine), "cand", len(cset), "base", len(bset), "| mine^cand", len(mine ^ cset), "| base-mine (wrongly listed in v0.1)", len(bset - mine), "| mine-base (missing in v0.1)", len(mine - bset))
wl = ok[ok.txl.isin(bset - mine)]; ms = ok[ok.txl.isin(mine - bset)]
print("wrongly listed gnk", wl.gnk.astype(float).sum(), "missing gnk", ms.gnk.astype(float).sum())
print("wrongly listed zero-amount", (wl.gnk.astype(float) == 0).sum(), "missing zero-amount", (ms.gnk.astype(float) == 0).sum())
print(wl[["height","signer","dest","gnk","m_block"]].to_string()); print(ms[["height","signer","dest","gnk"]].to_string())
# per-sender sums
sm = un.groupby("signer").gnk.apply(lambda s: s.astype(float).sum()); sb = b.groupby("gonka_sender").gnk.sum(); sc = c.groupby("gonka_sender").gnk.sum()
j = pd.concat([sm.rename("mine"), sc.rename("cand"), sb.rename("base")], axis=1).fillna(0)
print("senders mine/cand/base:", (j.mine > 0).sum(), (j.cand > 0).sum(), (j.base > 0).sum(), "| senders >=0.5 GNK:", (j.mine >= 0.5).sum(), j.mine[j.mine >= 0.5].sum(), (j.base >= 0.5).sum(), j.base[j.base >= 0.5].sum())
print("per-sender differences:"); print(j[((j.mine - j.cand).abs() > 1e-9) | ((j.mine - j.base).abs() > 1e-9)].to_string())
print("counts per sender mine vs base:"); cnt = pd.concat([un.groupby("signer").size().rename("mine_n"), b.groupby("gonka_sender").size().rename("base_n"), c.groupby("gonka_sender").size().rename("cand_n")], axis=1).fillna(0); print(cnt[(cnt.mine_n != cnt.base_n) | (cnt.mine_n != cnt.cand_n)].to_string())
print("senders with sum<0.5:", j[(j.mine > 0) & (j.mine < 0.5)].to_string()); print("total all", j.mine.sum(), j.cand.sum(), j.base.sum())
un[["height","block_time","signer","dest","gnk","txl","ridl","after"]].to_csv("/out/bridge_unminted_independent.csv", index=False)
