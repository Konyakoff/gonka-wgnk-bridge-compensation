"""Item 1b: full payout recomputation without the model code (v0.2 reviewer's r3_payout.py adapted) + own p0 (C-20) and own k_pool (C-15).
Inputs not recomputed: liquidity-position amounts (model/lp_positions.csv, byte-identical to the published v0.2)."""
import sys, os, json, gzip, collections, pickle, math; sys.path.insert(0, "/out")
from fractions import Fraction as F
from decimal import Decimal
import pandas as pd
from lib3 import *
from engine3 import OWN_POOLS, HACKERS, INFRA, ZERO, PM, AL
TAG = os.environ.get("TAG", "v03"); OUTTAG = os.environ.get("OUTTAG", TAG); V4PRE = os.environ.get("V4PRE", R + "eth/v4_swaps_before_attack.json.gz"); P0_MODE = os.environ.get("P0", "all")       # all = v3 + v4 (C-20); meta = published v0.2 value
WARN_TS = 1795047847; LADDER = ((1795052141, 0.5), (1795089780, 0.25), (WARN_TS + 86400, 0.125))
def k_of(ts):
    if ts <= WARN_TS: return 1.0
    for u, k in LADDER:
        if ts <= u: return k
    return 0.0
D = Data(); SNAP, HACK = 26443612, 26443613
meta = D.meta; END = int(meta["s_end_block"]); px_snap = D.price(SNAP)
ETH_NOW = json.load(open(R + "return.json"))["eth_usd_now"]
# ---------- p0 (C-20): my own computation from raw trades
KEY_TS = int(D.bts[str(HACK)]) - 12 * (HACK - KEY_BLOCK)           # 6 slots before the hack block; checked against swaps.parquet below
sw = pd.read_parquet(R + "db/swaps.parquet"); sw["ts"] = (sw.block_time.astype("int64") // 10 ** 9) if str(sw.block_time.dtype).endswith("ns, UTC]") else sw.block_time.map(lambda t: int(t.timestamp()))
sw["ts"] = sw.block_time.map(lambda t: int(t.timestamp()))
ref = sw[(sw.block_number > KEY_BLOCK - 40) & (sw.block_number < KEY_BLOCK + 40)].drop_duplicates("block_number")
slot_ok = all(int(r.ts) - KEY_TS == 12 * (int(r.block_number) - KEY_BLOCK) for r in ref.itertuples())
p0info = {"KEY_TS": KEY_TS, "slot_check_blocks": len(ref), "slot_check_ok": bool(slot_ok)}
if P0_MODE == "all":
    m3 = sw[(sw.pool_version == "v3") & (sw.ts >= KEY_TS - 86400) & (sw.ts < KEY_TS)]
    u3 = sum((F(Decimal(str(x))) for x in m3.usd_value), F(0)); w3 = sum((F(Decimal(str(x))) for x in m3.amount_wgnk), F(0))
    v4pre = json.load(gzip.open(V4PRE)); u4 = w4 = F(0); n4 = 0; skipped = 0
    for s in v4pre["swaps"]:
        p = D.v4pools[s["pool_id"]]; a0, a1 = int(s["amount0"]), int(s["amount1"])
        w, o, ot = (a0, a1, p["currency1"]) if p["currency0"] == WGNK else (a1, a0, p["currency0"])
        if not (KEY_TS - 86400 <= int(s["ts"]) < KEY_TS): skipped += 1; continue
        if ot in (ZERO, WETH): u = F(abs(o), 10 ** 18) * F(Decimal(repr(float(s["eth_usd"]))))
        elif ot in (USDT, USDC): u = F(abs(o), 10 ** 6)
        elif ot == DAI: u = F(abs(o), 10 ** 18)
        else: skipped += 1; continue
        u4 += u; w4 += F(abs(w), 10 ** 9); n4 += 1
    P0 = float((u3 + u4) / (w3 + w4))
    p0info.update(n_v3=len(m3), usd_v3=float(u3), wgnk_v3=float(w3), p0_v3=float(u3 / w3), n_v4=n4, usd_v4=float(u4), wgnk_v4=float(w4), p0_v4=float(u4 / w4), skipped_v4=skipped, p0=P0,
                  v3_other_versions_in_window=int(((sw.pool_version != "v3") & (sw.ts >= KEY_TS - 86400) & (sw.ts < KEY_TS)).sum()))
else:
    P0 = meta["p0_vwap24h"]; p0info["p0"] = P0
print("P0:", json.dumps(p0info))
rows = pickle.load(open(f"/out/rows_{TAG}.pkl", "rb"))
# ---------- balances from the transfer log
tr = pd.read_parquet(R + "eth/wgnk_transfers.parquet")
def bal(upto):
    b = collections.defaultdict(int)
    for f, to, v in tr.loc[tr.block_number <= upto, ["from_addr", "to_addr", "value_raw"]].itertuples(index=False):
        b[f] -= int(v); b[to] += int(v)
    return {a: v / 1e9 for a, v in b.items() if a != ZERO}
skip = INFRA | set(D.v3pools) | {PM}
b0 = {a: v for a, v in bal(SNAP).items() if a not in skip}; bend = {a: v for a, v in bal(END).items() if a not in skip}
# ---------- bridge: burns before the hack not delivered; GNK delivered after the attack start
g = json.load(gzip.open(R + "gonka/gonka.json.gz")); be = pd.read_parquet(R + "db/bridge_events.parquet"); burns = be[be.kind == "burn"]
bb = collections.defaultdict(list)
for r in burns.itertuples(): bb[int(r.block_number)].append(r)
pend, cred = collections.defaultdict(float), collections.defaultdict(float)
for x in g["bridge_transactions"]:
    if x["contractAddress"].lower() != WGNK: continue
    blk, amt = int(x["blockNumber"]), float(x["amount"]) / 1e9
    own = next(((c.origin_eoa or c.from_addr or "").lower() for c in bb.get(blk, []) if abs(float(c.amount_wgnk) - amt) < 1e-6), None)
    if not own: continue
    if x["status"] == "BRIDGE_PENDING" and blk < HACK: pend[own] += amt
    if x["status"] == "BRIDGE_COMPLETED" and blk >= KEY_BLOCK: cred[own] += amt
# ---------- liquidity positions (amounts from the model table)
pos = pd.read_csv(WORKDIR + "/model/lp_positions.csv", keep_default_na=False)
owner_of = lambda a: OWN_POOLS.get(a, a)
qty = {w: collections.defaultdict(lambda: collections.defaultdict(float)) for w in "AB"}; usd = {w: collections.defaultdict(lambda: collections.defaultdict(float)) for w in "AB"}
ausd = {w: collections.defaultdict(lambda: collections.defaultdict(float)) for w in "AB"}
wk, ws = collections.defaultdict(float), collections.defaultdict(float); st = collections.defaultdict(lambda: collections.defaultdict(float)); ntx = collections.defaultdict(int)
for r in rows:
    w = "A" if r["block"] <= T1_BLOCK else "B"; e = owner_of(r["address"]); out_i = 0.0; d_usd = 0.0
    for k, v in r["tok"].items():
        u = -v * (r["eth_usd"] if k == "ETH" else 1.0); d_usd -= u
        qty[w][e][k] += -v; usd[w][e][k] += u; ausd[w][r["address"]][k] += u
        if u > 0: out_i += u
    if w == "B" and out_i > 0: ws[e] += out_i; wk[e] += k_of(r["ts"]) * out_i
    p = w.lower(); ntx[e] += 1; st[e][p + "_n"] += 1
    if r["is_lp"]: st[e][p + "_lp_usd"] += abs(d_usd)
    elif abs(d_usd) >= 0.01:
        if r["d_wgnk"] > 0: st[e][p + "_w_in"] += r["d_wgnk"]
        elif r["d_wgnk"] < 0: st[e][p + "_w_out"] += -r["d_wgnk"]
        if d_usd < 0: st[e][p + "_usd_out"] += -d_usd
        else: st[e][p + "_usd_in"] += d_usd
# ---------- k_pool (C-15): (a) all WGNK pool swaps after the warning read from the receipts of the transaction set;
#            (b) independent of the transaction set: v3 from swaps.parquet + v4 from the completeness reference v4_swap_events.json.gz
num = den = 0.0; legs_a = []
for h in D.txs:
    b = D.block(h)
    if b <= T1_BLOCK: continue
    for l in D.pool_legs(h):
        if l["usd"]: num += k_of(float(D.bts[str(b)])) * l["usd"]; den += l["usd"]; legs_a.append((h, l["li"]))
kpool = num / den
numb = denb = 0.0; nb3 = nb4 = 0
for r in sw[(sw.block_number > T1_BLOCK) & (sw.block_number <= END) & (sw.pool_version == "v3")].itertuples():
    u = float(r.usd_value); numb += k_of(r.ts) * u; denb += u; nb3 += 1
if os.path.exists(R + "eth/v4_swap_events.json.gz"):
    ev = json.load(gzip.open(R + "eth/v4_swap_events.json.gz"))
    for s in ev["swap"]:
        if int(s["block"]) <= T1_BLOCK: continue
        p = D.v4pools[s["pool_id"]]; a0, a1 = int(s["amount0"]), int(s["amount1"])
        o, ot = (a1, p["currency1"]) if p["currency0"] == WGNK else (a0, p["currency0"])
        u = D._usd(ot, o, D.price(int(s["block"])))
        if u: numb += k_of(float(D.bts[str(s["block"])])) * u; denb += u; nb4 += 1
    print(f"k_pool from receipts: {kpool!r} ({len(legs_a)} priced legs) | from swaps.parquet v3 ({nb3}) + v4_swap_events ({nb4} priced): {numb / denb!r} | diff {kpool - numb / denb:.3e}")
else: print(f"k_pool from receipts: {kpool!r} ({len(legs_a)} priced legs)")
lpu = collections.defaultdict(lambda: collections.defaultdict(float)); lpw = collections.defaultdict(float); lpw_o = collections.defaultdict(float); lp_any = set()
for r in pos.itertuples(index=False):
    o = (r.owner or "").lower()
    if not o: continue
    e = owner_of(o)
    if r.state == "snap": lpw[e] += float(r.wgnk); lpw_o[o] += float(r.wgnk)
    if r.money_token not in AL: continue
    k = AL[r.money_token]; amt = float(r.money_amount); u = amt * (px_snap if k == "ETH" else 1.0); lp_any.add(e)
    lpu[e][r.state] += u
    for w, sgn in {"snap": (("A", 1),), "t1": (("A", -1), ("B", 1)), "end": (("B", -1),)}[r.state]:
        qty[w][e][k] += sgn * amt; usd[w][e][k] += sgn * u; ausd[w][o][k] += sgn * u
for e, s in lpu.items():
    dr = s["t1"] - s["end"]
    if dr > 0: ws[e] += dr; wk[e] += kpool * dr
CUR = ("USDT", "USDC", "DAI", "ETH"); PAYK = ("gnk",) + CUR
addr_all = set(b0) | set(bend) | set(pend) | set(cred) | {r["address"] for r in rows} | {(r.owner or "").lower() for r in pos.itertuples() if r.owner}
members = collections.defaultdict(set)
for a in addr_all: members[owner_of(a)].add(a)
for p_, c_ in OWN_POOLS.items(): members[c_] |= {p_, c_}
out = {}
for e, mem in members.items():
    b0e = sum(b0.get(a, 0.0) for a in mem); pe = sum(pend.get(a, 0.0) for a in mem); honest = b0e + pe + lpw[e]; gc = sum(cred.get(a, 0.0) for a in mem)
    is_h = bool(mem & HACKERS)
    na, nb = sum(usd["A"][e].values()), sum(usd["B"][e].values()); keff = wk[e] / ws[e] if ws[e] > 0 else 0.0
    phis = {"v1": 0.0 if nb > 0 else 1.0, "v2": keff if nb > 0 else 1.0, "v3": 1.0}; prev = None; pays = {}; ms = {}
    for v in ("v1", "v2", "v3"):
        ph = phis[v]; q = {t: qty["A"][e][t] + ph * qty["B"][e][t] for t in CUR}; u = {t: usd["A"][e][t] + ph * usd["B"][e][t] for t in CUR}; m = sum(u.values()); ms[v] = m
        pay = {k: 0.0 for k in PAYK}
        if not is_h:
            if m > 0.005:
                pu = sum(x for x in u.values() if x > 0); f = m / pu if pu > 0 else 0.0
                for t in CUR:
                    if u[t] > 0: pay[t] = q[t] * f
                pay["gnk"] = max(0.0, honest - gc)
            else: pay["gnk"] = max(0.0, honest + m / P0 - gc)
        if prev:
            for k in PAYK: pay[k] = max(pay[k], prev[k])
        pays[v] = pay; prev = pay
    s = st[e]; had = b0e + pe > 1e-6; lp = lpw[e] + lpu[e]["snap"] > 1e-6 or s["a_lp_usd"] > 0.01
    bought, sold = s["a_w_in"] > 1e-9 and s["a_usd_out"] > 0.005, s["a_w_out"] > 1e-9 and s["a_usd_in"] > 0.005
    if is_h: cat = "hacker"
    elif lp: cat = "lp"
    elif had: cat = "holder" if not bought and not sold else ("holder_sold" if sold and not bought else "holder_traded")
    elif not bought and not sold: cat = "b_only" if s["b_usd_out"] + s["b_usd_in"] > 0.01 else "transfers"
    elif bought and not sold: cat = "buyer"
    else: cat = "trader_loss" if na > 0.005 else "trader_profit"
    has_b = bool(s["b_n"] > 0 or abs(lpu[e]["t1"] - lpu[e]["end"]) > 0.01)
    mem = sorted(mem)
    part = {a: {v: {k: 0.0 for k in PAYK} for v in pays} for a in mem}
    if len(mem) == 1: part[mem[0]] = pays
    else:
        hon = {a: b0.get(a, 0.0) + pend.get(a, 0.0) + lpw_o[a] for a in mem}; root = min(mem)
        for v in pays:
            ph = phis[v]; o_ = {a: {t: ausd["A"][a][t] + ph * ausd["B"][a][t] for t in CUR} for a in mem}
            for k in PAYK:
                w = {a: max(0.0, hon[a]) for a in mem} if k == "gnk" else {a: max(0.0, o_[a][k]) for a in mem}
                if k != "gnk" and sum(w.values()) <= 0: w = {a: max(0.0, sum(o_[a].values())) for a in mem}
                if sum(w.values()) <= 0: w = {a: 1.0 if a == root else 0.0 for a in mem}
                tw = sum(w.values())
                for a in mem: part[a][v][k] = pays[v][k] * w[a] / tw
            val = {a: part[a][v]["gnk"] * P0 + sum(part[a][v][k] * (ETH_NOW if k == "ETH" else 1.0) for k in CUR) for a in mem}; top = max(val, key=val.get)
            for a in mem:
                money = sum(part[a][v][k] * (ETH_NOW if k == "ETH" else 1.0) for k in CUR)
                if a != top and part[a][v]["gnk"] <= 0.5 and money <= 0.01:
                    for k in PAYK: part[top][v][k] += part[a][v][k]; part[a][v][k] = 0.0
    for a in mem:
        d = dict(address=a, owner=e, n_addr=len(mem), is_hacker=is_h, category=cat, b0_wallet=b0.get(a, 0.0) if len(mem) > 1 else b0e, pending=pend.get(a, 0.0) if len(mem) > 1 else pe,
                 lp_w=lpw_o[a] if len(mem) > 1 else lpw[e], honest=(b0.get(a, 0.0) + pend.get(a, 0.0) + lpw_o[a]) if len(mem) > 1 else honest, credited=gc, net_a=na, net_b=nb, phi2=phis["v2"], has_b=has_b,
                 m_v1=ms["v1"], m_v2=ms["v2"], m_v3=ms["v3"], lp_b_loss=max(0.0, lpu[e]["t1"] - lpu[e]["end"]),
                 active=abs(b0e) + abs(pe) + abs(lpw[e]) + abs(lpu[e]["snap"]) + ntx[e] + abs(gc) + abs(sum(bend.get(x, 0.0) for x in mem)) > 1e-9)
        for v in pays:
            for k in PAYK: d[f"{v}_{k.lower()}"] = part[a][v][k]
            money = sum(part[a][v][k] * (ETH_NOW if k == "ETH" else 1.0) for k in CUR)
            d[f"{v}_value"] = part[a][v]["gnk"] * P0 + money; d[f"{v}_paid"] = (not is_h) and (part[a][v]["gnk"] > 0.5 or money > 0.01)
        out[a] = d
mine = pd.DataFrame(out.values()).set_index("address"); mine.to_csv(f"/out/my_register_{OUTTAG}.csv")
json.dump({"p0": P0, "p0info": p0info, "kpool": kpool, "kpool_b": (numb / denb) if denb else None}, open(f"/out/my_params_{OUTTAG}.json", "w"), indent=1)
reg = pd.read_csv(WORKDIR + "/registers/register_detailed.csv").set_index("payee_eth_address")
act = set(mine[mine.active].index)
print("register addresses:", len(reg), "| my active addresses:", len(act), "| only register:", sorted(set(reg.index) - act)[:10], "| only mine:", sorted(act - set(reg.index))[:10])
cells = ok = 0; bad = []; mx = 0.0
for a in reg.index:
    for v in ("v1", "v2", "v3"):
        for k in ("gnk", "usdt", "usdc", "dai", "eth"):
            cells += 1; x = float(reg.at[a, f"{v}_{k}"]); y = float(mine.at[a, f"{v}_{k}"]) if a in mine.index else 0.0
            mx = max(mx, abs(x - y))
            if abs(x - y) <= 1e-6: ok += 1
            else: bad.append((a, v, k, y, x))
print("PAYOUT CELLS:", cells, "match within 1e-6:", ok, "mismatch:", len(bad), "max abs diff:", mx)
for x in bad[:60]: print("  MISMATCH addr %s option %s cur %s mine %r theirs %r" % x)
pd.DataFrame(bad, columns=["address", "option", "currency", "mine", "theirs"]).to_csv(f"/out/mismatches_{OUTTAG}.csv", index=False)
chk = {"b0_wallet_wgnk": "b0_wallet", "b0_pending_burn_wgnk": "pending", "lp_wgnk_before": "lp_w", "honest_wgnk": "honest", "net_a_usd": "net_a", "net_b_usd": "net_b", "phi_option2": "phi2"}
for rc, mc in chk.items():
    d = (reg[rc].astype(float) - mine.loc[reg.index, mc].astype(float)).abs(); print(f"  {rc}: max diff {d.max():.3e}, cells > 1e-6: {(d > 1e-6).sum()}", list(d[d > 1e-6].index[:5]))
print("  category mismatches:", [(a, reg.at[a, "category"], mine.at[a, "category"]) for a in reg.index if reg.at[a, "category"] != mine.at[a, "category"]][:20])
print("  traded_after_warning mismatches:", sum(bool(reg.at[a, "traded_after_warning"]) != bool(mine.at[a, "has_b"]) for a in reg.index))
nflag = 0
for v in ("v1", "v2", "v3"):
    mm = sum(bool(reg.at[a, f"{v}_paid"]) != bool(mine.at[a, f"{v}_paid"]) for a in reg.index); nflag += mm
    print(f"  {v}_paid mismatches:", mm, "| value_usd max diff:", float((reg[f"{v}_value_usd"] - mine.loc[reg.index, f"{v}_value"]).abs().max()),
          "| paid:", int(mine.loc[reg.index, f"{v}_paid"].sum()), "| totals mine:", {k: round(float(mine.loc[mine[f"{v}_paid"] & mine.index.isin(reg.index), f"{v}_{k}"].sum()), 6) for k in ("gnk", "usdt", "usdc", "dai", "eth")})
print("  paid flags compared:", 3 * len(reg), "mismatches:", nflag)
