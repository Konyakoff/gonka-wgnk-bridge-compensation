"""Все прямые переводы WGNK между двумя адресами-«людьми» после T0 (не пул, не служебный контракт, не ноль) — по сырому журналу Transfer.
Отдельно помечается, были ли в транзакции деньги у этих адресов. Результат: пары и список адресов для поиска денежных переводов между ними."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review"); sys.path.insert(0, "/v3/01_external_review/independent_review/baseline_copy/code")
import pandas as pd
from lib_ledger import *
from gonka_research.exploit_model import INFRA, HACKER_ETH
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
d = load(W + "/raw")
tr = pd.read_parquet(W + "/raw/eth/wgnk_transfers.parquet")
T0, T1 = 26443607, 26445519
skip = set(INFRA) | V3 | {PM, "0x" + "0" * 40}
post = tr[(tr.block_number >= T0) & ~tr.from_addr.isin(skip) & ~tr.to_addr.isin(skip) & (tr.from_addr != tr.to_addr)]
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
key = {(r.tx_hash, r.address): r for r in dl.itertuples()}
rows = []
for r in post.itertuples():
    L = ledger(d, r.tx_hash); px = price(d, L["block"])
    mf, mt = usd(L["tok"].get(r.from_addr, {}), px), usd(L["tok"].get(r.to_addr, {}), px)
    any_money = any(abs(usd(t, px)) >= 0.01 for t in L["tok"].values())
    kf, kt = key.get((r.tx_hash, r.from_addr)), key.get((r.tx_hash, r.to_addr))
    rows.append({"tx": r.tx_hash, "block": r.block_number, "win": "A" if r.block_number <= T1 else "B", "from": r.from_addr, "to": r.to_addr, "wgnk": r.value_wgnk,
                 "from_money_usd": mf, "to_money_usd": mt, "tx_has_money": any_money, "tx_from": L["from"],
                 "model_from_usd": kf.d_usd if kf else None, "model_to_usd": kt.d_usd if kt else None})
x = pd.DataFrame(rows)
x.to_csv(R + "/s12_direct_transfers.csv", index=False)
print("direct transfers:", len(x), "txs:", x.tx.nunique(), "≥1 WGNK:", int((x.wgnk >= 1).sum()), "in txs without any money:", int((~x.tx_has_money).sum()))
pl = x[(~x.tx_has_money) & (x.wgnk >= 1)]
pairs = pl.groupby(["from", "to"]).agg(n=("wgnk", "size"), wgnk=("wgnk", "sum"), first_block=("block", "min"), last_block=("block", "max")).reset_index()
print("directed pairs (plain, ≥1 WGNK):", len(pairs), "addresses:", len(set(pairs["from"]) | set(pairs["to"])))
pairs.to_csv(R + "/s12_plain_pairs.csv", index=False)
addrs = sorted((set(pairs["from"]) | set(pairs["to"])) - set(HACKER_ETH))
json.dump(addrs, open(R + "/s12_pair_addresses.json", "w"))
wm = x[x.tx_has_money & (x.wgnk >= 1)]
print("transfers ≥1 WGNK in txs WITH money:", len(wm), "; of them both ends without own money:", int(((wm.from_money_usd.abs() < 0.01) & (wm.to_money_usd.abs() < 0.01)).sum()))
