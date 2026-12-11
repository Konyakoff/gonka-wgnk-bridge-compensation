"""Позиции ликвидности, выпущенные после T0: конечный получатель NFT в транзакции выпуска против адресов, которым модель отнесла деньги и WGNK этой транзакции.
И любые последующие передачи NFT этих позиций (кроме выпуска/сжигания) внутри набора транзакций."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
d = load(W + "/raw")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
rows_by = {h: g for h, g in dl.groupby("tx_hash")}
Z = "0x" + "0" * 40
n = 0; bad = []; moves = []
for h, rc in d["rcs"].items():
    if rc.get("status") != "0x1": continue
    L = ledger(d, h)
    nf = [x for x in L["nft"] if x[0] in (NPM, POSM)]
    if not nf: continue
    minted = {(c, i) for c, i, f, t in nf if f == Z}
    final = {}
    for c, i, f, t in nf:
        final[(c, i)] = t
        if f != Z and t != Z: moves.append({"tx": h, "block": L["block"], "contract": "v3" if c == NPM else "v4", "id": i, "from": f, "to": t, "minted_in_tx": (c, i) in minted})
    g = rows_by.get(h); cand = set(g.address) if g is not None else set()
    for k in minted:
        n += 1
        if final[k] != Z and final[k] not in cand:
            px = price(d, L["block"])
            bad.append({"tx": h, "block": L["block"], "nft": f"{'v3' if k[0] == NPM else 'v4'}:{k[1]}", "final_holder": final[k], "holder_money_usd": usd(L["tok"].get(final[k], {}), px),
                        "tx_from": L["from"], "model_rows": "; ".join(f"{a[:10]} {u:+.4f}" for a, u in zip(g.address, g.d_usd)) if g is not None else ""})
print("NFT minted in dataset txs after T0:", n, "| final holder not among model rows:", len(bad))
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 100)
print(pd.DataFrame(bad).to_string())
print("NFT transfers between two addresses:", len(moves)); print(pd.DataFrame(moves).to_string())
pd.DataFrame(bad).to_csv(R + "/s28_nft_holder_not_party.csv", index=False)
