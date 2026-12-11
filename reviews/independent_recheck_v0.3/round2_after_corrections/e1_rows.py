"""Item 1a: my own transaction rows (engine3, no model code) vs model/tx_deltas_windows.csv. WORKDIR / C16 / TAG from env."""
import sys, os, json, collections, pickle; sys.path.insert(0, "/out")
import pandas as pd
from lib3 import *
from engine3 import *
TAG = os.environ.get("TAG", "v03")
D = Data(); mine = engine(D)
pickle.dump(mine, open(f"/out/rows_{TAG}.pkl", "wb"))
m = pd.read_csv(WORKDIR + "/model/tx_deltas_windows.csv", dtype=str, keep_default_na=False)
mk = {}
for r in m.itertuples():
    t = collections.defaultdict(float)
    for k, v in json.loads(r.tokens or "{}").items():
        if k in AL: t[AL[k]] += v
    mk[(r.tx_hash, r.address)] = (dict(t), r.via_third_party or None, r.valued_how or None, float(r.d_wgnk), r.is_lp_tx == "True", float(r.eth_usd), float(r.ts), (getattr(r, "lp_via_service", "") or None))
ek = {(r["tx"], r["address"]): r for r in mine}
print("WORKDIR", WORKDIR, "C16", C16, "| txs in data:", len(D.txs), "| model rows", len(mk), "my rows", len(ek), "only model", len(set(mk) - set(ek)), "only mine", len(set(ek) - set(mk)))
for k in sorted(set(mk) - set(ek))[:10]: print(" only model", k, mk[k][:5])
for k in sorted(set(ek) - set(mk))[:10]: print(" only mine", k, {x: ek[k][x] for x in ("d_wgnk", "tok", "is_lp", "svc")})
bad = []; nvia = nhow = nsvc = nmeta = 0
for k in set(mk) & set(ek):
    a, b = mk[k][0], ek[k]["tok"]
    d = max([abs(a.get(c, 0.0) - b.get(c, 0.0)) for c in ("USDT", "USDC", "DAI", "ETH")])
    if d > 1e-6: bad.append((k, a, b, mk[k][1], ek[k]["via"], mk[k][2], ek[k]["how"]))
    if mk[k][1] != ek[k]["via"]: nvia += 1
    if mk[k][2] != ek[k]["how"]: nhow += 1
    if mk[k][7] != ek[k].get("svc"): nsvc += 1; print("  svc differs", k, mk[k][7], ek[k].get("svc"))
    if abs(mk[k][3] - ek[k]["d_wgnk"]) > 1e-6 or abs(mk[k][5] - ek[k]["eth_usd"]) > 1e-9 or abs(mk[k][6] - ek[k]["ts"]) > 0 or mk[k][4] != ek[k]["is_lp"]: nmeta += 1; print("  meta mismatch", k)
print("rows compared", len(set(mk) & set(ek)), "| token mismatch > 1e-6:", len(bad), "| via differs:", nvia, "| how differs:", nhow, "| lp_via_service differs:", nsvc, "| d_wgnk/eth_usd/ts/is_lp differs:", nmeta)
for x in bad[:40]: print(x)
print("my rows by kind:", dict(collections.Counter((ek[k]["how"] or ("via" if ek[k]["via"] else ("svc" if ek[k].get("svc") is not None else "own"))) for k in ek)))
for k in ek:
    if ek[k].get("svc") is not None: print("  C-16 row:", k[0], k[1], "service:", ek[k]["svc"], "tok:", ek[k]["tok"], "block", ek[k]["block"])
