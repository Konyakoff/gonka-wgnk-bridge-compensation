"""Step 4: every payout of the register recomputed in exact rational arithmetic, without the model code and without
the model's tables.

Inputs: my own journal of transactions (engine4.py -> rows_rc2.pkl, built from the raw receipts), my own liquidity
positions (s2_lp.py -> my_lp_positions.pkl, built from the raw state files), the raw WGNK transfer log, the raw bridge
log, my own list of the records completed by the upgrade (s3_bridge.py), the raw swaps (p0, the pool coefficient of
option 2), return.json (the ETH price of the valuation) and the two hand-made decision tables of the contract rule
(registers/contract_payee_notes.csv, contract_beneficiaries.csv).

Rules applied (build spec R1-R5 over the rule base v0.4):
  formula F1/F2 (two windows; a gain always enters; a loss of window B enters with phi), G = delivered by the bridge
  (R2: the 8 pre-attack burns completed by the upgrade), window B ends at block 26,476,573 (R4), the contract rule
  without point 6 (R3), one payout threshold 0.01 USD (R5: the GNK part at p0 >= 0.01 USD, or money > 0.01 USD).
Switches (environment) for the 'what if' runs used in the report: THRESH=old, NO_UPGRADE=1, M_STRICT=1, NO_MONOTONE=1."""
import sys, os, json, gzip, collections, pickle; sys.path.insert(0, "/out")
from fractions import Fraction as F
from decimal import Decimal
import pandas as pd
from lib4 import *
from engine4 import OWN_POOLS, HACKERS, INFRA, ZERO, PM
TAG = os.environ.get("OUTTAG", "rc2")
THRESH_OLD = os.environ.get("THRESH") == "old"; NO_UPGRADE = os.environ.get("NO_UPGRADE") == "1"
M_STRICT = os.environ.get("M_STRICT") == "1"; NO_MONOTONE = os.environ.get("NO_MONOTONE") == "1"
END = END_BLOCK; SNAP, HACK = 26443612, 26443613; WARN_TS = 1795047847; KEY_TS = 1795024859
LADDER = ((1795052141, F(1, 2)), (1795089780, F(1, 4)), (WARN_TS + 86400, F(1, 8)))
INFRA_HOLDERS = {"0x9008d19f58aabd9ed0d60971565aa8510560ab41"}      # rule IS1 / C-27: the settlement contract keeps its snapshot balance
def k_of(ts):
    if ts <= WARN_TS: return F(1)
    for u, k in LADDER:
        if ts <= u: return k
    return F(0)
fx = lambda x: F(Decimal(repr(float(x))))
D = Data(); px_snap = fx(D.price(SNAP)); ETH_NOW = fx(json.load(open(R + "return.json"))["eth_usd_now"])
assert int(D.meta["s_end_block"]) == END
# ---------------- p0 from the raw swaps of the 24 hours before the attack
sw = pd.read_parquet(R + "db/swaps.parquet"); sw["ts"] = sw.block_time.map(lambda t: int(t.timestamp()))
m3 = sw[(sw.pool_version == "v3") & (sw.ts >= KEY_TS - 86400) & (sw.ts < KEY_TS)]
u3 = sum((F(Decimal(str(x))) for x in m3.usd_value), F(0)); w3 = sum((F(Decimal(str(x))) for x in m3.amount_wgnk), F(0))
u4 = w4 = F(0); n4 = 0
for s in json.load(gzip.open(R + "eth/v4_swaps_before_attack.json.gz"))["swaps"]:
    p = D.v4pools[s["pool_id"]]; a0, a1 = int(s["amount0"]), int(s["amount1"])
    w, o, ot = (a0, a1, p["currency1"]) if p["currency0"] == WGNK else (a1, a0, p["currency0"])
    if not (KEY_TS - 86400 <= int(s["ts"]) < KEY_TS): continue
    if ot in (ZERO, WETH): u = F(abs(o), 10 ** 18) * fx(s["eth_usd"])
    elif ot in (USDT, USDC): u = F(abs(o), 10 ** 6)
    elif ot == DAI: u = F(abs(o), 10 ** 18)
    else: continue
    u4 += u; w4 += F(abs(w), 10 ** 9); n4 += 1
P0 = fx(float((u3 + u4) / (w3 + w4)))          # the price is used as a 64-bit number, as published in parameters_and_totals.csv
print("p0:", float(P0), "| swaps v3", len(m3), "v4", n4, "| usd", float(u3 + u4), "| wgnk", float(w3 + w4))
# ---------------- my journal
rows = pickle.load(open(f"/out/rows_rc2.pkl", "rb"))
blocks = [r["block"] for r in rows]
assert min(blocks) >= KEY_BLOCK and max(blocks) <= END, (min(blocks), max(blocks))
alltx_blocks = [D.block(h) for h in D.txs]
print("journal rows:", len(rows), "| blocks", min(blocks), "..", max(blocks), "| transactions in the raw set after block 26,475,449:", sorted((D.block(h), h) for h in D.txs if D.block(h) > 26475449), "| after the end block:", sum(b > END for b in alltx_blocks))
owner_of = lambda a: OWN_POOLS.get(a, a)
AL = {"WETH": "ETH", "ETH": "ETH", "USDT": "USDT", "USDC": "USDC", "DAI": "DAI"}; CUR = ("USDT", "USDC", "DAI", "ETH"); PAYK = ("gnk",) + CUR
qty = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}; usd = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}
ausd = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}; wk, ws = collections.defaultdict(F), collections.defaultdict(F)
st = collections.defaultdict(lambda: collections.defaultdict(F)); ntx = collections.defaultdict(int)
for r in rows:
    w = "A" if r["block"] <= T1_BLOCK else "B"; e = owner_of(r["address"]); out_i = F(0); px = fx(r["eth_usd"]); d_usd = F(0)
    for t, v in r["tok"].items():
        k = AL[t]; v = fx(v); u = -v * (px if k == "ETH" else 1); d_usd -= u
        qty[w][e][k] += -v; usd[w][e][k] += u; ausd[w][r["address"]][k] += u
        if u > 0: out_i += u
    if w == "B" and out_i > 0: ws[e] += out_i; wk[e] += k_of(r["ts"]) * out_i
    p = w.lower(); ntx[e] += 1; st[e][p + "_n"] += 1
    if r["is_lp"]: st[e][p + "_lp_usd"] += abs(d_usd)
    elif abs(d_usd) >= F(1, 100):
        if r["d_wgnk"] > 0: st[e][p + "_w_in"] += fx(r["d_wgnk"])
        elif r["d_wgnk"] < 0: st[e][p + "_w_out"] += -fx(r["d_wgnk"])
        if d_usd < 0: st[e][p + "_usd_out"] += -d_usd
        else: st[e][p + "_usd_in"] += d_usd
# ---------------- pool coefficient of option 2: every priced swap of a WGNK pool after the warning, up to the end block
num = den = F(0); n3 = nv4 = 0
for r in sw[(sw.block_number > T1_BLOCK) & (sw.block_number <= END) & (sw.pool_version == "v3")].itertuples():
    u = F(Decimal(str(r.usd_value))); num += k_of(r.ts) * u; den += u; n3 += 1
assert int((sw.block_number > END).sum()) == 0
num_r = den_r = F(0)
for h in D.txs:
    bl = D.block(h)
    if bl <= T1_BLOCK or bl > END: continue
    for l in D.pool_legs(h):
        if not l["usd"]: continue
        u = fx(l["usd"]); k = k_of(float(D.bts[str(bl)])); num_r += k * u; den_r += u
        if l["ver"] == "v4": num += k * u; den += u; nv4 += 1
kpool = fx(float(num / den))
print("pool coefficient of option 2:", float(num / den), f"(v3 swaps {n3} from swaps.parquet, v4 legs {nv4} from receipts) | all legs from receipts:", float(num_r / den_r))
# ---------------- liquidity positions (mine)
pos = pickle.load(open("/out/my_lp_positions.pkl", "rb"))
lpu = collections.defaultdict(lambda: collections.defaultdict(F)); lpw_o = collections.defaultdict(F); lp_any = set()
for r in pos:
    o = (r["owner"] or "").lower()
    if not o: continue
    e = owner_of(o)
    if r["state"] == "snap": lpw_o[o] += r["wgnk"]
    if not r["priced"]: continue
    k = r["money_token"]; amt = r["money_amount"]; u = amt * (px_snap if k == "ETH" else 1); lpu[e][r["state"]] += u; lp_any.add(e)
    for w, sg in {"snap": (("A", 1),), "t1": (("A", -1), ("B", 1)), "end": (("B", -1),)}[r["state"]]:
        qty[w][e][k] += sg * amt; usd[w][e][k] += sg * u; ausd[w][o][k] += sg * u
for e, s in lpu.items():
    dr = s["t1"] - s["end"]
    if dr > 0: ws[e] += dr; wk[e] += kpool * dr
# ---------------- balances from the transfer log
tr = pd.read_parquet(R + "eth/wgnk_transfers.parquet")
assert int(tr.block_number.max()) <= END
def bal(upto):
    b = collections.defaultdict(int)
    for f, to, v in tr.loc[tr.block_number <= upto, ["from_addr", "to_addr", "value_raw"]].itertuples(index=False): b[f] -= int(v); b[to] += int(v)
    return b
B0, BEND = bal(SNAP), bal(END)
skip = (INFRA | set(D.v3pools) | {PM}) - INFRA_HOLDERS
print("supply from the transfer log: snapshot", -B0[ZERO] / 1e9, "| end", -BEND[ZERO] / 1e9, "| transfers after block 26,475,449:", int((tr.block_number > 26475449).sum()))
print("service addresses left out with a balance at the snapshot:", {a: B0[a] / 1e9 for a in sorted(skip) if a != ZERO and B0.get(a)})
b0 = {a: F(v, 10 ** 9) for a, v in B0.items() if a not in skip and a != ZERO and v}
bend = {a: F(v, 10 ** 9) for a, v in BEND.items() if a not in skip and a != ZERO and v}
# ---------------- bridge
g = json.load(gzip.open(R + "gonka/gonka.json.gz")); be = pd.read_parquet(R + "db/bridge_events.parquet"); burns = be[be.kind == "burn"]
bb = collections.defaultdict(list)
for r in burns.itertuples(): bb[int(r.block_number)].append(r)
pend, cred, gup = collections.defaultdict(F), collections.defaultdict(F), collections.defaultdict(F)
for x in g["bridge_transactions"]:
    if x["contractAddress"].lower() != WGNK: continue
    blk, amt = int(x["blockNumber"]), F(int(x["amount"]), 10 ** 9)
    own = next(((c_.origin_eoa or c_.from_addr or "").lower() for c_ in bb.get(blk, []) if int(c_.amount_raw) == int(x["amount"])), None)
    if not own: continue
    if x["status"] == "BRIDGE_PENDING" and blk < HACK: pend[own] += amt
    if x["status"] == "BRIDGE_COMPLETED" and blk >= KEY_BLOCK: cred[own] += amt
BR = pickle.load(open("/out/my_bridge.pkl", "rb"))
if not NO_UPGRADE:
    for a, v in BR["G_upgrade"].items(): gup[a] += F(v, 10 ** 9)
    assert all(gup[a] == pend[a] for a in gup), "the upgrade completes every pre-attack pending burn of these owners"
print("pre-attack burns not delivered at the first collection:", {a: float(v) for a, v in pend.items()}, "| delivered by the upgrade:", {a: float(v) for a, v in gup.items()}, "| delivered after the attack start:", {a: float(v) for a, v in cred.items()})
# ---------------- owners
addr_all = set(b0) | set(bend) | set(pend) | set(cred) | {r["address"] for r in rows} | {(r["owner"] or "").lower() for r in pos if r["owner"]}
members = collections.defaultdict(set)
for a in addr_all: members[owner_of(a)].add(a)
for p_, c_ in OWN_POOLS.items(): members[c_] |= {p_, c_}
ZERO_PAY = lambda: {k: F(0) for k in PAYK}
def listed(gnk, money, old=THRESH_OLD):
    return (gnk > F(1, 2) or money > F(1, 100)) if old else (gnk * P0 >= F(1, 100) or money > F(1, 100))
def gnk_listed(gnk, old=THRESH_OLD): return gnk > F(1, 2) if old else gnk * P0 >= F(1, 100)
out = {}; stat = collections.Counter(); mono_cells = []; mstrict_rows = []
for e, mem in members.items():
    mem = sorted(mem); hon_a = {a: b0.get(a, F(0)) + pend[a] + lpw_o[a] for a in mem}; H = sum(hon_a.values(), F(0))
    Gc = sum((cred[a] for a in mem), F(0)); Gu = sum((gup[a] for a in mem), F(0)); G = Gc + Gu
    is_h = bool(set(mem) & HACKERS); na = sum(usd["A"][e].values(), F(0)); nb = sum(usd["B"][e].values(), F(0)); keff = wk[e] / ws[e] if ws[e] > 0 else F(0)
    phis = {"v1": F(0) if nb > 0 else F(1), "v2": keff if nb > 0 else F(1), "v3": F(1)}; prev = None; pays = {}; ms = {}
    for v in ("v1", "v2", "v3"):
        ph = phis[v]; q = {t: qty["A"][e][t] + ph * qty["B"][e][t] for t in CUR}; u = {t: usd["A"][e][t] + ph * usd["B"][e][t] for t in CUR}; m = sum(u.values(), F(0)); ms[v] = m
        pay = ZERO_PAY()
        if not is_h:
            if m > (F(0) if M_STRICT else F(5, 1000)):
                pu = sum((x for x in u.values() if x > 0), F(0)); f = m / pu if pu > 0 else F(0)
                for t in CUR:
                    if u[t] > 0: pay[t] = q[t] * f
                pay["gnk"] = max(F(0), H - G)
            else: pay["gnk"] = max(F(0), H + m / P0 - G)
            if F(0) < m <= F(5, 1000): mstrict_rows.append((e, v, float(m)))
        if prev and not NO_MONOTONE:
            for k in PAYK:
                if prev[k] > pay[k]: mono_cells.append((e, v, k, float(pay[k]), float(prev[k]))); pay[k] = prev[k]
        pays[v] = pay; prev = pay
    b0e = sum((b0.get(a, F(0)) for a in mem), F(0)); pe = sum((pend[a] for a in mem), F(0)); lpw = sum((lpw_o[a] for a in mem), F(0))
    s = st[e]; had = b0e + pe > F(1, 10 ** 6); lp = lpw + lpu[e]["snap"] > F(1, 10 ** 6) or s["a_lp_usd"] > F(1, 100)
    bought, sold = s["a_w_in"] > F(1, 10 ** 9) and s["a_usd_out"] > F(5, 1000), s["a_w_out"] > F(1, 10 ** 9) and s["a_usd_in"] > F(5, 1000)
    if is_h: cat = "hacker"
    elif lp: cat = "lp"
    elif had: cat = "holder" if not bought and not sold else ("holder_sold" if sold and not bought else "holder_traded")
    elif not bought and not sold: cat = "b_only" if s["b_usd_out"] + s["b_usd_in"] > F(1, 100) else "transfers"
    elif bought and not sold: cat = "buyer"
    else: cat = "trader_loss" if na > F(5, 1000) else "trader_profit"
    has_b = bool(s["b_n"] > 0 or abs(lpu[e]["t1"] - lpu[e]["end"]) > F(1, 100))
    part = {a: {v: ZERO_PAY() for v in pays} for a in mem}
    if len(mem) == 1: part[mem[0]] = pays
    else:
        root = min(mem)
        for v in pays:
            ph = phis[v]; o_ = {a: {t: ausd["A"][a][t] + ph * ausd["B"][a][t] for t in CUR} for a in mem}
            for k in PAYK:
                w = {a: max(F(0), hon_a[a]) for a in mem} if k == "gnk" else {a: max(F(0), o_[a][k]) for a in mem}
                if k != "gnk" and sum(w.values()) <= 0: w = {a: max(F(0), sum(o_[a].values(), F(0))) for a in mem}
                if sum(w.values()) <= 0: w = {a: F(1) if a == root else F(0) for a in mem}
                tw = sum(w.values(), F(0))
                for a in mem: part[a][v][k] = pays[v][k] * w[a] / tw
            val = {a: part[a][v]["gnk"] * P0 + sum((part[a][v][k] * (ETH_NOW if k == "ETH" else 1) for k in CUR), F(0)) for a in mem}; top = max(val, key=val.get)
            for a in mem:
                money = sum((part[a][v][k] * (ETH_NOW if k == "ETH" else 1) for k in CUR), F(0))
                if a != top and not gnk_listed(part[a][v]["gnk"]) and money <= F(1, 100):
                    for k in PAYK: part[top][v][k] += part[a][v][k]; part[a][v][k] = F(0)
    active = abs(b0e) + abs(pe) + abs(lpw) + abs(lpu[e]["snap"]) + ntx[e] + abs(G) + abs(sum((bend.get(x, F(0)) for x in mem), F(0))) > F(1, 10 ** 9)
    for a in mem:
        single = len(mem) == 1
        out[a] = dict(address=a, owner=e, n_addr=len(mem), is_hacker=is_h, category=cat, b0_wallet=b0e if single else b0.get(a, F(0)), pending=pe if single else pend[a],
                      lp_w=lpw if single else lpw_o[a], honest=H if single else hon_a[a], G=G, G_upgrade=Gu if single else gup[a], G_post=Gc, net_a=na, net_b=nb, phi2=phis["v2"], has_b=has_b, m=ms, active=active,
                      pay=part[a], pre_rule=None, via_wgnk=F(0))
print("owners:", len(members), "| addresses:", len(out), "| active:", sum(1 for d in out.values() if d["active"]))
print("cells raised by the rule 'option 1 <= option 2 <= option 3' (not in the text of the formula):", len(mono_cells), mono_cells[:6])
print("owner-options with 0 < M <= 0.005 USD (the code refunds money only above 0.005 USD):", len(mstrict_rows), mstrict_rows[:6])
# ---------------- contract rule (points 1-5; point 6 removed by R3)
notes = {r["payee_eth_address"]: r for r in pd.read_csv("/repo/registers/contract_payee_notes.csv", keep_default_na=False).to_dict("records")}
bens = pd.read_csv("/repo/registers/contract_beneficiaries.csv", keep_default_na=False, dtype=str).to_dict("records")
print("decisions:", dict(collections.Counter((n["decision"], n["reason"]) for n in notes.values())))
assert not any(n["reason"] == "money_payer" for n in notes.values()), "R3: no row may send money back to the payer"
for a in out: out[a]["pre_rule"] = {v: dict(out[a]["pay"][v]) for v in out[a]["pay"]}
unassigned = {}
for c, n in notes.items():
    if n["decision"] != "pay_beneficiaries": continue
    src = out[c]["pre_rule"]; bl = [b for b in bens if b["contract_eth_address"] == c]; assert bl, c
    left = {v: dict(src[v]) for v in src}
    for b in bl:
        x = b["beneficiary_eth_address"]; s = F(int(b["share_numerator"]), int(b["share_denominator"])); assert b["scope"] in ("all", "wgnk")
        if x not in out:
            out[x] = dict(address=x, owner=x, n_addr=1, is_hacker=False, category="holder", b0_wallet=F(0), pending=F(0), lp_w=F(0), honest=F(0), G=F(0), G_upgrade=F(0), G_post=F(0), net_a=F(0), net_b=F(0), phi2=F(1), has_b=False,
                          m={v: F(0) for v in src}, active=True, pay={v: ZERO_PAY() for v in src}, pre_rule={v: ZERO_PAY() for v in src}, via_wgnk=F(0), new_by_rule=True)
        assert not out[x]["is_hacker"]
        for v in src:
            for k in PAYK:
                if b["scope"] == "all" or k == "gnk":
                    out[x]["pay"][v][k] += s * src[v][k]; left[v][k] -= s * src[v][k]
        out[x]["via_wgnk"] += s * src["v1"]["gnk"]; out[x]["active"] = True
    out[c]["pay"] = {v: ZERO_PAY() for v in src}; unassigned[c] = left
for b in bens: assert notes[b["contract_eth_address"]]["decision"] == "pay_beneficiaries"
pickle.dump({"out": out, "P0": P0, "ETH_NOW": ETH_NOW, "kpool": kpool, "unassigned": unassigned, "notes": notes, "bens": bens, "mono_cells": mono_cells, "mstrict_rows": mstrict_rows,
             "skip_balances": {a: B0[a] for a in sorted(skip) if a != ZERO and B0.get(a)}, "supply_snap": -B0[ZERO], "p0_parts": (float(u3 + u4), float(w3 + w4), len(m3) + n4)}, open(f"/out/my_payout_{TAG}.pkl", "wb"))
for v in ("v1", "v2", "v3"):
    paid = [a for a, d in out.items() if not d["is_hacker"] and listed(d["pay"][v]["gnk"], sum((d["pay"][v][k] * (ETH_NOW if k == "ETH" else 1) for k in CUR), F(0)))]
    print(v, "recipients", len(paid), {k: round(float(sum(out[a]["pay"][v][k] for a in paid)), 9) for k in PAYK})
