import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 46); pd.set_option("display.max_rows", 400)
D = Data()
o = pd.read_csv("/out/scan_rows.csv"); reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
HOPS = {"0xf6e72db5454dd049d0788e411b06cfaf16853042","0x37305b1cd40574e4c5ce33f8e8306be057fd7341","0xef87f4608e601e8564800265aee1c1ffadf73283","0xa250cc729bb3323e7933022a67b52200fe354767","0x7c280dbdef569e96c7919251bd2b0edf0734c5a8","0xe0a80d35bb6618cba260120b279d357978c42bce"}
via_used = collections.defaultdict(set)
for r in o[o.via.notna()].itertuples():
    for u in r.via.split(";"): via_used[r.tx].add(u)
pairs = collections.Counter(); ex = {}
used_pairs = []
for h in D.txs:
    n = D.nets(h); px = D.price(D.block(h))
    pure = {}
    for a, d in n.items():
        if abs(d.get("WGNK", 0)) >= 1 or any(k.startswith("0x") for k, v in d.items() if abs(v) > 0): continue
        eth = d.get("ETH", 0) + d.get("WETH", 0)
        vals = {k: v for k, v in d.items() if k in ("USDT", "USDC", "DAI") and abs(v) > 1e-9}
        if abs(eth) > 1e-9: vals["ETH"] = eth
        if not vals: continue
        if all(v > 0 for v in vals.values()) or all(v < 0 for v in vals.values()):
            usd = sum(v * (px if k == "ETH" else 1) for k, v in vals.items())
            if abs(usd) >= 0.01: pure[a] = (usd, tuple(sorted(vals)))
    rec = [(a, u, t) for a, (u, t) in pure.items() if u > 0]; pay = [(a, u, t) for a, (u, t) in pure.items() if u < 0]
    for ra, ru, rt in rec:
        for pa, pu, pt in pay:
            if rt != pt and abs(ru + pu) <= 0.01 * abs(ru) and abs(ru) >= 0.5:
                key = (ra, pa); pairs[key] += 1; ex.setdefault(key, (h, round(ru, 3), rt, pt))
                if (ra in via_used.get(h, ())) or (pa in via_used.get(h, ())):
                    used_pairs.append((h, ra, pa, round(ru, 3), rt, pt))
print("receiver->payer converter-like pairs (pure, different currency, equal value ±1%):")
for (ra, pa), c in pairs.most_common(40):
    print(c, ra, "->", pa, "listed" if (ra in HOPS and pa in HOPS) else ("PART" if (ra in HOPS or pa in HOPS) else "UNLISTED"), ex[(ra, pa)])
print("pairs where one side is USED as third party in model:", len(used_pairs))
for u in used_pairs: print(u)
