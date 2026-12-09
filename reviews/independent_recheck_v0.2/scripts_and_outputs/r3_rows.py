import sys, json, collections, pickle; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd
from lib import *
from r3_engine import *
D = Data()
mine = engine(D)
pickle.dump(mine, open("/out/r3_engine_rows.pkl", "wb"))
m = pd.read_parquet("/work/f1/model/parquet/tx_deltas.parquet")
mk = {}
for r in m.itertuples():
    t = collections.defaultdict(float)
    for k, v in json.loads(r.tokens or "{}").items():
        if k in AL: t[AL[k]] += v
    mk[(r.tx_hash, r.address)] = (dict(t), r.via_third_party, r.valued_how, r.d_wgnk, r.is_lp_tx, r.eth_usd, r.ts)
ek = {(r["tx"], r["address"]): r for r in mine}
print("model rows", len(mk), "my rows", len(ek), "only model", len(set(mk) - set(ek)), "only mine", len(set(ek) - set(mk)))
for k in list(set(mk) - set(ek))[:10]: print(" only model", k, mk[k][:5])
for k in list(set(ek) - set(mk))[:10]: print(" only mine", k, ek[k])
bad = []; nvia = nhow = 0
for k in set(mk) & set(ek):
    a, b = mk[k][0], ek[k]["tok"]
    d = max([abs(a.get(c, 0.0) - b.get(c, 0.0)) for c in ("USDT", "USDC", "DAI", "ETH")])
    if d > 1e-6: bad.append((k, a, b, mk[k][1], ek[k]["via"], mk[k][2], ek[k]["how"]))
    if (mk[k][1] or None) != ek[k]["via"]: nvia += 1
    if (mk[k][2] or None) != ek[k]["how"]: nhow += 1
    if abs(mk[k][3] - ek[k]["d_wgnk"]) > 1e-6 or abs(mk[k][5] - ek[k]["eth_usd"]) > 1e-9 or abs(float(mk[k][6]) - ek[k]["ts"]) > 0 or bool(mk[k][4]) != ek[k]["is_lp"]: print("meta mismatch", k)
print("rows compared", len(set(mk) & set(ek)), "| token mismatch > 1e-6:", len(bad), "| via differs:", nvia, "| how differs:", nhow)
for x in bad[:40]: print(x)
att = sum(1 for k in ek if ek[k]["via"] or ek[k]["how"]); print("my attributed rows:", att, collections.Counter((ek[k]["how"] or ("via" if ek[k]["via"] else "own")) for k in ek))
