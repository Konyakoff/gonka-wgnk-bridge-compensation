import pandas as pd, json
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 90)
M = "/v/02_work_v0.2/model/"
c = json.load(open(M + "critique.json"))["checks"]
print("one_address_principle:", json.dumps(c["one_address_principle"], ensure_ascii=False))
ag = c["address_groups"]; print("address_groups:", json.dumps({k: v for k, v in ag.items() if not isinstance(v, (list, dict)) or k in ("payee_not_holder",)}, ensure_ascii=False)[:900])
print(open(M + "critique/address_groups.csv").read()[:900])
s = json.load(open(M + "summary_three_options.json")); print("counts:", s["counts"]); print("checks:", s["checks"]); print("bridge_in_flight:", s["bridge_in_flight"])
mine = pd.read_csv("/out/r3_my_register.csv").set_index("address"); n = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
dif = ((mine.v1_value - mine.v3_value).abs() > 0.01) | ((mine.v1_value - mine.v2_value).abs() > 0.01)
print("my counts: owners", mine.owner.nunique(), "| paid v3", int(mine.v3_paid.sum()), "| paid in any option", int((mine.v1_paid | mine.v2_paid | mine.v3_paid).sum()), "| differs & v3 paid", int((dif & mine.v3_paid).sum()), "| same", int((mine.v3_paid & ~dif).sum()), "| has_b owners", int(mine.drop_duplicates("owner").has_b.sum()))
pt = pd.read_parquet("/work/f1/model/parquet/payees.parquet").set_index("entity")
print("payees.parquet differs flag vs mine:", int((pt.loc[mine.index, "differs"].astype(bool) != dif).sum()), "| owner col == my owner (pairs keyed differently):", int((pt.loc[mine.index, "owner"] != mine.owner).sum()), "| group_size:", pt.group_size.value_counts().to_dict())
# pairs rows
print(n.loc[["0xb2423de403f9944cde3799daff8ed2f6d78f8e76", "0xf7c99bdbdbde5a179d78b0fb9c72932348ccfb68", "0x437a7520c38d794cf9d5fbe01ae4ea99d04d55d8", "0x115d27453a4f8283ac18100aed0ca694fada1717"], ["owner_group", "group_size", "all_addresses", "category", "gonka_address_status", "net_b_usd", "v2_usdt", "v3_usdt", "v3_usdc", "v3_paid"]].to_string())
low = pd.read_csv("/v/02_work_v0.2/registers/below_payout_threshold.csv"); print("0x4b42bc73… in below-threshold list:", "0x4b42bc73423bc6fa243c2f164cb8974ac83a4cf6" in set(low.payee_eth_address))
# LP owners among former groups
t = pd.read_csv("/out/r3_former_groups.csv"); pos = pd.read_parquet("/work/f1/model/parquet/lp_positions.parquet")
lpown = set(pos[(pos.wgnk.abs() > 0) | (pos.money_amount.abs() > 0)].owner.str.lower())
x = t[t.a.isin(lpown)]; print("former-group addresses that own LP positions:", len(x)); print(x[["group", "a", "honest", "net_a", "net_b", "v3_old", "v3_new", "cat_old", "cat_new", "changed"]].round(3).to_string())
print("category changes among former-group addresses:", int((t.cat_old != t.cat_new).sum()), t[t.cat_old != t.cat_new].groupby(["cat_old", "cat_new"]).size().to_dict())
# net_a/net_b columns: per-address now
print("pending burns csv head:"); print(open(M + "critique/pending_burns_after_attack.csv").read()[:600])
# docs still describing clusters
import subprocess
