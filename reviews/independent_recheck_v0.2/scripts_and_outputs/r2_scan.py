import sys, json, collections, hashlib, os; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd
from lib import *
from pay import *
# raw identical?
for f in ("eth/post_receipts.json", "eth/post_txs.json", "eth/post_internal.json", "eth/eth_usd.json", "db/swaps.parquet", "eth/wgnk_transfers.parquet", "eth/block_miner.json", "meta.json"):
    a = hashlib.sha256(open("/work/cand/raw/" + f, "rb").read()).hexdigest(); b = hashlib.sha256(open("/work/c5/raw/" + f, "rb").read()).hexdigest()
    if a != b: print("RAW DIFF", f)
D = Data(); px_snap = D.price(26443612)
c5 = pd.read_parquet("/work/c5/model/parquet/tx_deltas.parquet"); cand = pd.read_parquet("/work/cand/model/parquet/tx_deltas.parquet"); base = pd.read_parquet("/work/base/model/parquet/tx_deltas.parquet")
print(c5.shape, cand.shape, list(c5.columns)); print(c5.valued_how.value_counts(dropna=False))
ck = {(r.tx_hash, r.address): r for r in cand.itertuples()}; bk = {(r.tx_hash, r.address): r for r in base.itertuples()}
ALIAS = {"WETH": "ETH", "ETH": "ETH", "USDT": "USDT", "USDC": "USDC", "DAI": "DAI"}
def norm(s):
    m = collections.defaultdict(float)
    for k, v in json.loads(s or "{}").items():
        if k in ALIAS: m[ALIAS[k]] += v
    return json.dumps({k: round(v, 9) for k, v in sorted(m.items()) if abs(v) > 1e-9})
rows = []
for h, g in c5.groupby("tx_hash"):
    n = D.nets(h); legs = D.pool_legs(h); b = D.block(h); px = D.price(b)
    buy_usd = sum(l["usd"] or 0 for l in legs if l["wgnk"] < 0); buy_w = sum(-l["wgnk"] for l in legs if l["wgnk"] < 0 and l["usd"] is not None)
    sell_usd = sum(l["usd"] or 0 for l in legs if l["wgnk"] > 0); sell_w = sum(l["wgnk"] for l in legs if l["wgnk"] > 0 and l["usd"] is not None)
    for r in g.itertuples():
        own = n.get(r.address, {}); ok = collections.defaultdict(float)
        for k, v in own.items():
            if k in ALIAS: ok[ALIAS[k]] += v
        own_usd = sum(v * (px if k == "ETH" else 1) for k, v in ok.items())
        c = ck.get((h, r.address)); bb = bk.get((h, r.address))
        det = json.loads(r.via_detail) if isinstance(r.via_detail, str) else {}
        rows.append(dict(tx=h, block=b, win="A" if b <= T1_BLOCK else "B", address=r.address, entity=r.entity, d_wgnk=r.d_wgnk, model_usd=r.d_usd, cand_usd=c.d_usd if c is not None else None, base_usd=bb.d_usd if bb is not None else None,
                         own_usd=own_usd, model_tok=norm(r.tokens), cand_tok=norm(c.tokens) if c is not None else None, base_tok=norm(bb.tokens) if bb is not None else None,
                         own_tok=json.dumps({k: round(v, 9) for k, v in sorted(ok.items()) if abs(v) > 1e-9}), own_other=sum(1 for k, v in own.items() if k.startswith("0x") and abs(v) > 0),
                         via=r.via_third_party, cand_via=c.via_third_party if c is not None else None, how=r.valued_how, pool_flag=r.valued_by_pool_leg, is_lp=r.is_lp_tx,
                         excl=json.dumps([[e[0][:10], e[1], e[3]] for e in det.get("excluded", [])]) if det.get("excluded") else None, replaced=det.get("replaced_by"), was_usd=det.get("was_usd"),
                         buy_usd=buy_usd, buy_w=buy_w, sell_usd=sell_usd, sell_w=sell_w, n_rows=len(g), tx_from=r.tx_from, cand_entity=c.entity if c is not None else None))
o = pd.DataFrame(rows); o.to_csv("/out/r2_scan_rows.csv", index=False)
print("rows", len(o), "changed vs cand:", (o.model_tok != o.cand_tok).sum(), "changed vs base:", (o.model_tok != o.base_tok).sum(), "entity changed vs cand:", (o.entity != o.cand_entity).sum())
plain = o[o.via.isna() & (~o.pool_flag)]
print("rows w/o attribution:", len(plain), "model != own:", (plain.model_tok != plain.own_tok).sum())
# formula reproduction for c5 (k_pool with v3+v4)
part = pd.read_parquet("/work/c5/model/parquet/participants.parquet"); pos = lp_part("c5")
num = den = 0.0
sw = pd.read_parquet("/work/c5/raw/db/swaps.parquet"); sw = sw[(sw.block_number > T1_BLOCK) & (sw.pool_version != "v4")]
ts = pd.to_datetime(sw.block_time, utc=True).astype("int64") // 10 ** 9; u = sw.usd_value.astype(float); num += float((ts.map(k_of) * u).sum()); den += float(u.sum())
for h in D.txs:
    b = D.block(h)
    if b <= T1_BLOCK: continue
    for l in D.pool_legs(h):
        if l["ver"] == "v4" and l["usd"]: num += k_of(float(D.bts[str(b)])) * l["usd"]; den += l["usd"]
kp = num / den; print("k_pool v3+v4 (mine):", kp, "model:", json.load(open("/work/c5/model/comp3.json"))["k_pool"])
res = payouts(model_rows("c5"), part, pos, px_snap, kp)
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv")
g = reg.groupby("owner_group")[[f"{v}_{c}" for v in ("v1","v2","v3") for c in ("gnk","usdt","usdc","dai","eth")]].sum()
bad = 0; mx = 0
for e, row in g.iterrows():
    for v in ("v1","v2","v3"):
        for c, k in (("gnk","gnk"),("usdt","USDT"),("usdc","USDC"),("dai","DAI"),("eth","ETH")):
            dlt = abs(row[f"{v}_{c}"] - res[e][v][k]); mx = max(mx, dlt)
            if dlt > 1e-6:
                bad += 1
                if bad < 10: print("MISMATCH", e, v, c, row[f"{v}_{c}"], res[e][v][k])
print("owners", len(g), "formula mismatches", bad, "max diff", mx)
