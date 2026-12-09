import pandas as pd, json, pickle
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 60)
n = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address"); g = pd.read_csv("/out/r3_grouped_register.csv").set_index("payee_eth_address"); b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address")
for nm, df in (("v0.1", b), ("grouped", g), ("final", n)):
    h = df[df.category == "hacker"]; print(nm, "hacker rows:", [(a, int(df.at[a, "group_size"]), df.at[a, "all_addresses"]) for a in h.index])
pp = pd.read_csv("/v/02_work_v0.2/model/critique/plain_transfer_pairs.csv")
hp = pp[pp.hacker.astype(str).str.lower() == "true"]; print("plain-transfer pairs involving the attacker:", len(hp)); print(hp[["addr_1", "addr_2", "via_hub", "would_merge_under_v01_rule", "wgnk_1_to_2", "wgnk_2_to_1"]].to_string())
H = "0x6650a1cb0c3b970a0e4ced26984fe06db7844d80"
rows = pickle.load(open("/out/r3_engine_rows.pkl", "rb"))
# who received WGNK from the attacker in transactions without money (my ledger): direct recipients
import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
from lib import *
D = Data(); rec = {}
for h in D.txs:
    for kind, t, f, to, amt, li in D.ledger(h):
        if t == "WGNK" and f == H and amt >= 1 and to in n.index: rec.setdefault(to, 0.0); rec[to] += amt
x = n.loc[list(rec), ["category", "honest_wgnk", "net_a_usd", "net_b_usd", "v1_gnk", "v3_gnk", "v3_usdt", "v3_eth", "v3_value_usd"]].copy(); x["wgnk_from_attacker"] = pd.Series(rec)
print("register addresses that received WGNK directly from the attacker:", len(x)); print(x.sort_values("wgnk_from_attacker", ascending=False).round(3).to_string())
# pool-pair candidates: third factory pool
print(n.loc[["0xcc2ba2b5e06f9d938546b8ceaf2c5f81be704907", "0xeba0c31afa192c7921320598c8cc4506c0cfe6d1", "0xfad497df04ab47a93dd946ee1b545e740a5b3039"], ["owner_group", "group_size", "category", "honest_wgnk", "net_a_usd", "net_b_usd", "v1_value_usd", "v2_value_usd", "v3_value_usd"]].to_string())
