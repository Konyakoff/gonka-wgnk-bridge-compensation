"""Операции с ликвидностью после T0: владелец позиции (по ownerOf на снимке/T1/T2) против адресов, которым модель отнесла деньги и WGNK транзакции.
Ловит случаи «вывел ликвидность на другой адрес» / «внёс за чужую позицию»."""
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
rows_by = {h: g for h, g in dl[dl.is_lp_tx].groupby("tx_hash")}
INC, DEC, COL = "0x3067048beee31b25b2f1681f88dac838c8bba36af25bfb2b7cf7473a5847e35f", "0x26f6a048ee9138f2c0ce266f322cb99228e8d619ae2bff30c67f8dcf9d2377b4", "0x40d0efd1a53d60ecbf40971b9daf7dc90178c3aadc7aab1765632738fa8b8f01"
out = []; n = 0
for h, g in rows_by.items():
    rc = d["rcs"][h]; L = ledger(d, h); ids = set()
    for lg in rc["logs"]:
        if lg["address"] == NPM and lg["topics"] and lg["topics"][0] in (INC, DEC, COL):
            ids.add(f"v3:{h2i(lg['topics'][1])}")
    for pid, sender, dliq, salt in L["v4mod"]:
        if sender == POSM: ids.add(f"v4:{salt}")
    if not ids: continue
    n += 1
    own = set().union(*[owners.get(i, set()) for i in ids])
    parties = set(g.loc[(g.d_usd.abs() >= 0.01) | (g.d_wgnk.abs() >= 1), "address"])
    if own and parties and not (own & parties):
        out.append({"tx": h, "block": int(g.block.iloc[0]), "positions": ";".join(sorted(ids)), "owners": ";".join(sorted(own)), "tx_from": L["from"],
                    "model_rows": "; ".join(f"{a} w{w:+.2f} ${u:+.2f}" for a, w, u in zip(g.address, g.d_wgnk, g.d_usd))})
    elif not own:
        out.append({"tx": h, "block": int(g.block.iloc[0]), "positions": ";".join(sorted(ids)), "owners": "UNKNOWN", "tx_from": L["from"],
                    "model_rows": "; ".join(f"{a} w{w:+.2f} ${u:+.2f}" for a, w, u in zip(g.address, g.d_wgnk, g.d_usd))})
o = pd.DataFrame(out)
o.to_csv(R + "/s36_lp_owner_vs_receiver.csv", index=False)
pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 150)
print("LP txs with NFT positions:", n, "| owner not among parties with money/WGNK:", len(o))
print(o.to_string() if len(o) else "")
