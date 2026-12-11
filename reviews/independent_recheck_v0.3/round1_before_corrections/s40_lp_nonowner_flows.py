"""Операции с ликвидностью по NFT-позициям: крупные (≥ 50 USD или ≥ 1000 WGNK) потоки у адресов, которые НЕ являются владельцем позиции на снимке/T1/T2."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
d = load(W + "/raw")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
pos = pd.read_parquet(f"{W}/model/parquet/lp_positions.parquet")
owners = {}
for r in pos.itertuples():
    if r.owner: owners.setdefault(r.pos, set()).add(r.owner)
INC, DEC, COL = "0x3067048beee31b25b2f1681f88dac838c8bba36af25bfb2b7cf7473a5847e35f", "0x26f6a048ee9138f2c0ce266f322cb99228e8d619ae2bff30c67f8dcf9d2377b4", "0x40d0efd1a53d60ecbf40971b9daf7dc90178c3aadc7aab1765632738fa8b8f01"
out = []
for h, g in dl[dl.is_lp_tx].groupby("tx_hash"):
    rc = d["rcs"][h]; L = ledger(d, h); ids = set()
    for lg in rc["logs"]:
        if lg["address"] == NPM and lg["topics"] and lg["topics"][0] in (INC, DEC, COL): ids.add(f"v3:{h2i(lg['topics'][1])}")
    for pid, sender, dliq, salt in L["v4mod"]:
        if sender == POSM: ids.add(f"v4:{salt}")
    own = set().union(*[owners.get(i, set()) for i in ids]) if ids else set()
    if not own: continue
    for r in g.itertuples():
        if r.address not in own and (abs(r.d_usd) >= 50 or abs(r.d_wgnk) >= 1000):
            out.append({"tx": h, "block": r.block, "win": r.win, "address": r.address, "d_wgnk": r.d_wgnk, "d_usd": r.d_usd, "owners": ";".join(sorted(own)), "tx_from": r.tx_from})
o = pd.DataFrame(out)
o.to_csv(R + "/s40_lp_nonowner_flows.csv", index=False)
pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 60)
print(len(o)); print(o.to_string() if len(o) else "")
