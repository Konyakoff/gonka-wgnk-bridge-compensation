import pandas as pd, json
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 90)
n = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address"); g = pd.read_csv("/out/r3_grouped_register.csv").set_index("payee_eth_address")
mine = pd.read_csv("/out/r3_my_register.csv").set_index("address").loc[n.index]
dif = ((mine.v1_value - mine.v3_value).abs() > 0.01) | ((mine.v1_value - mine.v2_value).abs() > 0.01)
pt = pd.read_parquet("/work/f1/model/parquet/payees.parquet").set_index("entity").loc[n.index]
print("differs flag vs mine:", int((pt["differs"].astype(bool) != dif).sum()), "| group_size:", pt.group_size.value_counts().to_dict(), "| owners:", pt.owner.nunique())
low = pd.read_csv("/v/02_work_v0.2/registers/below_payout_threshold.csv"); print("0x4b42bc73… in below-threshold list:", "0x4b42bc73423bc6fa243c2f164cb8974ac83a4cf6" in set(low.payee_eth_address))
t = pd.read_csv("/out/r3_former_groups.csv"); pos = pd.read_parquet("/work/f1/model/parquet/lp_positions.parquet")
lpown = set(pos[(pos.wgnk.abs() > 0) | (pos.money_amount.abs() > 0)].owner.str.lower())
x = t[t.a.isin(lpown)]; print("former-group addresses that own LP positions:", len(x)); print(x[["group", "a", "honest", "net_a", "net_b", "v3_old", "v3_new", "cat_old", "cat_new", "changed"]].round(3).to_string())
grp_with_lp = t[t.group.isin(x.group)]; print(grp_with_lp[["group", "a", "honest", "net_a", "net_b", "g_net_a", "g_net_b", "v1_old", "v1_new", "v3_old", "v3_new", "cat_old", "cat_new"]].round(3).to_string())
print("category changes among former-group addresses:", int((t.cat_old != t.cat_new).sum()), t[t.cat_old != t.cat_new].groupby(["cat_old", "cat_new"]).size().to_dict())
# descriptive columns of former-group addresses now per-address: net_a, net_b, phi, traded_after_warning, category all re-verified vs mine in r3_payout (0 mismatches)
# phi/k for option 2: any former-group address whose v2 changed only through K?
print("former-group addresses with v2 change but no v1/v3 change:", t[(t.d2.abs() > 0.005) & (t.d1.abs() < 0.005) & (t.d3.abs() < 0.005)].a.tolist())
# gains kept by former-group members (net result negative) while a group-mate is paid: the full table of 'cost of the principle'
P0 = 0.1428805236181846
rows = []
for grp, m in t.groupby("group"):
    paid_more = m[(m.d1 > 0.005) | (m.d2 > 0.005) | (m.d3 > 0.005)]
    for r in paid_more.itertuples():
        mates = m[m.a != r.a]
        rows.append(dict(group=grp, address=r.a, more_v1=round(r.d1, 4), more_v2=round(r.d2, 4), more_v3=round(r.d3, 4), mates_gain_A=round(-mates.net_a.clip(upper=0).sum(), 4), mates_gain_B=round(-mates.net_b.clip(upper=0).sum(), 4),
                         mates_net_total=round((mates.net_a + mates.net_b).sum(), 4), mates=";".join(a[:10] for a in mates.a)))
print(pd.DataFrame(rows).to_string())
