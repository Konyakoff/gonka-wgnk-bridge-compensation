import json, gzip, sys, pandas as pd
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 70)
R="/repo/data/raw/"
def j(p): return json.load(gzip.open(R+p)) if p.endswith(".gz") else json.load(open(R+p))
le=j("eth/lp_extra.json.gz"); lf=j("eth/lp_fees.json.gz"); v4=j("eth/v4_extra.json.gz")
print(le["npm_events"][:3]); print(pd.Series([e["kind"] for e in le["npm_events"]]).value_counts())
print("slot0", {k:v for k,v in list(le["slot0"].items())}); 
print("pool_balances", le["pool_balances"])
k=list(lf["v3own"])[0]; print(k, lf["v3own"][k]); k=list(lf["v3nft"])[5]; print(k, lf["v3nft"][k]); k=list(lf["v4"])[5]; print(k, lf["v4"][k]); print(lf["pools"])
print(v4["pools"][:2]); print(list(v4["slot0"].items())[:2])
lp=pd.read_parquet(R+"db/lp_events.parquet"); print(lp.event.value_counts(), lp.pool_version.value_counts()); print(lp.drop(columns=["log_data","topics"]).tail(5).to_string())
vm=pd.read_parquet(R+"eth/v4_modify.parquet"); print(vm.tail(4).to_string()); print(vm.sender.value_counts())
pos=pd.read_csv("/repo/model/lp_positions.csv", keep_default_na=False); print(pos.version.value_counts()); print(pos[pos.pos.str.startswith("own")].head(3).to_string()); print(pos.money_token.value_counts(), pos.unpriced.value_counts(), pos.pair.value_counts())
print(pd.read_parquet(R+"db/pools.parquet").drop(columns=["updated_at"]).to_string())
for p in v4["pools"]: print(p["pool_id"][:12], p["currency0"][:8], p["currency1"][:8], p["fee"], p["tick_spacing"], p["hooks"][:8], p["block"])
