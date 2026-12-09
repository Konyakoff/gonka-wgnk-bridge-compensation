import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import collections
from lib import *
D = Data()
c = collections.Counter(); ex = []
for h, tx in D.txs.items():
    v = hx(tx.get("value"))
    if v and not D.ints.get(h):
        c[(tx.get("to") or "").lower()] += 1; ex.append((h, v / 1e18, tx.get("to")))
print("txs with ETH value but no internal transfers:", len(ex)); print(c.most_common(10)); print(ex[:5])
# contracts that end a tx holding ETH net (not WETH, not builders): potential missing internals
hold = collections.Counter()
for h in D.txs:
    n = D.nets(h)
    for a, d in n.items():
        e = d.get("ETH", 0)
        if e > 1e-9 and a == (D.txs[h].get("to") or "").lower() and a != WETH: hold[a] += 1
print("tx.to addresses that keep ETH at the end of tx (count):", hold.most_common(12))
