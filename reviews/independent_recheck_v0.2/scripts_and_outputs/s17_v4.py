import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 50); pd.set_option("display.max_rows", 500)
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
v4m = pd.read_parquet(R + "eth/v4_modify.parquet"); lpv4 = set(v4m.tx_hash)
T_MOD = None
rows = []
for h, rc in D.rcs.items():
    nets = D.nets(h); pmw = nets.get(PM, {}).get("WGNK", 0.0)
    legs = sum(l["wgnk"] for l in D.pool_legs(h) if l["ver"] == "v4")
    if abs(pmw - legs) > 0.02 * max(1.0, abs(pmw)) and abs(pmw - legs) > 1:
        unk = [lg["topics"][1] for lg in rc["logs"] if lg["address"] == PM and lg["topics"] and lg["topics"][0] == T_V4SWAP and lg["topics"][1] not in D.v4pools]
        pm_topics = collections.Counter(lg["topics"][0][:10] for lg in rc["logs"] if lg["address"] == PM and lg["topics"])
        rows.append(dict(h=h, pm_wgnk=round(pmw, 3), v4legs=round(legs, 3), in_v4mods=h in lpv4, unknown_pool_swaps=len(unk), unk=[u[:12] for u in set(unk)], pm_topics=dict(pm_topics), n_rows=(o.tx == h).sum(), is_lp=bool(o[o.tx == h].is_lp.any()) if (o.tx == h).any() else None))
x = pd.DataFrame(rows)
print(len(x), "in v4mods:", x.in_v4mods.sum())
y = x[~x.in_v4mods]
print(y.to_string())
