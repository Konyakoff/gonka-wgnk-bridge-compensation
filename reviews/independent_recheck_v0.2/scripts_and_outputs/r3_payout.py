import sys, json, collections, pickle; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, numpy as np
from lib import *
from r3_engine import *
from pay import k_of
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 500)
D = Data(); SNAP, HACK = 26443612, 26443613
meta = D.meta; P0 = meta["p0_vwap24h"]; END = int(meta["s_end_block"]); px_snap = D.price(SNAP)
ETH_NOW = json.load(open(R + "return.json"))["eth_usd_now"]
rows = pickle.load(open("/out/r3_engine_rows.pkl", "rb"))
# --- balances from the transfer log
tr = pd.read_parquet(R + "eth/wgnk_transfers.parquet")
def bal(upto):
    b = collections.defaultdict(int)
    for f, to, v in tr.loc[tr.block_number <= upto, ["from_addr", "to_addr", "value_raw"]].itertuples(index=False):
        b[f] -= int(v); b[to] += int(v)
    return {a: v / 1e9 for a, v in b.items() if a != ZERO}
skip = INFRA | set(D.v3pools) | {PM}
b0 = {a: v for a, v in bal(SNAP).items() if a not in skip}; bend = {a: v for a, v in bal(END).items() if a not in skip}
# --- bridge: burns before the hack not delivered; GNK delivered after the attack start
g = json.load(open(R + "gonka/gonka.json")); be = pd.read_parquet(R + "db/bridge_events.parquet"); burns = be[be.kind == "burn"]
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
# --- liquidity positions (amounts taken from the model table; identical to v0.1)
pos = pd.read_parquet(WORK + "/model/parquet/lp_positions.parquet")
owner_of = lambda a: OWN_POOLS.get(a, a)                 # owner key: pool -> its creator; everybody else is himself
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
# K weight for LP money drain in window B: all WGNK pool swaps after the warning (v3 + v4), from receipts
num = den = 0.0
for h in D.txs:
    b = D.block(h)
    if b <= T1_BLOCK: continue
    for l in D.pool_legs(h):
        if l["usd"]: num += k_of(float(D.bts[str(b)])) * l["usd"]; den += l["usd"]
kpool = num / den
lpu = collections.defaultdict(lambda: collections.defaultdict(float)); lpw = collections.defaultdict(float); lpw_o = collections.defaultdict(float); lp_any = set()
for r in pos.itertuples(index=False):
    o = (r.owner or "").lower()
    if not o: continue
    e = owner_of(o)
    if r.state == "snap": lpw[e] += float(r.wgnk); lpw_o[o] += float(r.wgnk)       # WGNK of every position counts, also in pairs with an unpriced token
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
    phis = {"v1": 0.0 if nb > 0 else 1.0, "v2": keff if nb > 0 else 1.0, "v3": 1.0}; prev = None; pays = {}
    for v in ("v1", "v2", "v3"):
        ph = phis[v]; q = {t: qty["A"][e][t] + ph * qty["B"][e][t] for t in CUR}; u = {t: usd["A"][e][t] + ph * usd["B"][e][t] for t in CUR}; m = sum(u.values())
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
    # split by address (only the two pool pairs have more than one address)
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
                 lp_w=lpw_o[a] if len(mem) > 1 else lpw[e], honest=(b0.get(a, 0.0) + pend.get(a, 0.0) + lpw_o[a]) if len(mem) > 1 else honest, net_a=na, net_b=nb, phi2=phis["v2"], has_b=has_b,
                 active=abs(b0e) + abs(pe) + abs(lpw[e]) + abs(lpu[e]["snap"]) + ntx[e] + abs(gc) + abs(sum(bend.get(x, 0.0) for x in mem)) > 1e-9)
        for v in pays:
            for k in PAYK: d[f"{v}_{k.lower()}"] = part[a][v][k]
            money = sum(part[a][v][k] * (ETH_NOW if k == "ETH" else 1.0) for k in CUR)
            d[f"{v}_value"] = part[a][v]["gnk"] * P0 + money; d[f"{v}_paid"] = (not is_h) and (part[a][v]["gnk"] > 0.5 or money > 0.01)
        out[a] = d
mine = pd.DataFrame(out.values()).set_index("address"); mine.to_csv("/out/r3_my_register.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
act = set(mine[mine.active].index)
print("register addresses:", len(reg), "| my active addresses:", len(act), "| only register:", sorted(set(reg.index) - act)[:10], "| only mine:", sorted(act - set(reg.index))[:10], "kpool", kpool)
cells = ok = 0; bad = []
for a in reg.index:
    for v in ("v1", "v2", "v3"):
        for k in ("gnk", "usdt", "usdc", "dai", "eth"):
            cells += 1; x = float(reg.at[a, f"{v}_{k}"]); y = float(mine.at[a, f"{v}_{k}"]) if a in mine.index else 0.0
            if abs(x - y) <= 1e-6: ok += 1
            else: bad.append((a, v, k, y, x))
print("PAYOUT CELLS:", cells, "match:", ok, "mismatch > 1e-6:", len(bad), "max abs diff over all cells:", max(abs(float(reg.at[a, f'{v}_{k}']) - float(mine.at[a, f'{v}_{k}'])) for a in reg.index for v in ("v1", "v2", "v3") for k in ("gnk", "usdt", "usdc", "dai", "eth")))
for x in bad[:50]: print("  MISMATCH", x)
# other columns
chk = {"b0_wallet_wgnk": "b0_wallet", "b0_pending_burn_wgnk": "pending", "lp_wgnk_before": "lp_w", "honest_wgnk": "honest", "net_a_usd": "net_a", "net_b_usd": "net_b", "phi_option2": "phi2"}
for rc, mc in chk.items():
    d = (reg[rc].astype(float) - mine.loc[reg.index, mc].astype(float)).abs(); print(f"  {rc}: max diff {d.max():.3e}, cells > 1e-6: {(d > 1e-6).sum()}", list(d[d > 1e-6].index[:5]))
print("  category mismatches:", [(a, reg.at[a, "category"], mine.at[a, "category"]) for a in reg.index if reg.at[a, "category"] != mine.at[a, "category"]][:20])
print("  traded_after_warning mismatches:", sum(bool(reg.at[a, "traded_after_warning"]) != bool(mine.at[a, "has_b"]) for a in reg.index))
for v in ("v1", "v2", "v3"):
    print(f"  {v}_paid mismatches:", sum(bool(reg.at[a, f"{v}_paid"]) != bool(mine.at[a, f"{v}_paid"]) for a in reg.index), "| value_usd max diff:", (reg[f"{v}_value_usd"] - mine.loc[reg.index, f"{v}_value"]).abs().max(),
          "| paid:", int(mine.loc[reg.index, f"{v}_paid"].sum()), "| totals mine:", {k: round(float(mine.loc[mine[f"{v}_paid"] & mine.index.isin(reg.index), f"{v}_{k}"].sum()), 6) for k in ("gnk", "usdt", "usdc", "dai", "eth")})
print("  owner_group/group_size:", reg.group_size.value_counts().to_dict(), "owner mismatch:", [(a, reg.at[a, "owner_group"], mine.at[a, "owner"]) for a in reg.index if reg.at[a, "group_size"] > 1])
