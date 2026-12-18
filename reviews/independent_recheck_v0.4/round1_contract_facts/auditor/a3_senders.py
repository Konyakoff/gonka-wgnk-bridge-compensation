from lib import rpc, SNAP
import json, csv, time
from collections import Counter, defaultdict
SRC = "public_hist"
L = json.load(open("wgnk_logs.json"))["logs"]
rows = list(csv.DictReader(open("/a/03_registry/contract_decisions.csv", encoding="utf-8")))
cache = {}
def tx(h):
    if h not in cache:
        time.sleep(0.12)
        t = rpc("eth", "eth_getTransactionByHash", [h], source=SRC)
        cache[h] = (t["from"].lower(), (t.get("to") or "").lower())
    return cache[h]
codec = {}
def kind(a):
    if a not in codec:
        time.sleep(0.12)
        cd = rpc("eth", "eth_getCode", [a, "latest"], source=SRC)
        codec[a] = "key" if cd in ("0x", "") else ("key+7702" if cd.startswith("0xef0100") else "contract")
    return codec[a]
for i, r in enumerate(rows, 1):
    a = r["contract"]
    out = [l for l in L if l["f"] == a and l["b"] <= SNAP]
    if not out:
        continue
    txs = sorted(set(l["tx"] for l in out))
    snd = Counter(); tos = Counter(); direct = 0; recips = Counter()
    for h in txs:
        f, t = tx(h); snd[f] += 1; tos[t] += 1; direct += (t == a)
    for l in out: recips[l["t"]] += 1
    print(f"ROW {i} {a} out_transfers={len(out)} out_txs={len(txs)} senders={len(snd)} direct={direct}")
    print("   senders:", [(k, v, kind(k)) for k, v in snd.most_common(15)])
    print("   tx.to  :", tos.most_common(6))
    print("   recipients(top):", recips.most_common(5), flush=True)
print("\n=== ROW 19 all transfers of 0xa1e16bc4 ===")
a = "0xa1e16bc461142117207382f02f365407722bfca7"
for l in L:
    if a in (l["f"], l["t"]):
        print("  blk", l["b"], "from", l["f"], "to", l["t"], l["v"] / 1e9, "tx.from/to", tx(l["tx"]), "snap" if l["b"] <= SNAP else "after")
print("\n=== ROW 20 transfers to 0x0faeb60e ===")
a = "0x0faeb60e1b406c2f84454f169a2512a5792e1aa8"
s = Counter(); tt = Counter(); ff = Counter(); blocks = []
for l in L:
    if l["t"] == a:
        f, t = tx(l["tx"]); s[f] += 1; tt[t] += 1; ff[l["f"]] += 1; blocks.append(l["b"])
print("  n", len(blocks), "blocks", min(blocks), max(blocks), "tx senders", [(k, v, kind(k)) for k, v in s.items()], "tx.to", tt.most_common(), "transfer from", ff.most_common())
print("  outgoing of it:", [(l["b"], l["t"], l["v"] / 1e9) for l in L if l["f"] == a])
print("\n=== ROW 21 transfers of 0xead01808 ===")
a = "0xead01808c8b8271f0a150cafee9a9e65dc79d4f1"
for l in L:
    if a in (l["f"], l["t"]):
        print("  blk", l["b"], "tx", l["tx"], "from", l["f"], "to", l["t"], l["v"] / 1e9, "tx.from/to", tx(l["tx"]))
print("\n=== ROW 14: who received from fee vault, and incoming after snap ===")
a = "0x00700052c0608f670705380a4900e0a8080010cc"
for l in L:
    if l["f"] == a:
        print("  out blk", l["b"], "to", l["t"], l["v"] / 1e9, "tx.from/to", tx(l["tx"]))
print("\n=== ROW 2: the single out ===")
a = "0xcd654003e2fb3d5c517329cf8dc84ccd78d0b2c7"
for l in L:
    if l["f"] == a:
        print("  out blk", l["b"], "to", l["t"], l["v"] / 1e9, "tx.from/to", tx(l["tx"]))
vault = "0xa9298e4ab79e68d69069039cb149c2c2ff3d6f0a"
print("  vault WGNK transfers in/out up to snap:", sum(1 for l in L if l["t"] == vault and l["b"] <= SNAP), sum(1 for l in L if l["f"] == vault and l["b"] <= SNAP))
for l in L:
    if l["f"] == vault: print("   vault out blk", l["b"], "to", l["t"], l["v"] / 1e9)
v2 = "0x45a6e007c874ffc6321d6fb90eac272dd6864bfa"
print("  0x45a6e007 WGNK in/out all time:", sum(1 for l in L if l["t"] == v2), sum(1 for l in L if l["f"] == v2))
for l in L:
    if l["f"] == v2: print("   0x45a6 out blk", l["b"], "to", l["t"], l["v"] / 1e9)
