"""Сделки в пулах v4 с токеном без цены (AURS, UDS): кто, сколько, как модель оценила."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 70)
ch = pd.read_csv(R + "/s13_v4_swaps_chain.csv")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
x = ch[ch.win.isin(["A", "B"]) & ~ch.other.isin([USDT, USDC, "0x" + "0" * 40])]
for r in x.itertuples():
    g = dl[dl.tx_hash == r.tx]
    desc = "; ".join(f"{a[:10]} dW {w:.2f} usd {u:.4f} {hv or ''}" for a, w, u, hv in zip(g.address, g.d_wgnk, g.d_usd, g.valued_how))
    print(r.win, r.block, r.tx[:20], r.pool[:8], r.other[:8], f"wgnk {r.wgnk:>16.3f}", "|", desc[:200])
