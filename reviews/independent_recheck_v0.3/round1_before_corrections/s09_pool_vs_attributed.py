"""По каждой транзакции набора: деньги, которые получили/отдали пулы Uniswap с WGNK (события Swap v3 и v4 из чеков),
против денег, которые модель отнесла адресам-покупателям/продавцам. Расхождения = деньги «ничьи» или «не тому»."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
d = load(W + "/raw")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
V3SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
v4p = {p["pool_id"]: p for p in d["v4x"]["pools"]}
rows_by = {h: g for h, g in dl.groupby("tx_hash")}
out = []
for h, rc in d["rcs"].items():
    if rc.get("status") != "0x1":
        continue
    blk = h2i(d["txs"][h]["blockNumber"]); px = price(d, blk)
    buy_usd = sell_usd = buy_w = sell_w = 0.0; unpriced = 0
    for lg in rc["logs"]:
        a = lg["address"]; tp = lg["topics"]
        if a in V3 and tp and tp[0] == V3SWAP:
            dd = lg["data"][2:]; a0, a1 = s256(dd[0:64]), s256(dd[64:128])     # amount0 = WGNK (пул получил +), amount1 = USDT
            if a0 < 0: buy_usd += a1 / 1e6; buy_w += -a0 / 1e9
            else: sell_usd += -a1 / 1e6; sell_w += a0 / 1e9
        elif a == PM and tp and tp[0] == V4SWAP and tp[1].lower() in v4p:
            p = v4p[tp[1].lower()]; dd = lg["data"][2:]; a0, a1 = s256(dd[0:64]), s256(dd[64:128])
            w, o, oc = (a0, a1, p["currency1"]) if p["currency0"] == WG else (a1, a0, p["currency0"])
            if oc in (USDT, USDC): u = abs(o) / 1e6
            elif oc == DAI: u = abs(o) / 1e18
            elif oc in ("0x" + "0" * 40, WETH): u = abs(o) / 1e18 * px
            else: unpriced += 1; u = 0.0
            if w > 0: buy_usd += u; buy_w += w / 1e9       # своппер получил WGNK
            else: sell_usd += u; sell_w += -w / 1e9
    g = rows_by.get(h)
    ab = as_ = abw = asw = 0.0; n = 0; lp = False
    if g is not None:
        n = len(g); lp = bool(g.is_lp_tx.any())
        ab = float(-g.loc[g.d_wgnk > 0, "d_usd"].sum()); abw = float(g.loc[g.d_wgnk > 0, "d_wgnk"].sum())
        as_ = float(g.loc[g.d_wgnk < 0, "d_usd"].sum()); asw = float(-g.loc[g.d_wgnk < 0, "d_wgnk"].sum())
    if buy_w or sell_w or n:
        out.append({"tx": h, "block": blk, "win": "A" if blk <= 26445519 else "B", "lp": lp, "rows": n, "pool_buy_usd": buy_usd, "pool_buy_w": buy_w, "pool_sell_usd": sell_usd, "pool_sell_w": sell_w,
                    "attr_buy_usd": ab, "attr_buy_w": abw, "attr_sell_usd": as_, "attr_sell_w": asw, "unpriced_legs": unpriced})
o = pd.DataFrame(out)
o["net_pool_w"] = o.pool_buy_w - o.pool_sell_w; o["net_attr_w"] = o.attr_buy_w - o.attr_sell_w
o["d_buy"] = o.attr_buy_usd - o.pool_buy_usd; o["d_sell"] = o.attr_sell_usd - o.pool_sell_usd
o.to_csv(R + "/s09_pool_vs_attributed.csv", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60)
nl = o[~o.lp]
print("txs:", len(o), "non-lp:", len(nl))
print("pool swaps but no model rows:", int(((o.rows == 0) & ((o.pool_buy_w > 0) | (o.pool_sell_w > 0))).sum()))
print(o[(o.rows == 0) & ((o.pool_buy_w > 0) | (o.pool_sell_w > 0))][["tx", "block", "pool_buy_usd", "pool_buy_w", "pool_sell_usd", "pool_sell_w"]].sort_values("pool_buy_usd").tail(15).to_string())
for win in "AB":
    x = nl[nl.win == win]
    print(win, "pool buy usd", round(x.pool_buy_usd.sum(), 2), "attr buy usd", round(x.attr_buy_usd.sum(), 2), "| pool sell usd", round(x.pool_sell_usd.sum(), 2), "attr sell usd", round(x.attr_sell_usd.sum(), 2))
