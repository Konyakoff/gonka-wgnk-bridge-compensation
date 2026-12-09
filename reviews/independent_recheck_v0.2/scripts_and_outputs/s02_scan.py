import sys, json, collections; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd
from lib import *
D = Data()
cand = pd.read_parquet("/work/cand/model/parquet/tx_deltas.parquet")
base = pd.read_parquet("/work/base/model/parquet/tx_deltas.parquet")
bk = {(r.tx_hash, r.address): r for r in base.itertuples()}
ALIAS = {"WETH": "ETH", "ETH": "ETH", "USDT": "USDT", "USDC": "USDC", "DAI": "DAI"}
rows = []
swap_emitters = collections.Counter()
for h, g in cand.groupby("tx_hash"):
    n = D.nets(h); legs = D.pool_legs(h); b = D.block(h); px = D.price(b)
    pool_usd = sum(l["usd"] or 0 for l in legs); pool_w = sum(abs(l["wgnk"]) for l in legs)
    pool_w_net = sum(l["wgnk"] for l in legs)  # + = pools received WGNK (users sold)
    nopx = sum(1 for l in legs if l["usd"] is None)
    movers = [a for a, d in n.items() if abs(d.get("WGNK", 0)) >= 1]
    for r in g.itertuples():
        own = n.get(r.address, {})
        own_k = collections.defaultdict(float)
        for k, v in own.items():
            if k in ALIAS: own_k[ALIAS[k]] += v
        own_usd = sum(v * (px if k == "ETH" else 1) for k, v in own_k.items())
        other = {k: v for k, v in own.items() if k.startswith("0x") and abs(v) > 0}
        mt = collections.defaultdict(float)
        for k, v in json.loads(r.tokens or "{}").items():
            if k in ALIAS: mt[ALIAS[k]] += v
        bb = bk.get((h, r.address))
        rows.append(dict(tx=h, block=b, win="A" if b <= T1_BLOCK else "B", address=r.address, entity=r.entity, d_wgnk=r.d_wgnk, raw_wgnk=own.get("WGNK", 0.0),
                         model_usd=r.d_usd, base_usd=bb.d_usd if bb is not None else None, own_usd=own_usd,
                         model_tok=json.dumps({k: round(v, 9) for k, v in mt.items() if abs(v) > 1e-9}),
                         base_tok=bb.tokens if bb is not None else None,
                         own_tok=json.dumps({k: round(v, 9) for k, v in own_k.items() if abs(v) > 1e-9}),
                         own_other=len(other), via=r.via_third_party, base_via=bb.via_third_party if bb is not None else None,
                         pool_flag=r.valued_by_pool_leg, base_pool_flag=bb.valued_by_pool_leg if bb is not None else None, is_lp=r.is_lp_tx,
                         n_legs=len(legs), legs_v=",".join(sorted({l["ver"] for l in legs})), pool_usd=pool_usd, pool_w=pool_w, pool_w_net=pool_w_net, legs_nopx=nopx,
                         n_movers=len(movers), n_model_rows=len(g), tx_from=r.tx_from, tx_to=r.tx_to, via_detail=r.via_detail))
out = pd.DataFrame(rows)
out.to_csv("/out/scan_rows.csv", index=False)
print(out.shape)
print("rows where model != own:", ((out.model_usd - out.own_usd).abs() > 0.01).sum())
print("changed vs base:", ((out.model_usd - out.base_usd).abs() > 0.005).sum())
