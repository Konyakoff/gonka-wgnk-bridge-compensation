import json, gzip, collections, pandas as pd
R="/repo/data/raw/"
def show(o, d=0, mx=2, name=""):
    pad="  "*d
    if isinstance(o, dict):
        print(pad+name, "dict", len(o), list(o)[:14])
        if d<mx:
            for k in list(o)[:8]: show(o[k], d+1, mx, str(k))
    elif isinstance(o, list):
        print(pad+name, "list", len(o))
        if o and d<mx: show(o[0], d+1, mx, "[0]")
    else: print(pad+name, repr(o)[:300])
g=json.load(gzip.open(R+"gonka/gonka.json.gz")); show(g, mx=2)
print(collections.Counter((x["status"], x["contractAddress"].lower()[:8]) for x in g["bridge_transactions"]))
ret=json.load(open(R+"return.json")); show(ret, mx=2)
ids=json.load(gzip.open(R+"gonka/bridge_request_ids.json.gz")); show(ids, mx=2)
me=json.load(gzip.open(R+"eth/wgnk_mint_events.json.gz")); show(me, mx=2)
rh=json.load(gzip.open(R+"gonka/reserve_holders.json.gz")); show(rh, mx=2)
print(json.dumps(json.load(open(R+"extra.json")))[:900])
