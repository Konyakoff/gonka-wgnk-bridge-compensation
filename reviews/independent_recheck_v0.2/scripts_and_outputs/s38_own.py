import pandas as pd, json, numpy as np
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 50)
o = pd.read_csv("/out/scan_rows.csv")
def tk(s):
    d = json.loads(s) if isinstance(s, str) else {}
    return {k: round(v, 6) for k, v in d.items() if abs(v) > 5e-7}
o["mt"] = o.model_tok.map(tk); o["ot"] = o.own_tok.map(tk)
plain = o[o.via.isna() & (~o.pool_flag)]
bad = plain[[a != b for a, b in zip(plain.mt, plain.ot)]]
print("rows without attribution:", len(plain), "| model tokens != independent own tokens:", len(bad))
print(bad[["tx", "address", "d_wgnk", "model_tok", "own_tok", "is_lp"]].head(20).to_string())
print("WGNK delta mismatch rows:", ((o.d_wgnk - o.raw_wgnk).abs() > 1e-6).sum())
# coverage: every address with |WGNK change|>=1 in a tx appears as model row unless infra/pool
import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
from lib import *
D = Data()
INFRA = {"0x0000000000000000000000000000000000000000", WGNK, PM, "0xc36442b4a4522e871399cd717abdd847ab11fe88", "0xbd216513d74c8cf14cf4747e6aaa6420ff64ee9e", WETH, "0x000000000022d473030f116ddee9f6b43ac78ba3", "0x66a9893cc07d91d95644aedd05d03f95e1dba8af", "0x3fc91a3afd70395cd496c647d5a6cc9d4b2b7fad", "0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45", "0xe592427a0aece92de3edee1f18e0157c05861564", "0x111111125421ca6dc452d289314280a0f8842a65", "0x9008d19f58aabd9ed0d60971565aa8510560ab41", "0x881d40237659c251811cec9c364ef91dc08d300c", "0xdef1c0ded9bec7f1a1670819833240f027b25eff", "0x6131b5fae19ea4f9d964eac0408e4408b66337b5", "0x00000011f84b9aa48e5f8aa8b9897600006289be", "0x23617e59a5925b2a4bf75d73ff6711cd0b29de85", "0x0000000071727de22e5e9d8baf0edac6f37da032"}
have = set(zip(o.tx, o.address)); miss = []; infra_w = {}
for h in D.txs:
    for a, d in D.nets(h).items():
        w = d.get("WGNK", 0)
        if abs(w) >= 1 and (h, a) not in have:
            if a in D.v3pools or a == PM or a == WGNK or a == "0x0000000000000000000000000000000000000000": continue
            miss.append((h, a, round(w, 3), a in INFRA))
print("address-tx pairs with |WGNK|>=1 that have no model row (excluding pools/zero/bridge):", len(miss))
import collections
c = collections.Counter(a for h, a, w, i in miss); s = collections.defaultdict(float)
for h, a, w, i in miss: s[a] += w
for a, n in c.most_common(12): print(a, n, round(s[a], 3), "INFRA" if a in INFRA else "")
