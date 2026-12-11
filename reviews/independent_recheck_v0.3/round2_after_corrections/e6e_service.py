import sys, json, collections; sys.path.insert(0, "/out")
import pandas as pd
from lib3 import *
from engine3 import NPM_V3, POSM_V4
D = Data(); J = pd.read_csv(WORKDIR + "/model/tx_deltas_windows.csv", keep_default_na=False)
lp = pd.read_parquet(R + "db/lp_events.parquet"); v4m = pd.read_parquet(R + "eth/v4_modify.parquet")
lp_tx = set(lp[(lp.block_number >= KEY_BLOCK) & (lp.pool_version == "v3")].tx_hash.str.lower()) | set(v4m[v4m.block_number >= KEY_BLOCK].tx_hash)
SVC = "0x3bdb21ea8793acbf0ce18954865b7572694d037f"; SVC_C = "0x455c51505e90819abdc691b98aee6a11ed41d618"
hits = []
for h in D.txs:
    n = D.nets(h); to = (D.txs[h].get("to") or "").lower()
    if SVC in n or to in (SVC, SVC_C): hits.append(h)
print("transactions that involve the service (money receiver 0x3bdb21ea… or contract 0x455c5150…):", len(hits))
for h in sorted(hits, key=D.block):
    n = D.nets(h); snd = D.txs[h]["from"].lower(); px = D.price(D.block(h))
    nft = [("0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:], int(lg["topics"][3], 16), "v3" if lg["address"] == NPM_V3 else "v4") for lg in D.rcs[h]["logs"] if lg["topics"] and lg["topics"][0] == T_TR and len(lg["topics"]) == 4 and lg["address"] in (NPM_V3, POSM_V4)]
    jr = [(r.address[:10], round(r.d_wgnk, 6), round(r.d_usd, 6), r.lp_via_service[:10]) for r in J[J.tx_hash == h].itertuples()]
    f = lambda a: {k[:6]: round(v, 6) for k, v in n.get(a, {}).items() if abs(v) > 1e-9}
    print(f" {h[:14]} block {D.block(h)} win {'A' if D.block(h) <= T1_BLOCK else 'B'} lp_tx {h in lp_tx} to {(D.txs[h].get('to') or '')[:10]} sender {snd[:10]} sender nets {f(snd)} service nets {f(SVC)} | NFT {[(a[:8], b[:8], i, v) for a, b, i, v in nft]} | journal {jr}")
