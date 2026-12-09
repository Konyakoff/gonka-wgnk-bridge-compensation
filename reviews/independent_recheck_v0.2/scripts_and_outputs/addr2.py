import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 500)
o = pd.read_csv("/out/scan_rows.csv")
regc = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv"); regb = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv")
for a in sys.argv[1:]:
    a = a.lower()
    ent = set(o[o.address == a].entity) | set(regc[regc.payee_eth_address == a].owner_group)
    x = o[o.entity.isin(ent)].sort_values("block").copy()
    x["h"] = x.tx.str[:14]; x["a"] = x.address.str[:8]; x["via_"] = x.via.fillna("").str[:10]
    print("\n#####", a, "entity", ent)
    print(x[["h","block","win","a","d_wgnk","base_usd","model_usd","own_usd","model_tok","own_other","via_","pool_flag","n_legs","pool_usd","pool_w","n_movers"]].round(4).to_string())
    cols = ["payee_eth_address","category","honest_wgnk","net_a_usd","net_b_usd","phi_option2"] + [f"{v}_{c}" for v in ("v1","v2","v3") for c in ("gnk","usdt","usdc","dai","eth")]
    b = regb[regb.owner_group.isin(ent)][cols].set_index("payee_eth_address").T; c = regc[regc.owner_group.isin(ent)][cols].set_index("payee_eth_address").T
    b.columns = ["B:" + k[:8] for k in b.columns]; c.columns = ["C:" + k[:8] for k in c.columns]
    j = pd.concat([b, c], axis=1)
    print(j[(j != 0).any(axis=1)].to_string())
