import json, gzip, collections
R="/repo/data/raw/"
lf=json.load(gzip.open(R+"eth/lp_fees.json.gz")); le=json.load(gzip.open(R+"eth/lp_extra.json.gz"))
c=collections.Counter(tuple(sorted(v)) for v in lf["v3nft"].values()); print(c)
for k,v in lf["v3nft"].items():
    if set(v)!={"snap","t1","end"}: print(k, v, le["owners"].get(k))
c=collections.Counter(tuple(sorted(v)) for v in lf["v4"].values()); print(c)
c=collections.Counter(tuple(sorted(v)) for v in lf["v3own"].values()); print(c)
print(len(le["owners"]), set(le["owners"])-set(lf["v3nft"]), set(lf["v3nft"])-set(le["owners"]))
