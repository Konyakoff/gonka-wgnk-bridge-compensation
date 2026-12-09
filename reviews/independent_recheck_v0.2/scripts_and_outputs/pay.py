"""Independent payout calculator (formula of METHODOLOGY §5-6), written from the text, not importing the model."""
import json, collections, pandas as pd
P0 = json.load(open("/work/cand/raw/meta.json"))["p0_vwap24h"]
T1_BLOCK = 26445519; WARN_TS = 1795047847
LADDER = ((1795052141, 0.5), (1795089780, 0.25), (WARN_TS + 86400, 0.125))
K_POOL = None
CUR = ("USDT", "USDC", "DAI", "ETH")
ALIAS = {"WETH": "ETH", "ETH": "ETH", "USDT": "USDT", "USDC": "USDC", "DAI": "DAI"}
def k_of(ts):
    if ts <= WARN_TS: return 1.0
    for u, k in LADDER:
        if ts <= u: return k
    return 0.0
def lp_part(work="cand"):
    pos = pd.read_parquet(f"/work/{work}/model/parquet/lp_positions.parquet")
    return pos
def k_pool(work="cand"):
    sw = pd.read_parquet(f"/work/{work}/raw/db/swaps.parquet")
    sw = sw[sw.block_number > T1_BLOCK].copy()
    ts = pd.to_datetime(sw.block_time, utc=True).astype("int64") // 10 ** 9
    u = sw.usd_value.astype(float)
    return float((ts.map(k_of) * u).sum() / u.sum())
def payouts(rows, part, pos, px_snap, kpool):
    """rows: iterable of dict(entity, block, ts, eth_usd, tok={cur: delta (+ = received)}) ; returns dict entity -> {v: {gnk, USDT, USDC, DAI, ETH, m}}"""
    qty = {w: collections.defaultdict(lambda: collections.defaultdict(float)) for w in "AB"}
    usd = {w: collections.defaultdict(lambda: collections.defaultdict(float)) for w in "AB"}
    wk, ws = collections.defaultdict(float), collections.defaultdict(float)
    for r in rows:
        w = "A" if r["block"] <= T1_BLOCK else "B"; e = r["entity"]; out_i = 0.0
        for t, v in r["tok"].items():
            k = ALIAS.get(t)
            if not k: continue
            u = -v * (r["eth_usd"] if k == "ETH" else 1.0)
            qty[w][e][k] += -v; usd[w][e][k] += u
            if u > 0: out_i += u
        if w == "B" and out_i > 0:
            ws[e] += out_i; wk[e] += k_of(r["ts"]) * out_i
    lpu = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in pos.itertuples(index=False):
        k = ALIAS.get(r.money_token)
        if not r.entity or not k: continue
        amt = float(r.money_amount); u = amt * (px_snap if k == "ETH" else 1.0)
        lpu[r.entity][r.state] += u
        for w, sg in {"snap": (("A", 1),), "t1": (("A", -1), ("B", 1)), "end": (("B", -1),)}[r.state]:
            qty[w][r.entity][k] += sg * amt; usd[w][r.entity][k] += sg * u
    for e, s in lpu.items():
        dr = s["t1"] - s["end"]
        if dr > 0: ws[e] += dr; wk[e] += kpool * dr
    res = {}
    for p in part.itertuples(index=False):
        e = p.entity
        nb = sum(usd["B"][e].values()); na = sum(usd["A"][e].values())
        keff = wk[e] / ws[e] if ws[e] > 0 else 0.0
        phis = {"v1": 0.0 if nb > 0 else 1.0, "v2": keff if nb > 0 else 1.0, "v3": 1.0}
        o = {"net_a": na, "net_b": nb, "k": keff}
        prev = None
        for v in ("v1", "v2", "v3"):
            ph = phis[v]
            q = {t: qty["A"][e][t] + ph * qty["B"][e][t] for t in CUR}
            u = {t: usd["A"][e][t] + ph * usd["B"][e][t] for t in CUR}
            m = sum(u.values()); honest = p.honest_wgnk - p.g_credited
            pay = {"gnk": 0.0, "USDT": 0.0, "USDC": 0.0, "DAI": 0.0, "ETH": 0.0, "m": m}
            if not p.is_hacker:
                if m > 0.005:
                    pu = sum(x for x in u.values() if x > 0); f = m / pu if pu > 0 else 0
                    for t in CUR:
                        if u[t] > 0: pay[t] = q[t] * f
                    pay["gnk"] = max(0.0, honest)
                else:
                    pay["gnk"] = max(0.0, honest + m / P0)
            if prev:
                for t in ("gnk",) + CUR: pay[t] = max(pay[t], prev[t])
            o[v] = pay; prev = pay
        res[e] = o
    return res
def model_rows(work="cand"):
    d = pd.read_parquet(f"/work/{work}/model/parquet/tx_deltas.parquet")
    out = []
    for r in d.itertuples(index=False):
        out.append(dict(tx=r.tx_hash, address=r.address, entity=r.entity, block=r.block, ts=float(r.ts), eth_usd=r.eth_usd, tok=json.loads(r.tokens or "{}"), d_wgnk=r.d_wgnk))
    return out
