import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from fractions import Fraction as F
from decimal import Decimal
from lib import Data, T_V4SWAP
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 900)
T1_BLOCK = 26445519; WARN_TS = 1795047847
LADDER = ((1795052141, F(1, 2)), (1795089780, F(1, 4)), (WARN_TS + 86400, F(1, 8)))
def k_of(ts):
    if ts <= WARN_TS: return F(1)
    for u, k in LADDER:
        if ts <= u: return k
    return F(0)
fx = lambda x: F(Decimal(repr(float(x))))          # shortest decimal that round-trips = the intended decimal value
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv", dtype=str).set_index("payee_eth_address"); c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv", dtype=str).set_index("payee_eth_address")
changed = set(pd.read_csv("/v/02_work_v0.2/diff/was_now.csv").address)
UC = [(f"{v}_{k}", f"{v}_{u}", dec, keep) for v in ("v1", "v2", "v3") for k, u, dec, keep in (("eth", "eth_wei", 18, 9), ("dai", "dai_wei", 18, 9), ("usdc", "usdc_units", 6, 6), ("usdt", "usdt_units", 6, 6), ("gnk", "gnk_ngonka", 9, 9))]
# ---- exact payouts from the model's own tx rows
D = Data(); px_snap = fx(D.price(26443612))
meta = json.load(open("/work/c5/raw/meta.json")); P0 = fx(meta["p0_vwap24h"])
d = pd.read_parquet("/work/c5/model/parquet/tx_deltas.parquet"); part = pd.read_parquet("/work/c5/model/parquet/participants.parquet"); pos = pd.read_parquet("/work/c5/model/parquet/lp_positions.parquet")
ALIAS = {"WETH": "ETH", "ETH": "ETH", "USDT": "USDT", "USDC": "USDC", "DAI": "DAI"}; CUR = ("USDT", "USDC", "DAI", "ETH")
qty = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}; usd = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}
ausd = {w: collections.defaultdict(lambda: collections.defaultdict(F)) for w in "AB"}
wk, ws = collections.defaultdict(F), collections.defaultdict(F)
for r in d.itertuples(index=False):
    w = "A" if r.block <= T1_BLOCK else "B"; e = r.entity; out_i = F(0); px = fx(r.eth_usd)
    for t, v in json.loads(r.tokens or "{}", parse_float=lambda s: F(Decimal(s)), parse_int=lambda s: F(int(s))).items():
        k = ALIAS.get(t)
        if not k: continue
        u = -v * (px if k == "ETH" else 1)
        qty[w][e][k] += -v; usd[w][e][k] += u; ausd[w][r.address][k] += u
        if u > 0: out_i += u
    if w == "B" and out_i > 0: ws[e] += out_i; wk[e] += k_of(float(r.ts)) * out_i
# k_pool exact: v3 from db + v4 legs
sw = pd.read_parquet("/work/c5/raw/db/swaps.parquet"); sw = sw[(sw.block_number > T1_BLOCK) & (sw.pool_version != "v4")]
num = den = F(0)
for r in sw.itertuples():
    u = F(Decimal(str(r.usd_value))); t = int(pd.Timestamp(r.block_time).timestamp()); num += k_of(t) * u; den += u
for h in D.txs:
    bl = D.block(h)
    if bl <= T1_BLOCK: continue
    for l in D.pool_legs(h):
        if l["ver"] == "v4" and l["usd"]: u = fx(l["usd"]); num += k_of(float(D.bts[str(bl)])) * u; den += u
kpool = num / den
lpu = collections.defaultdict(lambda: collections.defaultdict(F)); lp_ent = set()
for r in pos.itertuples(index=False):
    k = ALIAS.get(r.money_token)
    if not r.entity or not k: continue
    amt = fx(r.money_amount); u = amt * (px_snap if k == "ETH" else 1); lp_ent.add(r.entity)
    lpu[r.entity][r.state] += u
    for w, sg in {"snap": (("A", 1),), "t1": (("A", -1), ("B", 1)), "end": (("B", -1),)}[r.state]:
        qty[w][r.entity][k] += sg * amt; usd[w][r.entity][k] += sg * u
for e, s in lpu.items():
    dr = s["t1"] - s["end"]
    if dr > 0: ws[e] += dr; wk[e] += kpool * dr
exact = {}
for p in part.itertuples(index=False):
    e = p.entity; nb = sum(usd["B"][e].values(), F(0)); keff = wk[e] / ws[e] if ws[e] > 0 else F(0)
    phis = {"v1": F(0) if nb > 0 else F(1), "v2": keff if nb > 0 else F(1), "v3": F(1)}; prev = None; o = {}
    for v in ("v1", "v2", "v3"):
        ph = phis[v]; q = {t: qty["A"][e][t] + ph * qty["B"][e][t] for t in CUR}; u = {t: usd["A"][e][t] + ph * usd["B"][e][t] for t in CUR}
        m = sum(u.values(), F(0)); honest = fx(p.honest_wgnk) - fx(p.g_credited)
        pay = {k: F(0) for k in ("gnk",) + CUR}
        if not p.is_hacker:
            if m > F(5, 1000):
                pu = sum((x for x in u.values() if x > 0), F(0)); f = m / pu if pu > 0 else F(0)
                for t in CUR:
                    if u[t] > 0: pay[t] = q[t] * f
                pay["gnk"] = max(F(0), honest)
            else: pay["gnk"] = max(F(0), honest + m / P0)
        if prev:
            for t in pay: pay[t] = max(pay[t], prev[t])
        o[v] = pay; prev = pay
    exact[e] = o
single = c[c.group_size == "1"].index
rows = []
for a in c.index:
    if a not in exact or a not in single: continue
    for col, ucol, dec, keep in UC:
        v, k = col.split("_"); ex = exact[a][v][{"eth": "ETH", "dai": "DAI", "usdc": "USDC", "usdt": "USDT", "gnk": "gnk"}[k]]
        fl = int(ex * 10 ** keep) * 10 ** (dec - keep)
        new = int(c.loc[a, ucol]); old = int(b.loc[a, ucol]) if a in b.index else None
        rows.append(dict(a=a, cell=ucol, exact=float(ex), exact_floor=fl, new=new, old=old, unit=10 ** (dec - keep), lp=a in lp_ent, changed=a in changed,
                         frac=float(ex * 10 ** keep - int(ex * 10 ** keep))))
x = pd.DataFrame(rows); x["new_d"] = (x.new - x.exact_floor) // x.unit; x["old_d"] = (x.old - x.exact_floor) // x.unit
nz = x[x.exact_floor > 0]
print("single-address payees cells (non-zero):", len(nz))
print("NEW register vs exact floor:", nz.new_d.value_counts().to_dict())
print("published v0.1 vs exact floor (unchanged payees only):", nz[~nz.changed].old_d.value_counts().to_dict())
un = x[(~x.changed) & (x.new != x.old)]
print("cells of unchanged single-address payees where new != published:", len(un), "| of them new == exact floor:", (un.new_d == 0).sum(), "| published == exact floor:", (un.old_d == 0).sum())
print(un[un.new_d != 0][["a", "cell", "exact", "exact_floor", "new", "old", "lp", "frac"]].to_string())
bad = nz[nz.new_d != 0]
print("NEW cells not equal to exact floor:", len(bad)); print(bad[["a", "cell", "exact", "exact_floor", "new", "old", "lp", "changed", "frac"]].head(40).to_string())
# all unchanged payees (incl. groups): count of differing unit cells
allun = 0
for a in c.index:
    if a in changed: continue
    for col, ucol, dec, keep in UC:
        if c.loc[a, ucol] != b.loc[a, ucol]: allun += 1
print("all unchanged payees: unit cells differing from published:", allun)
