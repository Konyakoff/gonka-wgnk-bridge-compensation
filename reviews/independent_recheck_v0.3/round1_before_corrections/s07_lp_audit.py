"""Операции с ликвидностью: кто в транзакции двигал деньги, но не попал в строки модели (класс претензии 3)."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review"); sys.path.insert(0, "/v3/01_external_review/independent_review/baseline_copy/code")
import pandas as pd
from lib_ledger import *
from gonka_research.exploit_model import INFRA, ROUTE_HOPS, BUILDERS
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
d = load(W + "/raw")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
rows_by = {h: g for h, g in dl.groupby("tx_hash")}
lp = pd.read_parquet(W + "/raw/db/lp_events.parquet"); v4m = pd.read_parquet(W + "/raw/eth/v4_modify.parquet")
T0 = 26443607
lp_tx = set(lp.loc[(lp.block_number >= T0) & (lp.pool_version == "v3"), "tx_hash"].str.lower()) | set(v4m.loc[v4m.block_number >= T0, "tx_hash"])
pools = V3 | {PM}
out = []
for h in sorted(lp_tx):
    if h not in d["rcs"] or d["rcs"][h].get("status") != "0x1":
        continue
    L = ledger(d, h); px = price(d, L["block"])
    g = rows_by.get(h); cand = set(g.address) if g is not None else set()
    miner = d["miner"].get(str(L["block"]))
    for a, t in L["tok"].items():
        u = usd(t, px)
        if a in cand or a in INFRA or a in pools or abs(u) < 0.01:
            continue
        vals = [v for v in t.values()]
        out.append({"tx": h, "block": L["block"], "win": "A" if L["block"] <= 26445519 else "B", "addr": a, "usd": round(u, 6), "tokens": json.dumps({k: round(v, 9) for k, v in t.items()}),
                    "is_tx_from": a == L["from"], "is_miner": a == miner or a in BUILDERS, "route_hop": a in ROUTE_HOPS, "moves_other_token": a in L["other"],
                    "one_sided": all(v > 0 for v in vals) or all(v < 0 for v in vals), "d_wgnk": L["dw"].get(a, 0.0),
                    "gets_nft": any(n[3] == a for n in L["nft"]), "tx_from": L["from"], "tx_to": L["to"], "cand": ";".join(sorted(cand)),
                    "cand_usd": round(float(g.d_usd.sum()), 6) if g is not None else 0.0})
o = pd.DataFrame(out)
o.to_csv(R + "/s07_lp_unattributed_money.csv", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 60)
print("lp txs:", len(lp_tx), "rows flagged:", len(o), "txs:", o.tx.nunique())
print(o.groupby(["is_tx_from", "is_miner", "route_hop", "moves_other_token", "one_sided"]).agg(n=("usd", "size"), usd=("usd", "sum"), absusd=("usd", lambda s: s.abs().sum())).to_string())
x = o[~o.is_miner]
print(x.sort_values("usd")[["tx", "block", "win", "addr", "usd", "tokens", "is_tx_from", "gets_nft", "moves_other_token", "one_sided", "cand_usd"]].to_string())
