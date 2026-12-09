import sys, json
sys.path.insert(0, "/v/01_external_review/independent_review")
from lib import *
D = Data()
pref = ["0x76f6c92fcbcf", "0x7f0a26e7464b", "0xb02ad22ac6ae", "0xb319582dd191", "0x332530fc021f", "0xf3221e1a945d", "0xe61caec1f1b4", "0x046c72cc28fc", "0x16f41e18d3fd", "0x5058dffa8315", "0x1a2ed96cd049", "0x2b463e82c5eb", "0x976a21642ca9", "0x001b67abf3bd"]
for p in pref:
    print([h for h in D.txs if h.startswith(p)][0], D.block([h for h in D.txs if h.startswith(p)][0]))
toks = set()
for h in D.txs:
    for kind, tok, f, to, amt, li in D.ledger(h):
        if tok.startswith("0x") and tok[:12] in ("0xfaba6f8e4a", "0x2162fdb116", "0xaca92e438d", "0x6c3ea90364", "0x1b0f6590d2", "0x3c3a81e81d", "0x582d872a1b", "0x42eb53e9d6"): toks.add(tok)
print(sorted(toks))
