"""All model rows of an address/entity (cand vs base) + payouts"""
import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 90); pd.set_option("display.max_rows", 500)
o = pd.read_csv("/out/scan_rows.csv")
regc = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv"); regb = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv")
for a in sys.argv[1:]:
    a = a.lower()
    ent = set(o[o.address == a].entity) | set(regc[regc.payee_eth_address == a].owner_group)
    x = o[o.entity.isin(ent)].sort_values("block")
    print("\n#####", a, "entity", ent)
    print(x[["tx","block","win","address","d_wgnk","base_usd","model_usd","own_usd","model_tok","own_tok","own_other","via","pool_flag","is_lp","n_legs","pool_usd","pool_w","n_movers"]].to_string())
    cols = ["payee_eth_address","group_size","category","honest_wgnk","net_a_usd","net_b_usd","phi_option2"] + [f"{v}_{c}" for v in ("v1","v2","v3") for c in ("gnk","usdt","usdc","dai","eth")]
    print("BASE"); print(regb[regb.owner_group.isin(ent)][cols].T.to_string())
    print("CAND"); print(regc[regc.owner_group.isin(ent)][cols].T.to_string())
