import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json
from lib import *
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 20)
D = Data()
o = pd.read_csv("/out/scan_rows.csv"); reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
rows = []
for r in o[o.pool_flag].itertuples():
    legs = [l for l in D.pool_legs(r.tx) if l["usd"] is not None]
    # user buys (d_wgnk>0) -> legs where pool gave WGNK (wgnk<0)
    same = [l for l in legs if (l["wgnk"] < 0) == (r.d_wgnk > 0)]; opp = [l for l in legs if (l["wgnk"] < 0) != (r.d_wgnk > 0)]
    su, sw_ = sum(l["usd"] for l in same), sum(abs(l["wgnk"]) for l in same)
    ou, ow = sum(l["usd"] for l in opp), sum(abs(l["wgnk"]) for l in opp)
    alt = su * min(1.0, abs(r.d_wgnk) / sw_) if sw_ else 0.0
    rows.append(dict(h=r.tx[:14], a=r.address[:12], d_wgnk=round(r.d_wgnk, 2), model=round(abs(r.model_usd), 4), same_dir=round(alt, 4), diff=round(abs(r.model_usd) - alt, 4), opp_usd=round(ou, 3), opp_w=round(ow, 2), v3=reg.v3_value_usd.get(r.address)))
x = pd.DataFrame(rows)
print(x[(x["diff"].abs() > 0.005) | (x.opp_w > 0)].to_string())
