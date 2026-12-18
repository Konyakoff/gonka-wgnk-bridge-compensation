import json, gzip, sys, pandas as pd
R="/repo/data/raw/"
def j(p): return json.load(gzip.open(R+p)) if p.endswith(".gz") else json.load(open(R+p))
def show(o, d=0, mx=3, name=""):
    pad="  "*d
    if isinstance(o, dict):
        print(pad+name, "dict", len(o), list(o)[:12])
        if d<mx:
            for k in list(o)[:6]: show(o[k], d+1, mx, str(k))
    elif isinstance(o, list):
        print(pad+name, "list", len(o))
        if o and d<mx: show(o[0], d+1, mx, "[0]")
    else: print(pad+name, repr(o)[:160])
for f in ["eth/lp_extra.json.gz","eth/lp_fees.json.gz","eth/v4_extra.json.gz","eth/forensics.json.gz","eth/balances_end.json.gz"]:
    print("=====", f); show(j(f), mx=3)
for f in ["db/lp_events.parquet","db/pools.parquet","eth/v4_modify.parquet","db/swaps.parquet","eth/wgnk_transfers.parquet","db/bridge_events.parquet","db/bridge_requests_status.parquet"]:
    df=pd.read_parquet(R+f); print("=====", f, df.shape); print(df.dtypes.to_string()); print(df.head(2).to_string())
pos=pd.read_csv("/repo/model/lp_positions.csv"); print(pos.shape); print(pos.head(12).to_string()); print(pos.state.value_counts()); print(pos.groupby(["pool","state"]).size().to_string())
