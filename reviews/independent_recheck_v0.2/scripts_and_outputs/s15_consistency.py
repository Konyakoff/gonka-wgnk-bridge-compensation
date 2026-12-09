import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
D = Data()
bad = []; n = 0; nfail = 0; st = collections.Counter()
ZERO = "0x0000000000000000000000000000000000000000"
pm_bad = []
for h, rc in D.rcs.items():
    st[rc.get("status")] += 1
    if rc.get("status") != "0x1": nfail += 1; continue
    n += 1
    dep = 0.0; eth_weth = 0.0
    for kind, tok, f, to, amt, li in D.ledger(h):
        if kind == "wrap": dep += amt
        if kind == "unwrap": dep -= amt
        if tok == "ETH":
            if to == WETH: eth_weth += amt
            if f == WETH: eth_weth -= amt
    if abs(dep - eth_weth) > 1e-9: bad.append((h, dep, eth_weth, len(D.ints.get(h) or [])))
    # PoolManager WGNK net vs v4 legs
    nets = D.nets(h); pmw = nets.get(PM, {}).get("WGNK", 0.0)
    legs = sum(l["wgnk"] for l in D.pool_legs(h) if l["ver"] == "v4")
    if abs(pmw - legs) > 0.02 * max(1.0, abs(pmw)) and abs(pmw - legs) > 1: pm_bad.append((h, round(pmw, 3), round(legs, 3)))
print("tx ok", n, "failed", nfail, st)
print("WETH wrap/unwrap vs ETH flow mismatches:", len(bad)); print(bad[:20])
print("keys in ints:", len(D.ints), "missing keys:", len(set(D.rcs) - set(D.ints)))
print("PoolManager WGNK net != v4 legs:", len(pm_bad)); print(pm_bad[:40])
# isError values
c = collections.Counter(str(it.get("isError")) for v in D.ints.values() for it in (v or [])); print("isError", c)
print("txs with internals", sum(1 for v in D.ints.values() if v), "internal transfers", sum(len(v or []) for v in D.ints.values()))
# type of internal entries (call types?)
k = collections.Counter(tuple(sorted(it.keys())) for v in D.ints.values() for it in (v or [])); print(k)
# txs to 4337 entry points
ep = collections.Counter((D.txs[h].get("to") or "") for h in D.txs)
for a in ("0x0000000071727de22e5e9d8baf0edac6f37da032", "0x5ff137d4b0fdcd49dca30c7cf57e578a026d2789", "0x4337084d9e255ff0702461cf8895ce9e3b5ff108"): print("entrypoint", a, ep.get(a))
