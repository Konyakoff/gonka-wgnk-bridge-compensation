import sys, json
sys.path.insert(0, "/v/01_external_review/independent_review")
from lib import *
D = Data()
for h in sys.argv[1:]:
    h = [k for k in D.txs if k.startswith(h)][0]
    print("\n", h, "from", D.txs[h]["from"], "to", D.txs[h].get("to"), "input", D.txs[h].get("input", "")[:74])
    for lg in D.rcs[h]["logs"]:
        print("  ", lg["address"], [t[:18] + ("…" + t[-40:] if len(t) > 40 else "") for t in lg["topics"]], lg["data"][:200])
