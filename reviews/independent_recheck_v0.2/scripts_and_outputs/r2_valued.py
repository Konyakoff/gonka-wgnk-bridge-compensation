import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, numpy as np, collections
from lib import *
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 44); pd.set_option("display.max_rows", 900)
D = Data()
o = pd.read_csv("/out/r2_scan_rows.csv"); reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
STABLES = {"0x2162fdb116bc95d85b898bdae77e053ef0c36eaa": 18, "0xaca92e438df0b2401ff60da7e4337b687a2435da": 6, "0x6c3ea9036406852006290770bedfcaba0e23a0e8": 6}
A = "0x024860b646a1221a802df406f8a6acadd2c37622"
v = o[o.how.notna()].copy()
def stable(h, a):
    n = D.nets(h).get(a, {}); return sum(val / 10 ** STABLES[k] for k, val in n.items() if k in STABLES)
v["st"] = [stable(r.tx, r.address) for r in v.itertuples()]
v["leg"] = np.where(v.d_wgnk > 0, v.buy_usd, v.sell_usd); v["legw"] = np.where(v.d_wgnk > 0, v.buy_w, v.sell_w)
v["v3"] = v.address.map(reg.v3_value_usd).round(2)
m = v[v.address == A]
print("0x024860 valued rows:", len(m), m.how.value_counts().to_dict(), "model sum", round(m.model_usd.sum(), 2), "stable received sum", round(m.st.sum(), 2), "max |diff|/row:", round((m.model_usd - m.st).abs().max(), 3))
m2 = m[(m.model_usd - m.st).abs() > 0.02 * m.st.abs().clip(lower=1)]
print(m2[["tx", "d_wgnk", "model_usd", "st", "how", "replaced", "leg", "legw", "n_rows"]].round(3).to_string())
g = o[(o.address == A) & (~o.is_lp)]
tot_true = sum(r.own_usd + stable(r.tx, A) for r in g.itertuples())
print("0x024860 all rows: model", round(g.model_usd.sum(), 2), "independent", round(tot_true, 2))
bad = g[[abs(r.model_usd - (r.own_usd + stable(r.tx, A))) > max(0.5, 0.03 * abs(r.own_usd + stable(r.tx, A))) for r in g.itertuples()]]
print("0x024860 rows off by >3%:", len(bad)); print(bad.assign(true=[r.own_usd + stable(r.tx, A) for r in bad.itertuples()])[["tx", "d_wgnk", "model_usd", "true", "via", "how", "replaced", "n_rows"]].round(3).head(30).to_string())
print("\nvalued rows of other addresses:")
x = v[v.address != A].copy(); x["h"] = x.tx.str[:14]; x["a"] = x.address.str[:12]
print(x.sort_values(["how", "a"])[["h", "win", "a", "d_wgnk", "cand_usd", "model_usd", "model_tok", "how", "replaced", "leg", "legw", "st", "n_rows", "v3"]].round(4).to_string())
