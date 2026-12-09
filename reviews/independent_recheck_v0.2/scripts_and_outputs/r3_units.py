import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from fractions import Fraction as F
from decimal import Decimal
from lib import Data
from r3_engine import OWN_POOLS, HACKERS, INFRA, ZERO, PM
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 900)
WORK = "/work/f1"; T1_BLOCK = 26445519; WARN_TS = 1795047847; SNAP = 26443612
LADDER = ((1795052141, F(1, 2)), (1795089780, F(1, 4)), (WARN_TS + 86400, F(1, 8)))
def k_of(ts):
    if ts <= WARN_TS: return F(1)
    for u, k in LADDER:
        if ts <= u: return k
    return F(0)
fx = lambda x: F(Decimal(repr(float(x))))
c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv", dtype=str).set_index("payee_eth_address")
UC = [(f"{v}_{k}", f"{v}_{u}", dec, keep) for v in ("v1", "v2", "v3") for k, u, dec, keep in (("eth", "eth_wei", 18, 9), ("dai", "dai_wei", 18, 9), ("usdc", "usdc_units", 6, 6), ("usdt", "usdt_units", 6, 6), ("gnk", "gnk_ngonka", 9, 9))]
D = Data(); px_snap = fx(D.price(SNAP)); P0 = fx(D.meta["p0_vwap24h"]); ETH_NOW = fx(json.load(open(WORK + "/raw/return.json"))["eth_usd_now"])
d = pd.read_parquet(WORK + "/model/parquet/tx_deltas.parquet"); part = pd.read_parquet(WORK + "/model/parquet/participants.parquet"); pos = pd.read_parquet(WORK + "/model/parquet/lp_positions.parquet")
owner_of = lambda a: OWN_POOLS.get(a, a)
ALIAS = {"WETH": "ETH", "ETH": "ETH", "USDT": "USDT", "USDC": "USDC", "DAI": "DAI"}; CUR = ("USDT", "USDC", "DAI", "ETH"); PAYK = ("gnk",) + CUR
qty = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}; usd = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}
ausd = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}; wk, ws = collections.defaultdict(F), collections.defaultdict(F)
for r in d.itertuples(index=False):
    w = "A" if r.block <= T1_BLOCK else "B"; e = owner_of(r.address); out_i = F(0); px = fx(r.eth_usd)
    for t, v in json.loads(r.tokens or "{}", parse_float=lambda s: F(Decimal(s)), parse_int=lambda s: F(int(s))).items():
        k = ALIAS.get(t)
        if not k: continue
        u = -v * (px if k == "ETH" else 1)
        qty[w][e][k] += -v; usd[w][e][k] += u; ausd[w][r.address][k] += u
        if u > 0: out_i += u
    if w == "B" and out_i > 0: ws[e] += out_i; wk[e] += k_of(float(r.ts)) * out_i
num = den = F(0)
sw = pd.read_parquet(WORK + "/raw/db/swaps.parquet"); sw = sw[(sw.block_number > T1_BLOCK) & (sw.pool_version != "v4")]
for r in sw.itertuples():
    u = F(Decimal(str(r.usd_value))); t = int(pd.Timestamp(r.block_time).timestamp()); num += k_of(t) * u; den += u
for h in D.txs:
    bl = D.block(h)
    if bl <= T1_BLOCK: continue
    for l in D.pool_legs(h):
        if l["ver"] == "v4" and l["usd"]: u = fx(l["usd"]); num += k_of(float(D.bts[str(bl)])) * u; den += u
kpool = num / den
lpu = collections.defaultdict(lambda: collections.defaultdict(F)); lpw_o = collections.defaultdict(F)
for r in pos.itertuples(index=False):
    o = (r.owner or "").lower()
    if not o: continue
    e = owner_of(o)
    if r.state == "snap": lpw_o[o] += fx(r.wgnk)
    k = ALIAS.get(r.money_token)
    if not k: continue
    amt = fx(r.money_amount); u = amt * (px_snap if k == "ETH" else 1); lpu[e][r.state] += u
    for w, sg in {"snap": (("A", 1),), "t1": (("A", -1), ("B", 1)), "end": (("B", -1),)}[r.state]:
        qty[w][e][k] += sg * amt; usd[w][e][k] += sg * u; ausd[w][o][k] += sg * u
for e, s in lpu.items():
    dr = s["t1"] - s["end"]
    if dr > 0: ws[e] += dr; wk[e] += kpool * dr
# exact wallet balances and bridge amounts (integers)
tr = pd.read_parquet(WORK + "/raw/eth/wgnk_transfers.parquet"); b0 = collections.defaultdict(int)
for f, to, v in tr.loc[tr.block_number <= SNAP, ["from_addr", "to_addr", "value_raw"]].itertuples(index=False): b0[f] -= int(v); b0[to] += int(v)
pend, cred = collections.defaultdict(F), collections.defaultdict(F)
ex = json.load(open(WORK + "/model/ex_model.json"))
for x in ex["pending_pre"]:
    if x.get("eth_owner"): pend[x["eth_owner"].lower()] += fx(x["amount_gnk"])
for x in ex["credited_post"]:
    if x.get("eth_owner"): cred[x["eth_owner"].lower()] += fx(x["amount_gnk"])
members = collections.defaultdict(set)
for a in c.index: members[owner_of(a)].add(a)
exact = {}
for e, mem in members.items():
    mem = sorted(mem); hon_a = {a: F(b0.get(a, 0), 10 ** 9) + pend[a] + lpw_o[a] for a in mem}; honest = sum(hon_a.values(), F(0)) - sum((cred[a] for a in mem), F(0))
    is_h = bool(set(mem) & HACKERS); nb = sum(usd["B"][e].values(), F(0)); keff = wk[e] / ws[e] if ws[e] > 0 else F(0)
    phis = {"v1": F(0) if nb > 0 else F(1), "v2": keff if nb > 0 else F(1), "v3": F(1)}; prev = None; pays = {}
    for v in ("v1", "v2", "v3"):
        ph = phis[v]; q = {t: qty["A"][e][t] + ph * qty["B"][e][t] for t in CUR}; u = {t: usd["A"][e][t] + ph * usd["B"][e][t] for t in CUR}; m = sum(u.values(), F(0))
        pay = {k: F(0) for k in PAYK}
        if not is_h:
            if m > F(5, 1000):
                pu = sum((x for x in u.values() if x > 0), F(0)); f = m / pu if pu > 0 else F(0)
                for t in CUR:
                    if u[t] > 0: pay[t] = q[t] * f
                pay["gnk"] = max(F(0), honest)
            else: pay["gnk"] = max(F(0), honest + m / P0)
        if prev:
            for k in PAYK: pay[k] = max(pay[k], prev[k])
        pays[v] = pay; prev = pay
    if len(mem) == 1: exact[mem[0]] = pays; continue
    partd = {a: {v: {k: F(0) for k in PAYK} for v in pays} for a in mem}; root = min(mem)
    for v in pays:
        ph = phis[v]; o_ = {a: {t: ausd["A"][a][t] + ph * ausd["B"][a][t] for t in CUR} for a in mem}
        for k in PAYK:
            w = {a: max(F(0), hon_a[a]) for a in mem} if k == "gnk" else {a: max(F(0), o_[a][k]) for a in mem}
            if k != "gnk" and sum(w.values()) <= 0: w = {a: max(F(0), sum(o_[a].values(), F(0))) for a in mem}
            if sum(w.values()) <= 0: w = {a: F(1) if a == root else F(0) for a in mem}
            tw = sum(w.values(), F(0))
            for a in mem: partd[a][v][k] = pays[v][k] * w[a] / tw
        val = {a: partd[a][v]["gnk"] * P0 + sum((partd[a][v][k] * (ETH_NOW if k == "ETH" else 1) for k in CUR), F(0)) for a in mem}; top = max(val, key=val.get)
        for a in mem:
            money = sum((partd[a][v][k] * (ETH_NOW if k == "ETH" else 1) for k in CUR), F(0))
            if a != top and partd[a][v]["gnk"] <= F(1, 2) and money <= F(1, 100):
                for k in PAYK: partd[top][v][k] += partd[a][v][k]; partd[a][v][k] = F(0)
    for a in mem: exact[a] = partd[a]
rows = []
for a in c.index:
    for col, ucol, dec, keep in UC:
        v, k = col.split("_"); ex_ = exact[a][v][{"eth": "ETH", "dai": "DAI", "usdc": "USDC", "usdt": "USDT", "gnk": "gnk"}[k]]
        fl = int(ex_ * 10 ** keep) * 10 ** (dec - keep); new = int(c.loc[a, ucol]); dv = Decimal(c.loc[a, col])
        rows.append(dict(a=a, cell=ucol, exact=float(ex_), exact_floor=fl, units=new, dec_value=c.loc[a, col], unit=10 ** (dec - keep), frac=float(ex_ * 10 ** keep - int(ex_ * 10 ** keep)),
                         float_minus_exact=float(F(dv) - ex_), lp=bool(lpu.get(a)) or lpw_o.get(a, 0) > 0, grp=len(members[owner_of(a)])))
x = pd.DataFrame(rows); x["d"] = (x.units - x.exact_floor) // x.unit
nz = x[(x.exact_floor > 0) | (x.units > 0)]
print("addresses:", x.a.nunique(), "| unit cells:", len(x), "| non-zero:", len(nz), "| equal to the exact floor:", int((nz.d == 0).sum()), "| exceptions:", int((nz.d != 0).sum()), nz.d.value_counts().to_dict())
print(nz[nz.d != 0][["a", "cell", "dec_value", "exact", "exact_floor", "units", "frac", "lp", "grp"]].to_string())
print("zero cells with non-zero units or vice versa:", int(((x.exact_floor == 0) != (x.units == 0)).sum()))
print("max |decimal column - exact| :", x.float_minus_exact.abs().max())
print("cells of the two pool pairs:", len(x[x.grp > 1]), "non-zero:", len(nz[nz.grp > 1]), "exceptions:", int((nz[nz.grp > 1].d != 0).sum()))
# borderline cells: where the lift rule (within 4096 float steps below a unit) was decisive or nearly so
import math
near = nz[(nz.frac > 0.999) | (nz.frac < 0.001)]
print("cells within 0.1% of a unit boundary:", len(near)); print(near[["a", "cell", "dec_value", "exact_floor", "units", "frac", "d"]].head(40).to_string())
