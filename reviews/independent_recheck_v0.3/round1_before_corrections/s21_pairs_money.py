"""Класс претензии 1: простой перевод WGNK X→Y после T0 и деньги между X и Y отдельными транзакциями (история адресов из сырых данных модели, otc_history).
Для каждой направленной пары: что получил/заплатил каждый по модели, выплаты, платежи навстречу WGNK (Y→X после перевода) и по ходу (X→Y)."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 50)
d = load(W + "/raw")
otc = json.load(open(W + "/raw/eth/otc_history.json"))
print("otc_history: start_block", otc["start_block"], "addresses", len(otc["history"]), "cut:", otc["cut"])
maxb = max(int(r["blockNumber"]) for h in otc["history"].values() for a in h.values() for r in a)
print("max block in history:", maxb)
pairs = pd.read_csv(R + "/s12_plain_pairs.csv")
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet").set_index("entity")
p0 = 0.1428805236181846; EX = 1729.1468
def val(a, v):
    if a not in pt.index: return 0.0
    return float(pt.at[a, f"{v}_pay_gnk"] * p0 + pt.at[a, f"{v}_pay_usdt"] + pt.at[a, f"{v}_pay_usdc"] + pt.at[a, f"{v}_pay_dai"] + pt.at[a, f"{v}_pay_eth"] * EX)
def money(a, b):
    rows, seen = [], set()
    for owner in (a, b):
        h = otc["history"].get(owner) or {}
        for action in ("tokentx", "txlist", "txlistinternal"):
            for r in h.get(action) or []:
                f, t = (r.get("from") or "").lower(), (r.get("to") or "").lower()
                if {f, t} != {a, b} or str(r.get("isError") or "0") == "1": continue
                if action == "tokentx":
                    c = (r.get("contractAddress") or "").lower()
                    if c not in MONEY: continue
                    sym, dec = MONEY[c]
                else: sym, dec = "ETH", 18
                amt = int(r.get("value") or 0) / 10 ** dec
                if amt <= 0: continue
                k = (r["hash"], action, f, t, sym, r.get("value"))
                if k in seen: continue
                seen.add(k)
                blk = int(r["blockNumber"])
                rows.append({"tx": r["hash"], "block": blk, "from": f, "to": t, "token": sym, "amount": amt, "usd": amt * (price(d, blk) if sym in ("ETH", "WETH") else 1.0)})
    return rows
out = []
for r in pairs.itertuples():
    x, y = r._1, r.to
    m = money(x, y)
    counter = [q for q in m if q["from"] == y and q["to"] == x and q["block"] >= r.first_block]
    counter_pre = [q for q in m if q["from"] == y and q["to"] == x and q["block"] < r.first_block]
    along = [q for q in m if q["from"] == x and q["to"] == y]
    g = lambda a, c: float(pt.at[a, c]) if a in pt.index else 0.0
    out.append({"from": x, "to": y, "n": r.n, "wgnk": r.wgnk, "first_block": r.first_block,
                "from_b0": g(x, "honest_wgnk"), "to_b0": g(y, "honest_wgnk"), "from_netA": g(x, "net_a_usd"), "from_netB": g(x, "net_b_usd"), "to_netA": g(y, "net_a_usd"), "to_netB": g(y, "net_b_usd"),
                "from_v1": val(x, "v1"), "from_v3": val(x, "v3"), "to_v1": val(y, "v1"), "to_v3": val(y, "v3"),
                "counter_after_usd": sum(q["usd"] for q in counter), "counter_before_usd": sum(q["usd"] for q in counter_pre), "along_usd": sum(q["usd"] for q in along),
                "counter_after": json.dumps([[q["tx"], q["block"], q["token"], round(q["amount"], 6)] for q in counter]),
                "along": json.dumps([[q["tx"], q["block"], q["token"], round(q["amount"], 6)] for q in along]),
                "in_history": x in otc["history"] and y in otc["history"]})
o = pd.DataFrame(out)
o.to_csv(R + "/s21_pairs_money.csv", index=False)
print("directed pairs:", len(o), "both in history:", int(o.in_history.sum()), "with counter-payment after ≥ $1:", int((o.counter_after_usd >= 1).sum()), "sum", round(o.counter_after_usd.sum(), 2))
c = ["from", "to", "wgnk", "first_block", "from_b0", "from_netA", "to_netA", "to_netB", "from_v1", "from_v3", "to_v1", "to_v3", "counter_after_usd", "counter_before_usd", "along_usd"]
o["from"] = o["from"].str[:12]; o["to"] = o["to"].str[:12]
print(o[(o.counter_after_usd >= 0.5) | (o.along_usd >= 0.5) | (o.counter_before_usd >= 0.5)].sort_values("counter_after_usd", ascending=False)[c].round(2).to_string())
