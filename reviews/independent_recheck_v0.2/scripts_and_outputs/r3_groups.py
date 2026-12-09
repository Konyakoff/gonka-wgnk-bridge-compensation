import sys, json; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, numpy as np
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 50); pd.set_option("display.max_rows", 500)
g = pd.read_csv("/out/r3_grouped_register.csv").set_index("payee_eth_address"); n = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address")
ch = pd.read_csv("/v/02_work_v0.2/registers/changes_vs_v0.1.csv"); why = pd.read_csv("/v/02_work_v0.2/registers/change_reasons.csv").set_index("address")
P0 = 0.1428805236181846; ETH = 1729.1468
OWNP = {"0xf7c99bdbdbde5a179d78b0fb9c72932348ccfb68", "0xb2423de403f9944cde3799daff8ed2f6d78f8e76", "0x115d27453a4f8283ac18100aed0ca694fada1717", "0x437a7520c38d794cf9d5fbe01ae4ea99d04d55d8"}
PAY = ("gnk", "usdt", "usdc", "dai", "eth"); VAL = {"gnk": P0, "usdt": 1, "usdc": 1, "dai": 1, "eth": ETH}
fg = g[(g.group_size > 1) & (~g.index.isin(OWNP))]
print("former groups:", fg.owner_group.nunique(), "addresses:", len(fg), "| grouped register == c5-state register for payouts? rows", len(g))
val = lambda df, a, v: sum(float(df.at[a, f"{v}_{k}"]) * VAL[k] for k in PAY)
# 1) which addresses changed between grouped and new
chg = {}
for a in n.index:
    cells = [(v, k, float(g.at[a, f"{v}_{k}"]), float(n.at[a, f"{v}_{k}"])) for v in ("v1", "v2", "v3") for k in PAY if abs(float(g.at[a, f"{v}_{k}"]) - float(n.at[a, f"{v}_{k}"])) > 1e-9]
    if cells: chg[a] = cells
print("addresses whose payout differs grouped -> one-address:", len(chg), "| inside former groups:", sum(a in fg.index for a in chg), "| outside:", [a for a in chg if a not in fg.index])
b1 = set(why[why.thesis == "B-1"].index); print("thesis B-1 payees in change_reasons:", len(b1), "| changed-by-ungrouping not tagged B-1:", sorted(set(chg) - b1), "| tagged B-1 but unchanged by ungrouping:", sorted(b1 - set(chg)))
print("theses:", why.thesis.value_counts().to_dict())
# other columns changed for non-group addresses?
oc = [a for a in n.index if a not in fg.index and a not in OWNP and any(str(g.at[a, c]) != str(n.at[a, c]) for c in ("category", "honest_wgnk", "net_a_usd", "net_b_usd", "phi_option2", "v1_paid", "v2_paid", "v3_paid", "group_size"))]
print("non-group addresses with any changed descriptive column:", len(oc))
# 2) per group table
mine = pd.read_csv("/out/r3_my_register.csv").set_index("address")
rows = []
for grp, mem in fg.groupby("owner_group"):
    for a in mem.index:
        rows.append(dict(group=grp[:10], a=a, honest=float(n.at[a, "honest_wgnk"]), net_a=float(n.at[a, "net_a_usd"]), net_b=float(n.at[a, "net_b_usd"]), g_net_a=float(g.at[a, "net_a_usd"]), g_net_b=float(g.at[a, "net_b_usd"]),
                         **{f"{v}_old": val(g, a, v) for v in ("v1", "v2", "v3")}, **{f"{v}_new": val(n, a, v) for v in ("v1", "v2", "v3")},
                         gnk_old=float(g.at[a, "v3_gnk"]), gnk_new=float(n.at[a, "v3_gnk"]), cat_old=g.at[a, "category"], cat_new=n.at[a, "category"], changed=a in chg))
t = pd.DataFrame(rows); t["d1"] = t.v1_new - t.v1_old; t["d2"] = t.v2_new - t.v2_old; t["d3"] = t.v3_new - t.v3_old
t.to_csv("/out/r3_former_groups.csv", index=False)
print("groups with any change:", t[t.changed].group.nunique(), "addresses changed:", int(t.changed.sum()), "| sum change v1/v2/v3 USD:", round(t.d1.sum(), 2), round(t.d2.sum(), 2), round(t.d3.sum(), 2), "| more:", int((t.d3 > 0.005).sum()), round(t[t.d3 > 0].d3.sum(), 2), "less:", int((t.d3 < -0.005).sum()), round(t[t.d3 < 0].d3.sum(), 2))
x = t[t.group.isin(t[t.changed].group)]
print(x[["group", "a", "honest", "net_a", "net_b", "gnk_old", "gnk_new", "v1_old", "v1_new", "v3_old", "v3_new", "d1", "d3", "cat_old", "cat_new", "changed"]].round(3).to_string())
c1 = json.load(open("/v/02_work_v0.2/model/critique.json"))["checks"]["one_address_principle"]; print(json.dumps(c1, ensure_ascii=False)[:1500])
