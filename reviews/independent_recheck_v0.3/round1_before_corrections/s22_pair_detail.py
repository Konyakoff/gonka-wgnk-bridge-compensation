"""Подробно по паре: хронология WGNK и денег между двумя адресами + строки модели.  usage: s22_pair_detail.py X Y [X Y ...] (префиксы адресов)"""
import sys, json, datetime
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
d = load(W + "/raw")
otc = json.load(open(W + "/raw/eth/otc_history.json"))["history"]
tr = pd.read_parquet(W + "/raw/eth/wgnk_transfers.parquet")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet").set_index("entity")
full = lambda p: next(a for a in list(otc) + list(pt.index) if a.startswith(p))
T = lambda ts: datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%m-%d %H:%M:%S")
args = sys.argv[1:]
for i in range(0, len(args), 2):
    x, y = full(args[i]), full(args[i + 1])
    print(f"\n######## X={x}  Y={y}")
    ev = []
    for r in tr[(tr.block_number >= 26429207) & (tr.from_addr.isin([x, y]) | tr.to_addr.isin([x, y]))].itertuples():
        ev.append((r.block_number, r.log_index, T(r.time), f"WGNK {r.value_wgnk:>16.4f} {'X' if r.from_addr == x else 'Y' if r.from_addr == y else r.from_addr[:10]} -> {'X' if r.to_addr == x else 'Y' if r.to_addr == y else r.to_addr[:10]}  tx {r.tx_hash}"))
    seen = set()
    for owner in (x, y):
        for action in ("tokentx", "txlist", "txlistinternal"):
            for r in (otc.get(owner) or {}).get(action) or []:
                f, t = (r.get("from") or "").lower(), (r.get("to") or "").lower()
                if str(r.get("isError") or "0") == "1": continue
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
                both = {f, t} == {x, y}
                if both or amt * (1750 if sym in ("ETH", "WETH") else 1) >= 20:
                    ev.append((int(r["blockNumber"]), 10 ** 6, T(r["timeStamp"]), f"{'**' if both else '  '}{sym:<5}{amt:>16.6f} {'X' if f == x else 'Y' if f == y else f[:10]} -> {'X' if t == x else 'Y' if t == y else t[:10]}  tx {r['hash']}"))
    for e in sorted(ev):
        print("  ", e[0], e[2], e[3])
    for a, nm in ((x, "X"), (y, "Y")):
        g = dl[dl.address == a]
        print(f"  model {nm}: rows {len(g)} sum d_wgnk {g.d_wgnk.sum():.4f} sum d_usd {g.d_usd.sum():.4f};", {c: round(float(pt.at[a, c]), 4) for c in ("honest_wgnk", "net_a_usd", "net_b_usd", "wgnk_end_wallet", "burn_pending_post", "v1_pay_gnk", "v1_pay_usdt", "v1_pay_usdc", "v1_pay_eth", "v3_pay_usdt", "v3_pay_usdc", "v3_pay_eth")} if a in pt.index else "not in payees")
