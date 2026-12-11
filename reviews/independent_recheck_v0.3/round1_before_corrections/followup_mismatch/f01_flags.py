"""Воспроизведение списка помеченных транзакций: фильтры s10_mismatch.py поверх s09_pool_vs_attributed.csv (без pandas)."""
import csv
R = "<review-dir>"
rows = list(csv.DictReader(open(R + "/s09_pool_vs_attributed.csv")))
NUM = ["rows", "pool_buy_usd", "pool_buy_w", "pool_sell_usd", "pool_sell_w", "attr_buy_usd", "attr_buy_w", "attr_sell_usd", "attr_sell_w", "unpriced_legs"]
out = []; npb = nps = 0
for r in rows:
    for k in NUM: r[k] = float(r[k])
    r["block"] = int(r["block"])
    if r["lp"] == "True" or r["rows"] <= 0: continue
    if r["pool_buy_w"] > 0 and r["attr_buy_w"] > 0:
        nw = r["pool_buy_w"] - r["pool_sell_w"]; nu = r["pool_buy_usd"] - r["pool_sell_usd"]
        wr = r["attr_buy_w"] / nw if nw > 0 else float("nan"); ur = r["attr_buy_usd"] / nu if nu > 0 else float("nan")
        if 0.9 < wr < 1.02 and r["attr_sell_w"] == 0:
            npb += 1
            if ur < 0.8: out.append({**r, "flag": "buy<80%", "usd_ratio": ur, "diff": r["attr_buy_usd"] - nu})
            if ur > 1.25: out.append({**r, "flag": "buy>125%", "usd_ratio": ur, "diff": r["attr_buy_usd"] - nu})
    if r["pool_sell_w"] > 0 and r["attr_sell_w"] > 0:
        nw = r["pool_sell_w"] - r["pool_buy_w"]; nu = r["pool_sell_usd"] - r["pool_buy_usd"]
        wr = r["attr_sell_w"] / nw if nw > 0 else float("nan"); ur = r["attr_sell_usd"] / nu if nu > 0 else float("nan")
        if 0.98 < wr < 1.1 and r["attr_buy_w"] == 0:
            nps += 1
            if ur < 0.8: out.append({**r, "flag": "sell<80%", "usd_ratio": ur, "diff": r["attr_sell_usd"] - nu})
            if ur > 1.25: out.append({**r, "flag": "sell>125%", "usd_ratio": ur, "diff": r["attr_sell_usd"] - nu})
out.sort(key=lambda r: -abs(r["diff"]))
from collections import Counter
print("pure buys", npb, "pure sells", nps, "flag rows", len(out), "unique tx", len({r["tx"] for r in out}))
print(Counter(r["flag"] for r in out))
w = csv.DictWriter(open("f01_flags.csv", "w", newline=""), fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
for i, r in enumerate(out):
    print(f"{i+1:>3} {r['tx']} {r['block']} {r['win']} {r['flag']:<9} poolB {r['pool_buy_usd']:>11.2f} poolS {r['pool_sell_usd']:>11.2f} attrB {r['attr_buy_usd']:>11.2f} attrS {r['attr_sell_usd']:>11.2f} ratio {r['usd_ratio']:>7.3f} diff {r['diff']:>10.2f} unpr {int(r['unpriced_legs'])}")
