"""Претензия 2: события Swap пулов v4 с WGNK из сети против набора транзакций модели. Какие транзакции со сделками пропущены."""
import json, gzip, csv
from collections import Counter, defaultdict
T0, T1, T2 = 26_443_607, 26_445_519, 26_475_449
SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
MOD = "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec"
DON = "0x29ef05caaff9404b7cb6d1c0e9bbae9eaa7ab2541feba1a9c4248594c08156cb"
INIT = "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
WG = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
USDT, USDC = "0xdac17f958d2ee523a2206206994597c13d831ec7", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
pools = json.load(open("s04_v4_pools_chain.json"))
ev = json.load(gzip.open("s04_v4_events_chain.json.gz"))
base = json.load(open("work_base/raw/eth/v4_extra.json"))
bp = {p["pool_id"] for p in base["pools"]}
cp = {p["pool_id"]: p for p in pools}
print("pools: chain", len(cp), "(≤T2:", sum(p["block"] <= T2 for p in pools), ") baseline", len(bp), "missing in baseline:", [p for p in cp if p not in bp and cp[p]["block"] <= T2], "extra in baseline:", bp - set(cp))
print("pools created after T2 (out of scope):", [(p["pool_id"][:12], p["block"]) for p in pools if p["block"] > T2])
print("event kinds:", Counter({SWAP: "Swap", MOD: "Modify", DON: "Donate", INIT: "Initialize"}.get(e["topics"][0], e["topics"][0][:10]) for e in ev))
rcs = json.load(open("work_base/raw/eth/post_receipts.json"))
mods = set()
import subprocess
s256 = lambda x: (int(x, 16) - (1 << 256)) if int(x, 16) >> 255 else int(x, 16)
rows = []
for e in ev:
    if e["topics"][0] != SWAP:
        continue
    b = int(e["blockNumber"], 16); p = cp[e["topics"][1].lower()]
    dd = e["data"][2:]; a0, a1 = s256(dd[0:64]), s256(dd[64:128])
    w, o, oc = (a0, a1, p["currency1"]) if p["currency0"] == WG else (a1, a0, p["currency0"])
    rows.append({"tx": e["transactionHash"].lower(), "block": b, "log": int(e["logIndex"], 16), "pool": p["pool_id"], "other": oc, "wgnk": w / 1e9, "other_raw": o,
                 "sender": "0x" + e["topics"][2][-40:], "in_model": e["transactionHash"].lower() in rcs})
win = lambda b: "pre" if b < T0 else ("A" if b <= T1 else ("B" if b <= T2 else "post"))
for r in rows:
    r["win"] = win(r["block"])
    r["usd_stable"] = abs(r["other_raw"]) / 1e6 if r["other"] in (USDT, USDC) else None
c = Counter((r["win"], r["in_model"]) for r in rows)
print("swap events by window / in model set:", dict(c))
miss = [r for r in rows if r["win"] in "AB" and not r["in_model"]]
print("missing swap events in A/B:", len(miss), "txs:", len({r["tx"] for r in miss}))
for r in miss:
    print("  ", r["win"], r["block"], r["tx"], r["pool"][:10], "wgnk", r["wgnk"], "other", r["other"][:8], r["other_raw"], r["sender"])
with open("s13_v4_swaps_chain.csv", "w", newline="") as f:
    w_ = csv.DictWriter(f, fieldnames=list(rows[0])); w_.writeheader(); w_.writerows(rows)
# события Modify/Donate вне набора
for kind, t in (("Modify", MOD), ("Donate", DON)):
    x = [e for e in ev if e["topics"][0] == t and T0 <= int(e["blockNumber"], 16) <= T2]
    print(kind, "events in A/B:", len(x), "txs not in model set:", sorted({e["transactionHash"] for e in x if e["transactionHash"].lower() not in rcs}))
