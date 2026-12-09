import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
A = "0x024860b646a1221a802df406f8a6acadd2c37622"; ST = "0x2162fdb116"
g = o[(o.address == A) & (~o.is_lp)]
tot_model = tot_true = 0; cls = collections.defaultdict(lambda: [0, 0.0, 0.0])
for r in g.itertuples():
    n = D.nets(r.tx)[A]
    st = sum(v for k, v in n.items() if k.startswith("0x2162fdb116")) / 1e18
    true = r.own_usd + st
    kind = "pool-leg" if r.pool_flag else ("via:" + ("fee-wallet" if isinstance(r.via, str) else "")) if isinstance(r.via, str) else ("own" if abs(r.own_usd) > 0.01 else "zero")
    cls[kind][0] += 1; cls[kind][1] += r.model_usd; cls[kind][2] += true
    tot_model += r.model_usd; tot_true += true
print("0x024860 rows", len(g), "model revenue", round(tot_model, 2), "independent (tracked money + stable 0x2162fd… at 1 USD)", round(tot_true, 2))
for k, v in cls.items(): print(" ", k, v[0], "model", round(v[1], 2), "true", round(v[2], 2))
