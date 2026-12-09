import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, numpy as np, collections
from lib import *
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 44); pd.set_option("display.max_rows", 900)
D = Data()
o = pd.read_csv("/out/r2_scan_rows.csv"); reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
n = o[(~o.is_lp) & (o.d_wgnk.abs() >= 1)].copy()
n["side"] = np.sign(n.d_wgnk)
sw = n.groupby(["tx", "side"]).d_wgnk.transform(lambda x: x.abs().sum()); n["share"] = n.d_wgnk.abs() / sw
n["nside"] = n.groupby(["tx", "side"]).address.transform("count")
n["nomoney_raw"] = n.own_usd.abs() < 0.01
cr = n[(n.share < 0.10) & n.nomoney_raw].copy()
# tx has money or other tokens at all?
def txfeat(h):
    mv = D.ledger(h); return any(m[1] != "WGNK" for m in mv)
cr["tx_nonplain"] = cr.tx.map(txfeat)
cr = cr[cr.tx_nonplain]
# how the address behaves elsewhere
beh = o.groupby("address").agg(n_all=("tx", "count"), n_own=("own_usd", lambda x: (x.abs() >= 0.01).sum()), sender=("tx_from", lambda x: 0))
cr["n_all"] = cr.address.map(o.groupby("address").size()); cr["n_ownmoney_rows"] = cr.address.map(o[o.own_usd.abs() >= 0.01].groupby("address").size()).fillna(0)
cr["is_sender"] = cr.address == cr.tx_from; cr["cat"] = cr.address.map(reg.category); cr["v3"] = cr.address.map(reg.v3_value_usd).round(2); cr["honest"] = cr.address.map(reg.honest_wgnk).round(1)
cr["status"] = cr.address.map(reg.gonka_address_status).str[:14]
print("no-money movers with <10% of their side:", len(cr), "addresses:", cr.address.nunique(), "| with money still attributed in c5:", (cr.model_usd.abs() >= 0.01).sum())
s = cr.groupby("address").agg(rows=("tx", "count"), max_share=("share", "max"), wgnk=("d_wgnk", "sum"), cand_usd=("cand_usd", "sum"), c5_usd=("model_usd", "sum"), sender_rows=("is_sender", "sum"), n_all=("n_all", "first"), own_rows=("n_ownmoney_rows", "first"), cat=("cat", "first"), honest=("honest", "first"), v3=("v3", "first"), status=("status", "first")).sort_values("cand_usd")
print(s.round(4).to_string())
print(cr[cr.model_usd.abs() >= 0.01][["tx", "address", "d_wgnk", "share", "model_usd", "via", "how"]].to_string())
# ambiguous shares 10%..90% among no-money movers in multi-mover sides
amb = n[(n.share >= 0.10) & (n.share <= 0.90) & n.nomoney_raw & (n.nside > 1)]
amb = amb[amb.tx.map(txfeat)]
print("no-money movers with share between 10% and 90%:", len(amb)); print(amb[["tx", "address", "d_wgnk", "share", "cand_usd", "model_usd", "via", "how"]].round(4).to_string())
