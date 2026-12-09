import sys, json, pickle; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, numpy as np
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 70); pd.set_option("display.max_rows", 500)
g = pd.read_csv("/out/r3_grouped_register.csv").set_index("payee_eth_address"); n = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address"); b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address")
why = pd.read_csv("/v/02_work_v0.2/registers/change_reasons.csv").set_index("address")
t = pd.read_csv("/out/r3_former_groups.csv")
PAY = ("gnk", "usdt", "usdc", "dai", "eth")
for a in t[t.changed].a:
    print(a, "| group", g.at[a, "owner_group"][:10], "| reason:", why.at[a, "thesis"], why.at[a, "corrections"], "|", why.at[a, "reason"])
    for v in ("v1", "v2", "v3"):
        print("   ", v, "; ".join(f"{k} {float(g.at[a, f'{v}_{k}']):.9g} -> {float(n.at[a, f'{v}_{k}']):.9g}  (v0.1 {float(b.at[a, f'{v}_{k}']):.9g})" for k in PAY if abs(float(g.at[a, f"{v}_{k}"]) - float(n.at[a, f"{v}_{k}"])) > 1e-9), "| paid", bool(g.at[a, f"{v}_paid"]), "->", bool(n.at[a, f"{v}_paid"]))
pp = pd.read_csv("/v/02_work_v0.2/model/critique/plain_transfer_pairs.csv"); print(list(pp.columns))
grp_addrs = set(t[t.group.isin(t[t.changed].group)].a)
x = pp[pp.addr_1.isin(grp_addrs) | pp.addr_2.isin(grp_addrs)]
print(x[["addr_1", "addr_2", "merged", "would_merge_under_v01_rule", "via_hub", "transfers", "wgnk_1_to_2", "wgnk_2_to_1", "first_block"]].to_string())
# rows of the group members (my engine)
rows = pickle.load(open("/out/r3_engine_rows.pkl", "rb"))
for grp in t[t.changed].group.unique():
    print("\nGROUP", grp)
    for r in sorted([r for r in rows if r["address"] in set(t[t.group == grp].a)], key=lambda r: r["block"]):
        print("  ", r["block"], "A" if r["block"] <= 26445519 else "B", r["address"][:10], round(r["d_wgnk"], 3), {k: round(v, 6) for k, v in r["tok"].items()}, r["tx"][:14])
lk = pd.read_csv("/v/02_work_v0.2/model/critique/plain_transfer_links_not_applied.csv"); print(lk.shape, list(lk.columns)[:8]); print("addresses with any change_usd != 0:", int(((lk.v1_change_usd.abs() > 0.005) | (lk.v2_change_usd.abs() > 0.005) | (lk.v3_change_usd.abs() > 0.005)).sum()), lk[["v1_change_usd", "v2_change_usd", "v3_change_usd"]].sum().round(2).to_dict())
print("lk addresses == my 102:", set(lk.address) == set(t.a), "| max |their v3 change - mine|:", (lk.set_index("address").v3_change_usd - t.set_index("a").d3).abs().max(), (lk.set_index("address").v1_change_usd - t.set_index("a").d1).abs().max(), (lk.set_index("address").v2_change_usd - t.set_index("a").d2).abs().max())
print(t[t.changed][["a", "d1", "d2", "d3"]].round(4).to_string())
