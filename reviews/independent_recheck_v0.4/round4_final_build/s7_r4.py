"""Step 7 (R4): what the raw data holds between blocks 26,475,450 and 26,476,573, re-derived without the notes of stage 1.
 1. every raw table: rows / keys added or changed against the first build (00_baseline_v0.4_rc1), and whether each
    changed state value is explained by an event of the new blocks;
 2. the two added transactions: full ledger from the receipts, my journal rows, comparison with the separately collected
    files of the boundary research (<decisions-dir>/11_option3_boundary/raw);
 3. the pool of the sale: position state at the old and the new end block against the Swap event of the sale;
 4. window-B results of the seller and of the liquidity providers, before and after."""
import sys, json, gzip, pickle, collections; sys.path.insert(0, "/out")
from fractions import Fraction as F
import pandas as pd
from lib4 import *
from lib4 import dump
B = "<earlier-build-dir>/data/raw/"; OLD_END, NEW_END = 26475449, 26476573
jz = lambda p: json.load(gzip.open(p))
D = Data()
print("== 1. raw tables: first build -> this build")
for f in ("eth/post_txs.json.gz", "eth/post_receipts.json.gz", "eth/post_internal.json.gz", "eth/block_ts.json.gz", "eth/block_miner.json.gz", "eth/eth_usd.json.gz", "eth/otc_history.json.gz", "eth/twins.json.gz", "eth/v4_swaps_before_attack.json.gz", "eth/wgnk_mint_events.json.gz"):
    a, b = jz(B + f), jz(R + f)
    if isinstance(a, dict) and isinstance(b, dict):
        add = [k for k in b if k not in a]; rem = [k for k in a if k not in b]; chg = [k for k in a if k in b and a[k] != b[k]]
        print(f"  {f}: keys {len(a)} -> {len(b)} | added {len(add)} {add[:4]} | removed {len(rem)} | changed {len(chg)} {chg[:4]}")
    else: print(f"  {f}: equal: {a == b}")
for f, key in (("eth/wgnk_transfers.parquet", ["tx_hash", "log_index"]), ("db/swaps.parquet", ["tx_hash", "log_index"]), ("db/lp_events.parquet", ["tx_hash", "log_index"]), ("eth/v4_modify.parquet", ["tx_hash", "log_index"]),
               ("db/bridge_events.parquet", ["tx_hash", "log_index"]), ("db/bridge_requests_status.parquet", ["tx_hash"]), ("db/pools.parquet", ["pool_id"])):
    a, b = pd.read_parquet(B + f), pd.read_parquet(R + f)
    ka = set(map(tuple, a[key].astype(str).values)); kb = set(map(tuple, b[key].astype(str).values))
    same_old = a.reset_index(drop=True).astype(str).equals(b[b[key].astype(str).apply(tuple, axis=1).isin(ka)].reset_index(drop=True).astype(str)) if f != "db/pools.parquet" else None
    blk = "block_number" if "block_number" in b.columns else None
    new = b[~b[key].astype(str).apply(tuple, axis=1).isin(ka)]
    print(f"  {f}: rows {len(a)} -> {len(b)} | added {len(kb - ka)} | removed {len(ka - kb)} | old rows unchanged: {same_old}" + (f" | blocks of the added rows: {sorted(new[blk].tolist())}" if blk and len(new) else ""))
    if blk: print(f"      rows after block {OLD_END}: {int((b[blk] > OLD_END).sum())} | after block {NEW_END}: {int((b[blk] > NEW_END).sum())}")
# state files
def flat(o, pre=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from flat(v, pre + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from flat(v, pre + "/" + str(i))
    else: yield pre, o
changed_state = {}
for f in ("eth/lp_extra.json.gz", "eth/lp_fees.json.gz", "eth/v4_extra.json.gz"):
    a, b = dict(flat(jz(B + f))), dict(flat(jz(R + f)))
    ch = {k: (a.get(k), b.get(k)) for k in set(a) | set(b) if a.get(k) != b.get(k)}
    not_end = [k for k in ch if "/end" not in k]
    print(f"  {f}: values {len(a)} -> {len(b)} | differing {len(ch)} | of them outside the 'end' state: {len(not_end)} {not_end[:3]}")
    changed_state[f] = ch
ev_a, ev_b = jz(B + "eth/v4_swap_events.json.gz"), jz(R + "eth/v4_swap_events.json.gz")
print("  eth/v4_swap_events.json.gz: blocks claimed", ev_a.get("blocks"), "->", ev_b.get("blocks"), "| swaps", len(ev_a["swap"]), "->", len(ev_b["swap"]), "| donate", len(ev_a["donate"]), "->", len(ev_b["donate"]), "| modify txs", len(ev_a["modify_liquidity_txs"]), "->", len(ev_b["modify_liquidity_txs"]),
      "| pools", len(ev_a["pools_initialize"]), "->", len(ev_b["pools_initialize"]), "| swap events after block", OLD_END, ":", sum(1 for s in ev_b["swap"] if s["block"] > OLD_END), "| old swap list unchanged:", ev_a["swap"] == ev_b["swap"][:len(ev_a["swap"])])
ba, bbn = jz(B + "eth/balances_end.json.gz"), jz(R + "eth/balances_end.json.gz")
chb = [k for k in bbn if ba.get(k) != bbn[k]]
print("  eth/balances_end.json.gz (USDT / USDC of the participants at the end block; not an input of the payout formula): addresses", len(ba), "->", len(bbn), "| changed", len(chb))
fa, fb = jz(B + "eth/forensics.json.gz"), jz(R + "eth/forensics.json.gz")
print("  eth/forensics.json.gz reserves keys:", sorted(fa["reserves"]), "->", sorted(fb["reserves"]), "| WGNK supply at the old and the new end block:", fb["reserves"][str(OLD_END)]["wgnk_supply"], fb["reserves"][str(NEW_END)]["wgnk_supply"])
print("== 2. changed state values by pool / position")
by = collections.defaultdict(list)
for f, ch in changed_state.items():
    for k, (x, y) in sorted(ch.items()): by[(f, k.split("/")[1], k.split("/")[2])].append((k, x, y))
for (f, sec, key), items in sorted(by.items()):
    print(f"  {f} {sec} {key}:")
    for k, x, y in items: print(f"       {k.split('/', 3)[3] if k.count('/') > 2 else k}: {x} -> {y}")
print("== 3. the two added transactions")
new = [h for h in D.txs if D.block(h) > OLD_END]
rows = [r for r in pickle.load(open("/out/rows_rc2.pkl", "rb")) if r["block"] > OLD_END]
for h in new:
    dump(D, h, show_other=True)
    print("  internal transfers:", [(i["from"], i["to"], int(i["value"]) / 1e18) for i in (D.ints.get(h) or [])])
    print("  block time", D.bts[str(D.block(h))], "| fee recipient", D.miner.get(str(D.block(h))), "| ETH/USD bucket", D.block(h) // 25 * 25, D.px.get(D.block(h) // 25 * 25))
    print("  my journal rows:", [(r["address"], r["d_wgnk"], r["tok"], r["via"], r["how"]) for r in rows if r["tx"] == h])
# the separately collected list of transfers and the receipt of the sale
tr = pd.read_parquet(R + "eth/wgnk_transfers.parquet"); mine_t = {(int(r.block_number), r.tx_hash, int(r.log_index), r.from_addr, r.to_addr, int(r.value_raw)) for r in tr[tr.block_number > OLD_END].itertuples()}
bt = json.load(open("<decisions-dir>/11_option3_boundary/raw/wgnk_transfers_freeze_to_publication.json"))
for src, lst in bt["transfers"].items():
    theirs = {(t["block"], t["tx"], t["log_index"], t["from"], t["to"], round(t["wgnk"] * 1e9)) for t in lst if t["block"] <= NEW_END}
    after = [(t["block"], t["wgnk"]) for t in lst if t["block"] > NEW_END]
    print(f"  boundary research, source {src}: transfers in {bt['from_block']}..{NEW_END}: {len(theirs)} | equal to the package's added transfers: {theirs == mine_t} | first transfers after the end block: {after[:2]}")
rc = json.load(open("<decisions-dir>/11_option3_boundary/raw/sale_26476227_receipt.json"))
rc = rc.get("result", rc); rc = rc.get("receipt", rc)
h = "0x4fb63027dbf45379208d58c3e9bbd6cda13db5d03f37a4b4b5a9b48b90438e17"
lg_a = [(l["address"].lower(), [t.lower() for t in l["topics"]], l["data"].lower()) for l in rc["logs"]]; lg_b = [(l["address"].lower(), [t.lower() for t in l["topics"]], l["data"].lower()) for l in D.rcs[h]["logs"]]
print("  receipt of the sale in the boundary research vs post_receipts: logs", len(lg_a), len(lg_b), "| equal:", lg_a == lg_b)
print("== 4. the pool of the sale against the Swap event")
POOL = "0xdbc0edbced03c87a7f287f9949e01c012511f117"
sw = [l for l in D.rcs[h]["logs"] if l["address"] == POOL and l["topics"][0] == T_V3SWAP][0]
a0, a1 = s256(sw["data"][2:66]), s256(sw["data"][66:130]); sp = int(sw["data"][130:194], 16); liq = int(sw["data"][194:258], 16); tick = s256(sw["data"][258:322])
le = jz(R + "eth/lp_extra.json.gz"); le_a = jz(B + "eth/lp_extra.json.gz"); lf, lf_a = jz(R + "eth/lp_fees.json.gz"), jz(B + "eth/lp_fees.json.gz")
print(f"  Swap event: pool received {a0 / 1e9} WGNK, paid {-a1 / 1e6} USDT; price after {sp}, tick {tick}, liquidity in range {liq}")
print("  slot0 of the pool at the new end block:", le["slot0"][POOL]["end"], "| equals the price after the swap:", int(le["slot0"][POOL]["end"]["sqrt_price_x96"]) == sp and le["slot0"][POOL]["end"]["tick"] == tick, "| at the old end block:", le_a["slot0"][POOL]["end"])
pb_a, pb_b = le_a["pool_balances"][POOL]["end"], le["pool_balances"][POOL]["end"]
print("  pool balances old -> new: WGNK", pb_a[WGNK] / 1e9, "->", pb_b[WGNK] / 1e9, f"(change {(pb_b[WGNK] - pb_a[WGNK]) / 1e9}, event {a0 / 1e9})", "| USDT", pb_a[USDT] / 1e6, "->", pb_b[USDT] / 1e6, f"(change {(pb_b[USDT] - pb_a[USDT]) / 1e6}, event {a1 / 1e6})",
      "| equal to the event:", pb_b[WGNK] - pb_a[WGNK] == a0 and pb_b[USDT] - pb_a[USDT] == a1)
pos = pickle.load(open("/out/my_lp_positions.pkl", "rb"))
inr = [r for r in pos if r["pool_id"] == POOL and r["state"] == "end" and r["liquidity"] > 0]
print("  positions of the pool with liquidity at the end block:", [(r["pos"], r["owner"], r["liquidity"], r["tick_lower"], r["tick_upper"], r["in_range"]) for r in inr], "| liquidity in range by the event equals the sum of positions in range:", liq == sum(r["liquidity"] for r in inr if r["in_range"]))
# the position of the only provider in range: old end state (first build raw) vs new end state
import importlib; s2 = None
from s2_lp_funcs import amounts, sqrt_ratio_at_tick
for key in [k for k in lf["v3nft"] if lf["v3nft"][k]["end"] != lf_a["v3nft"].get(k, {}).get("end")]:
    n, o = lf["v3nft"][key]["end"], lf_a["v3nft"][key]["end"]; r = next(x for x in pos if x["pos"] == key and x["state"] == "end")
    spo = int(le_a["slot0"][POOL]["end"]["sqrt_price_x96"])
    o0, o1 = amounts(int(o["liq"]), spo, r["tick_lower"], r["tick_upper"]); n0, n1 = amounts(int(n["liq"]), sp, r["tick_lower"], r["tick_upper"])
    dW = (n0 + int(n["extra0"])) - (o0 + int(o["extra0"])); dU = (n1 + int(n["extra1"])) - (o1 + int(o["extra1"]))
    fee_w = int(n["extra0"]) - int(o["extra0"])
    print(f"  {key} owner {r['owner']}: liquidity {o['liq']} -> {n['liq']}; owed+fees WGNK {int(o['extra0']) / 1e9} -> {int(n['extra0']) / 1e9} (+{fee_w / 1e9}); owed+fees USDT {int(o['extra1']) / 1e6} -> {int(n['extra1']) / 1e6}")
    print(f"      position change: WGNK {float(dW) / 1e9:+.9f}, USDT {float(dU) / 1e6:+.9f} | Swap event: WGNK in {a0 / 1e9}, USDT out {-a1 / 1e6} | WGNK in minus position change (protocol's share of the fee): {(a0 - float(dW)) / 1e9:.9f} = {float((a0 - dW) / a0) * 100:.4f} % of the amount in (1 % fee, 1/6 of it to the protocol = 0.1667 %)")
print("== 5. window-B results before and after (my journal + my positions)")
