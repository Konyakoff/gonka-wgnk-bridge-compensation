import pandas as pd
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 44)
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address"); c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
o = pd.read_csv("/out/scan_rows.csv")
ch = o[(o.model_usd - o.base_usd).abs() > 0.005]
ev = set(pd.read_csv("/v/01_external_review/evidence/tz1_to_tz6_diff.csv").address)
cols = ["owner_group","group_size","category","honest_wgnk","net_a_usd","net_b_usd","v1_gnk","v3_gnk","v1_usdt","v3_usdt","v3_usdc","v1_eth","v3_eth","v3_value_usd"]
for a in sorted(set(ch.address) - ev):
    print("\n", a, "delta usd rows:", ch[ch.address == a][["tx","win","d_wgnk","base_usd","model_usd"]].round(3).values.tolist()[:4])
    g = c.loc[a, "owner_group"]
    print(pd.DataFrame({"base": b.loc[a, cols], "cand": c.loc[a, cols]}).T.to_string())
    if c.loc[a, "group_size"] > 1:
        gg = c[c.owner_group == g]; gb = b[b.owner_group == g]
        print("  group totals base/cand v3_value:", gb.v3_value_usd.sum(), gg.v3_value_usd.sum(), "net_a", gb.net_a_usd.iloc[0], gg.net_a_usd.iloc[0], "net_b", gb.net_b_usd.iloc[0], gg.net_b_usd.iloc[0], "honest", gg.honest_wgnk.sum())
