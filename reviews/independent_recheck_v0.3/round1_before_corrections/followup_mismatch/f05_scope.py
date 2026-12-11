"""Границы проверки: сколько транзакций s09 вне «чистых» покупок/продаж s10 (флаги их не покрывают) и сводка по помеченным."""
import csv, json
from flib import *
R = "<review-dir>"
rows = list(csv.DictReader(open(R + "/s09_pool_vs_attributed.csv")))
f = lambda r, k: float(r[k])
nl = [r for r in rows if r["lp"] != "True" and f(r, "rows") > 0]
withpool = [r for r in nl if f(r, "pool_buy_w") > 0 or f(r, "pool_sell_w") > 0]
def pure(r):
    pb = ps = False
    if f(r, "pool_buy_w") > 0 and f(r, "attr_buy_w") > 0:
        nw = f(r, "pool_buy_w") - f(r, "pool_sell_w")
        pb = nw > 0 and 0.9 < f(r, "attr_buy_w") / nw < 1.02 and f(r, "attr_sell_w") == 0
    if f(r, "pool_sell_w") > 0 and f(r, "attr_sell_w") > 0:
        nw = f(r, "pool_sell_w") - f(r, "pool_buy_w")
        ps = nw > 0 and 0.98 < f(r, "attr_sell_w") / nw < 1.1 and f(r, "attr_buy_w") == 0
    return pb or ps
np_ = [r for r in withpool if not pure(r)]
print("all s09 rows", len(rows), "non-LP with journal rows", len(nl), "of them with WGNK pool legs", len(withpool), "pure (covered by s10 flags)", len(withpool) - len(np_), "not pure (outside flags)", len(np_))
d = load()
fl = list(csv.DictReader(open("f01_flags.csv")))
tot = sum(abs(float(r["diff"])) for r in fl)
print("flagged", len(fl), "sum |diff| USD", round(tot, 2), "window A", sum(r["win"] == "A" for r in fl), "B", sum(r["win"] == "B" for r in fl))
n_rows = n_match = n_paid_rows = 0; paid_addrs = set(); all_addrs = set()
for r in fl:
    L = ledger(d, r["tx"])
    for j in d["jr"][r["tx"]]:
        n_rows += 1; a = j["address"]; all_addrs.add(a)
        jt = json.loads(j["tokens"] or "{}"); own = L["tok"].get(a, {})
        m = all(abs(jt.get(k, 0) - own.get(k, 0)) < 1e-6 for k in set(jt) | set(own)); n_match += m
        reg = d["reg"].get(a); og = d["reg"].get(reg["owner_group"]) if reg else None
        p = any((x or {}).get(f"v{i}_paid") == "True" for x in (reg, og) for i in (1, 2, 3))
        if p: n_paid_rows += 1; paid_addrs.add(a)
        if not m: print("  NOT own-match:", r["tx"], a, "paid" if p else "not paid", j["tokens"], own, j["via_third_party"])
print("journal rows in flagged tx", n_rows, "own-money match", n_match, "rows of paid owners", n_paid_rows, "paid addrs", len(paid_addrs), "all addrs", len(all_addrs))
print(sorted(paid_addrs))
