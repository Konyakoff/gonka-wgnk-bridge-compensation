"""Item 4: internal consistency of the new raw data (no network)."""
import json, gzip, csv, collections, os, sys
import pandas as pd
W = "/data/v0.3_corrections/02_work_v0.3/data/raw/"; B = "/data/v0.3_corrections/00_baseline_v0.2/data/raw/"; EV = "/data/v0.3_corrections/01_external_review/"
j = lambda p: json.load(gzip.open(p))
hx = lambda x: int(x, 16) if isinstance(x, str) else int(x)
def s256(x):
    v = int(x, 16); return v - (1 << 256) if v >> 255 else v
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"; WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
T_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"; T_MOD = "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec"; T_TR = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
KEY_BLOCK, T1_BLOCK, END_BLOCK, HACK = 26443607, 26445519, 26475449, 26443613
txs, rcs, ints, bts, miner = (j(W + f"eth/{f}.json.gz") for f in ("post_txs", "post_receipts", "post_internal", "block_ts", "block_miner"))
btxs, brcs, bints, bbts, bminer = (j(B + f"eth/{f}.json.gz") for f in ("post_txs", "post_receipts", "post_internal", "block_ts", "block_miner"))
ev = j(W + "eth/v4_swap_events.json.gz"); pre = j(W + "eth/v4_swaps_before_attack.json.gz"); v4x = j(W + "eth/v4_extra.json.gz")
pools = {p["pool_id"]: p for p in v4x["pools"]}
print("== A. v4_swap_events.json.gz")
sw = ev["swap"]; stx = sorted({s["tx_hash"] for s in sw})
print("swap events:", len(sw), "| transactions:", len(stx), "| blocks claimed:", ev["blocks"], "| event blocks:", min(s["block"] for s in sw), max(s["block"] for s in sw), "| unique (tx, log_index):", len({(s["tx_hash"], s["log_index"]) for s in sw}))
print("pools_initialize:", len(ev["pools_initialize"]), "| same 25 pools and currencies as v4_extra:", {p["pool_id"]: (p["currency0"], p["currency1"]) for p in ev["pools_initialize"]} == {k: (p["currency0"], p["currency1"]) for k, p in pools.items()}, "| every pool has WGNK:", all(WGNK in (p["currency0"], p["currency1"]) for p in ev["pools_initialize"]), "| swap pools all among the 25:", all(s["pool_id"] in pools for s in sw), "| donate:", len(ev["donate"]))
missing = [h for h in stx if h not in rcs]; print("swap transactions missing in post_receipts:", len(missing), "| missing in post_txs:", len([h for h in stx if h not in txs]), "| missing in post_internal:", len([h for h in stx if h not in ints]))
def rc_swaps(h):
    out = {}
    for lg in rcs[h]["logs"]:
        tp = lg["topics"]
        if lg["address"] == PM and tp and tp[0] == T_SWAP and tp[1] in pools:
            out[hx(lg["logIndex"])] = (hx(txs[h]["blockNumber"]), tp[1], "0x" + tp[2][-40:], str(s256(lg["data"][2:66])), str(s256(lg["data"][66:130])))
    return out
bad = 0; n_ev = 0
by_tx = collections.defaultdict(dict)
for s in sw: by_tx[s["tx_hash"]][s["log_index"]] = (s["block"], s["pool_id"], s["sender"], s["amount0"], s["amount1"])
for h in stx:
    if h in rcs:
        r = rc_swaps(h); n_ev += len(r)
        if r != by_tx[h]: bad += 1; print("  DIFF", h, r, by_tx[h])
print("transactions whose Swap events differ between the file and the receipts:", bad, "| events compared:", n_ev)
# reverse: every PoolManager Swap of a WGNK pool found in ANY receipt of the data set is in the file
rev = [(h, li) for h in rcs for li in rc_swaps(h) if (h, li) not in {(s["tx_hash"], s["log_index"]) for s in sw}] if False else None
have = {(s["tx_hash"], s["log_index"]) for s in sw}; rev = [(h, li) for h in rcs if hx(txs[h]["blockNumber"]) >= KEY_BLOCK for li in rc_swaps(h) if (h, li) not in have]
print("Swap events of WGNK pools in receipts (block >= T0) that are NOT in the file:", len(rev), rev[:3])
# modify liquidity
v4m = pd.read_parquet(W + "eth/v4_modify.parquet"); m_post = set(v4m[v4m.block_number >= KEY_BLOCK].tx_hash)
mt = set(ev["modify_liquidity_txs"]); print("modify_liquidity_txs:", len(mt), "| equal to v4_modify.parquet txs from T0:", mt == m_post, len(m_post), "| events:", int((v4m.block_number >= KEY_BLOCK).sum()), "| all in receipts:", all(h in rcs for h in mt))
cp = ev["v3_collect_protocol"]; print("v3_collect_protocol:", len(cp), "events,", len({c["tx_hash"] for c in cp}), "txs | in tx set:", sum(c["tx_hash"] in txs for c in cp), "| USDT sum:", sum(int(c["amount1"]) for c in cp) / 1e6, "| WGNK sum:", sum(int(c["amount0"]) for c in cp))
# cross-check with two earlier, separately collected lists (not part of the package)
for name, path, kt, kl in (("author's evidence t2_v4_swaps.csv", EV + "evidence/t2_v4_swaps.csv", "tx_hash", "log_index"), ("v0.2->v0.3 reviewer's s13_v4_swaps_chain.csv", EV + "independent_review/s13_v4_swaps_chain.csv", "tx", "log")):
    if os.path.exists(path):
        t = pd.read_csv(path); t = t[(t.block >= KEY_BLOCK) & (t.block <= END_BLOCK)]; k = set(zip(t[kt], t[kl].astype(int)))
        print(f"  cross-check with {name}: {len(k)} events in T0..T2 | only there: {len(k - have)} | only in the package file: {len(have - k)}")
print("== B. the three added transactions")
new = [h for h in txs if h not in btxs]; exp = ["0xabfee62711e1529dc37a53b2125d1070f686715b48153c3bc6631ff511cbd997", "0x3f28c4a799e8d6ff86b0821f83d587250e6af3b90252e81b36d7d0fabfa1f868", "0xbc4ac79f5078977119bf260e03abaabcd04fad2b7007c19534ce51841a001b1d"]
print("post_txs:", len(btxs), "->", len(txs), "| new:", len(new), "| new == the three of TZ-15:", set(new) == set(exp), "| removed:", len([h for h in btxs if h not in txs]))
print("at the end of post_txs:", list(txs)[-3:] == new, "| at the end of post_receipts:", list(rcs)[-3:] == new, "| receipts new set same:", {h for h in rcs if h not in brcs} == set(new), "| in post_internal:", [h in ints for h in new], "| internal new keys:", sorted(set(ints) - set(bints)) == sorted(new), "internal lens:", [len(ints[h] or []) for h in new])
print("old entries unchanged: txs", all(txs[h] == btxs[h] for h in btxs), "| receipts", all(rcs[h] == brcs[h] for h in brcs), "| internal", all(ints.get(h) == bints[h] for h in bints), "| key order of old entries kept:", list(txs)[:len(btxs)] == list(btxs), list(rcs)[:len(brcs)] == list(brcs))
print("block_ts:", len(bbts), "->", len(bts), "new:", sorted(set(bts) - set(bbts)), "old unchanged:", all(bts[k] == bbts[k] for k in bbts), "| block_miner:", len(bminer), "->", len(miner), "new:", sorted(set(miner) - set(bminer)), "old unchanged:", all(miner[k] == bminer[k] for k in bminer))
tok = {p_: t for p_, t in v4x["tokens"].items()}
tr = pd.read_parquet(W + "eth/wgnk_transfers.parquet"); trtx = set(tr.tx_hash)
for h in new:
    t, r = txs[h], rcs[h]; b = hx(t["blockNumber"])
    okh = (r.get("from") == t.get("from"), r.get("to") == t.get("to"), hx(r.get("status", "0x1")) == 1, sorted(r.keys()) == sorted(next(iter(brcs.values())).keys()), sorted(t.keys()) == sorted(next(iter(btxs.values())).keys()), [hx(lg["logIndex"]) for lg in r["logs"]] == sorted(hx(lg["logIndex"]) for lg in r["logs"]))
    wg = [lg for lg in r["logs"] if lg["address"] == WGNK]
    legs = []
    for li, (bb_, pid, snd, a0, a1) in sorted(rc_swaps(h).items()):
        p = pools[pid]; w, o, ot = (int(a0), int(a1), p["currency1"]) if p["currency0"] == WGNK else (int(a1), int(a0), p["currency0"])
        sym, dec = tok[ot]["symbol"], tok[ot]["decimals"]; legs.append(f"{'buys' if w > 0 else 'sells'} {abs(w) / 1e9:.9f} WGNK {'for' if w > 0 else '->'} {abs(o) / 10 ** dec:.6f} {sym} (pool {pid[:10]})")
    print(f"  {h[:12]} block {b} window {'A' if b <= T1_BLOCK else 'B'} from/to/status/receipt fields/tx fields/log order ok {okh} | block_ts {bts.get(str(b))} miner {'yes' if str(b) in miner else 'NO'} | WGNK token logs: {len(wg)} | in wgnk_transfers: {h in trtx} | logs {len(r['logs'])} | from {t['from']}")
    for l in legs: print("      ", l)
print("every block of the tx set has ts and miner:", all(str(hx(t["blockNumber"])) in bts and str(hx(t["blockNumber"])) in miner for t in txs.values() if hx(t["blockNumber"]) >= KEY_BLOCK), "| txs == receipts keys:", set(txs) == set(rcs), "| internal keys cover txs:", len(set(txs) - set(ints)))
print("== C. v4_swaps_before_attack.json.gz")
ps = pre["swaps"]; KEY_TS = int(bts[str(HACK)]) - 12 * (HACK - KEY_BLOCK); lo, hi = KEY_TS - 86400, KEY_TS
print("swaps:", len(ps), "| pools:", collections.Counter(s["pool_id"] for s in ps), "| window_ts in file:", pre["window_ts"], "== [T0-86400, T0]:", pre["window_ts"] == [lo, hi], "| blocks_scanned:", pre["blocks_scanned"], "| pools_queried:", pre["pools_queried"] if not isinstance(pre["pools_queried"], list) else len(pre["pools_queried"]))
p = pools[ps[0]["pool_id"]]; print("pool currencies:", tok[p["currency0"]]["symbol"], "/", tok[p["currency1"]]["symbol"], "created in block", p["block"], "fee", p["fee"])
print("ts inside [T0-86400, T0):", all(lo <= s["ts"] < hi for s in ps), min(s["ts"] for s in ps) - lo, hi - max(s["ts"] for s in ps), "| blocks inside scanned range and < T0:", all(pre["blocks_scanned"][0] <= s["block"] <= pre["blocks_scanned"][1] and s["block"] < KEY_BLOCK for s in ps),
      "| ts on the 12-second slot grid:", all((hi - s["ts"]) % 12 == 0 for s in ps), "| slots >= blocks to T0:", all((hi - s["ts"]) // 12 >= KEY_BLOCK - s["block"] for s in ps), "| missed slots range:", (min((hi - s["ts"]) // 12 - (KEY_BLOCK - s["block"]) for s in ps), max((hi - s["ts"]) // 12 - (KEY_BLOCK - s["block"]) for s in ps)),
      "| block order == ts order:", [s["block"] for s in sorted(ps, key=lambda s: (s["ts"], s["log_index"]))] == sorted(s["block"] for s in ps), "| same block same ts:", all(len({s["ts"] for s in ps if s["block"] == b}) == 1 for b in {s["block"] for s in ps}))
print("unique (tx, log_index):", len({(s["tx_hash"], s["log_index"]) for s in ps}), "| every swap has eth_usd > 0:", all(isinstance(s.get("eth_usd"), (int, float)) and s["eth_usd"] > 0 for s in ps), "| eth_usd range:", min(s["eth_usd"] for s in ps), max(s["eth_usd"] for s in ps), "| same block same price:", all(len({s["eth_usd"] for s in ps if s["block"] == b}) == 1 for b in {s["block"] for s in ps}),
      "| amounts of opposite sign:", all(int(s["amount0"]) * int(s["amount1"]) < 0 for s in ps))
px = [abs(int(s["amount0"])) / 1e18 * s["eth_usd"] / (abs(int(s["amount1"])) / 1e9) for s in ps]
print("price per swap USD/WGNK: min %.6f max %.6f" % (min(px), max(px)), "| WGNK", sum(abs(int(s["amount1"])) for s in ps) / 1e9, "| ETH", sum(abs(int(s["amount0"])) for s in ps) / 1e18)
# the scanned range covers the window: the first block of the window cannot be below T0 - 7200
print("scan starts", KEY_BLOCK - pre["blocks_scanned"][0], "blocks before T0 (24 h = 7200 slots at most) -> window start covered:", KEY_BLOCK - pre["blocks_scanned"][0] >= 7200, "| scan ends at", pre["blocks_scanned"][1], "(T0-1 =", KEY_BLOCK - 1, ")")
for name, path, kt in (("author's evidence p0_v4_swaps_24h_before_attack.csv", EV + "evidence/p0_v4_swaps_24h_before_attack.csv", "tx_hash"), ("reviewer's s33_p0_v4_swaps.csv", EV + "independent_review/s33_p0_v4_swaps.csv", "tx")):
    if os.path.exists(path):
        t = pd.read_csv(path, dtype=str); a = sorted((r[kt], int(r["block"]), int(r["ts"]), str(abs(int(r["swapper_other_raw"] if "swapper_other_raw" in t.columns else r["other_raw"])))) for _, r in t.iterrows()); m = sorted((s["tx_hash"], s["block"], s["ts"], str(abs(int(s["amount0"])))) for s in ps)
        print(f"  cross-check with {name}: rows {len(a)} | identical (tx, block, ts, ETH amount): {a == m}", end="")
        if "eth_usd_chainlink" in t.columns: print(" | identical eth_usd:", sorted((r[kt], float(r["eth_usd_chainlink"])) for _, r in t.iterrows()) == sorted((s["tx_hash"], s["eth_usd"]) for s in ps))
        else: print(" | max |usd - mine|:", max(abs(float(r["usd"]) - next(abs(int(s["amount0"])) / 1e18 * s["eth_usd"] for s in ps if s["tx_hash"] == r[kt] and str(abs(int(s["amount0"]))) == str(abs(int(r["other_raw"])))) ) for _, r in t.iterrows()))
p2 = EV + "independent_review/s30_ethusd_pre.json"
if os.path.exists(p2):
    e2 = json.load(open(p2)); print("  cross-check ETH/USD with reviewer's s30_ethusd_pre.json: blocks in both", len({str(s['block']) for s in ps} & set(e2)), "of", len({s['block'] for s in ps}), "| differing prices:", sum(1 for s in ps if str(s["block"]) in e2 and abs(e2[str(s["block"])] - s["eth_usd"]) > 1e-9))
p3 = EV + "independent_review/s13_v4_swaps_chain.csv"
if os.path.exists(p3):
    t = pd.read_csv(p3); t = t[t.block < KEY_BLOCK]; k = set(zip(t.tx, t.log.astype(int))); mine_k = {(s["tx_hash"], s["log_index"]) for s in ps}
    extra = t[[x not in mine_k for x in zip(t.tx, t.log.astype(int))]]
    print("  reviewer's chain list before T0:", len(t), "events | in the file:", len(k & mine_k), "| only in reviewer's list:", len(k - mine_k), "blocks", sorted(extra.block.unique())[:10], "| only in the file:", len(mine_k - k))
    p4 = EV + "independent_review/s17_pre_block_ts.json"
    if os.path.exists(p4) and len(extra):
        t4 = json.load(open(p4)); print("     ts of those blocks (window starts at %d):" % lo, {int(b): (t4.get(str(int(b))), (int(t4[str(int(b))]) < lo) if str(int(b)) in t4 else None) for b in sorted(extra.block.unique())[:10]})
# p0
from fractions import Fraction as F
from decimal import Decimal
s3 = pd.read_parquet(W + "db/swaps.parquet"); s3["ts"] = s3.block_time.map(lambda t: int(t.timestamp())); m3 = s3[(s3.pool_version == "v3") & (s3.ts >= lo) & (s3.ts < hi)]
u3 = sum((F(Decimal(str(x))) for x in m3.usd_value), F(0)); w3 = sum((F(Decimal(str(x))) for x in m3.amount_wgnk), F(0))
u4 = sum((F(abs(int(s["amount0"])), 10 ** 18) * F(Decimal(repr(s["eth_usd"]))) for s in ps), F(0)); w4 = sum((F(abs(int(s["amount1"])), 10 ** 9) for s in ps), F(0))
meta = json.load(open(W + "meta.json"))
print("p0 (exact rational arithmetic -> float):", repr(float((u3 + u4) / (w3 + w4))), "== 0.1427372322301924:", float((u3 + u4) / (w3 + w4)) == 0.1427372322301924, "| v3 part:", repr(float(u3 / w3)), "== meta p0_vwap24h:", float(u3 / w3) == meta["p0_vwap24h"], "| v3 swaps", len(m3), "pools", m3.pool_id.nunique(), "usd", float(u3), "wgnk", float(w3), "| v4 usd", float(u4), "wgnk", float(w4), "vwap", float(u4 / w4), "| v4 share of usd:", float(u4 / (u3 + u4)))
print("v3 swaps by block boundary: first ts - window start =", int(m3.ts.min()) - lo, "| last before T0:", hi - int(m3.ts.max()), "| v3 swaps in [T0-86400-600, T0-86400):", int(((s3.pool_version == "v3") & (s3.ts >= lo - 600) & (s3.ts < lo)).sum()), "| swaps with block < T0 but ts >= T0:", int(((s3.block_number < KEY_BLOCK) & (s3.ts >= hi)).sum()), "| amount_wgnk <= 0 in window:", int((m3.amount_wgnk.astype(float) <= 0).sum()), "| tx_status != 1:", int((m3.tx_status != 1).sum()))
print("meta.json identical to baseline:", open(W + "meta.json").read() == open(B + "meta.json").read(), "| return.json identical:", open(W + "return.json").read() == open(B + "return.json").read(), "| extra.json identical:", open(W + "extra.json").read() == open(B + "extra.json").read())
