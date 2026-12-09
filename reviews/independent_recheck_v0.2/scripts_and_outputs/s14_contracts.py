import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 70); pd.set_option("display.max_rows", 500)
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
# addresses that emit logs (contracts) and are model addresses
emit = collections.defaultdict(collections.Counter)
for h, rc in D.rcs.items():
    for lg in rc["logs"]:
        emit[lg["address"]][lg["topics"][0][:10] if lg["topics"] else ""] += 1
addrs = set(o.address)
rows = []
for a in addrs:
    g = o[o.address == a]
    self_tx = (g.tx_from == a).mean()
    rows.append(dict(address=a, n=len(g), self_tx_share=round(self_tx, 2), emits=sum(emit[a].values()) if a in emit else 0, topics=dict(emit[a].most_common(4)) if a in emit else {},
                     status=reg.gonka_address_status.get(a), cat=reg.category.get(a), honest=reg.honest_wgnk.get(a), v1=reg.v1_value_usd.get(a), v3=reg.v3_value_usd.get(a),
                     v3_gnk=reg.v3_gnk.get(a), v3_usdt=reg.v3_usdt.get(a), v3_eth=reg.v3_eth.get(a), n_buy=(g.d_wgnk > 0).sum(), n_sell=(g.d_wgnk < 0).sum()))
r = pd.DataFrame(rows)
c = r[(r.status == "smart contract - claim needed")].sort_values("v3", ascending=False)
print("smart-contract payees:", len(c), "paid v3>0:", (c.v3 > 0.01).sum(), "sum v3 value", c.v3.sum(), "sum v1", c.v1.sum())
print(c.head(60)[["address","n","self_tx_share","emits","topics","cat","honest","v1","v3","v3_gnk","v3_usdt","v3_eth","n_buy","n_sell"]].round(3).to_string())
# all smart contract payees in register (even w/o tx rows)
sc = reg[reg.gonka_address_status == "smart contract - claim needed"]
print("register smart contracts:", len(sc), "v3 paid:", sc.v3_paid.sum(), "v3 value sum:", sc.v3_value_usd.sum(), "gnk:", sc.v3_gnk.sum(), "usdt", sc.v3_usdt.sum(), "eth", sc.v3_eth.sum())
