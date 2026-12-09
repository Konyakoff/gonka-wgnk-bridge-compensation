import pandas as pd, json
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 80)
for nm in ("cand", "base"):
    d = pd.read_parquet(f"/work/{nm}/model/parquet/tx_deltas.parquet")
    print(nm, d.shape, list(d.columns))
    print(d.head(3).T)
    print("tx", d.tx_hash.nunique(), "via", d.via_third_party.notna().sum(), "pool", d.valued_by_pool_leg.sum(), "lp", d.is_lp_tx.sum())
p = pd.read_parquet("/work/cand/model/parquet/payees.parquet")
print(p.shape, list(p.columns))
v = pd.read_parquet("/work/cand/model/parquet/variants.parquet")
print(v.shape)
part = pd.read_parquet("/work/cand/model/parquet/participants.parquet")
print(part.shape, list(part.columns))
print(json.dumps(json.load(open("/work/cand/raw/meta.json")), indent=0)[:3000])
import os
for f in os.listdir("/work/cand/raw/eth"): print(f, os.path.getsize("/work/cand/raw/eth/"+f))
