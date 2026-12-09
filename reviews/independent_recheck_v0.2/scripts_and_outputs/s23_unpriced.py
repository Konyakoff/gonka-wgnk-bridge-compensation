import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 50); pd.set_option("display.max_rows", 500)
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
rows = []
for h in D.txs:
    ul = [l for l in D.pool_legs(h) if l["usd"] is None]
    if not ul: continue
    g = o[o.tx == h]
    for r in g.itertuples():
        rows.append(dict(h=h[:16], block=r.block, a=r.address[:12], d_wgnk=round(r.d_wgnk, 2), model=round(r.model_usd, 3), own=round(r.own_usd, 3), own_other=r.own_other, unpriced_w=round(sum(abs(l["wgnk"]) for l in ul), 2), other=ul[0]["other"][:12], priced_usd=round(r.pool_usd, 2), n_legs=r.n_legs, is_lp=r.is_lp, v3=reg.v3_value_usd.get(r.address), cat=reg.category.get(r.address)))
    if not len(g): rows.append(dict(h=h[:16], a="(no model row)", unpriced_w=round(sum(abs(l["wgnk"]) for l in ul), 2), other=ul[0]["other"][:12]))
print(pd.DataFrame(rows).to_string())
