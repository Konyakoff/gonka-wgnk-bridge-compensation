import pandas as pd, json, glob, os
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 70)
W = "/v3/01_external_review/independent_review/work_base/raw"
for f in sorted(glob.glob(W + "/**/*.parquet", recursive=True)):
    x = pd.read_parquet(f); print("\n##", f.replace(W, ""), x.shape); print(x.dtypes.to_string()[:1500]); print(x.head(2).to_string()[:1500])
for f in sorted(glob.glob(W + "/**/*.json", recursive=True)):
    j = json.load(open(f)); print("\n##", f.replace(W, ""), type(j).__name__, len(j), (list(j)[:6] if isinstance(j, dict) else str(j[0])[:300]))
p = pd.read_parquet(W + "/db/pools.parquet"); print(p.to_string())
v4 = json.load(open(W + "/eth/v4_extra.json")); print(len(v4["pools"])); print(pd.DataFrame(v4["pools"]).to_string()); print(v4["tokens"])
