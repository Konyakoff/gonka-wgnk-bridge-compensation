import pandas as pd, json
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 70)
R="/work/cand/raw/"
sw = pd.read_parquet(R+"db/swaps.parquet"); print(sw.shape); print(sw.head(3).T); print(sw.pool_version.value_counts() if "pool_version" in sw else "")
pools = pd.read_parquet(R+"db/pools.parquet"); print(pools.T)
v4x = json.load(open(R+"eth/v4_extra.json")); print(v4x.keys()); print(len(v4x["pools"])); print(v4x["pools"][:3])
ints = json.load(open(R+"eth/post_internal.json")); print(len(ints)); k=next(k for k in ints if ints[k]); print(ints[k][:2])
txs = json.load(open(R+"eth/post_txs.json")); print(len(txs)); k=next(iter(txs)); print(txs[k])
bm = json.load(open(R+"eth/block_miner.json")); print(len(bm), list(bm.items())[:3])
from collections import Counter
print(Counter(bm.values()).most_common(15))
lp = pd.read_parquet(R+"db/lp_events.parquet"); print(lp.shape, list(lp.columns))
