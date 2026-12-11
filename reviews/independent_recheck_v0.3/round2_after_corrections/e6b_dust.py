import sys, json, collections; sys.path.insert(0, "/out")
import pandas as pd
from lib3 import *
D = Data(); U = pd.read_csv(WORKDIR + "/model/critique/unattributed_money.csv", keep_default_na=False)
n = 0; mx = 0; ex = []
cache = {}
for r in U.itertuples():
    if r.tx_hash not in cache:
        dw = collections.defaultdict(int)
        for lg in D.rcs[r.tx_hash]["logs"]:
            tp = lg["topics"]
            if lg["address"] == WGNK and tp and tp[0] == T_TR and len(tp) == 3:
                v = int(lg["data"], 16) if lg["data"] not in ("0x", "") else 0; dw["0x" + tp[1][-40:]] -= v; dw["0x" + tp[2][-40:]] += v
        cache[r.tx_hash] = dw
    w = cache[r.tx_hash].get(r.address, 0)
    if w != 0: n += 1; mx = max(mx, abs(w)); ex.append((abs(w) / 1e9, r.tx_hash, r.address, r.kind, r.d_usd))
print("rows of unattributed_money.csv whose WGNK did change (below the 1 WGNK dust threshold):", n, "of", len(U), "| largest |change|:", mx / 1e9, "WGNK | addresses:", len({e[2] for e in ex}), "| kinds:", dict(collections.Counter(e[3] for e in ex)), "| sum |d_usd|:", round(sum(abs(e[4]) for e in ex), 2))
for e in sorted(ex, reverse=True)[:5]: print("  ", e)
