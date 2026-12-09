import pandas as pd, json, gzip, glob
R='/v/02_work_v0.2/'
pd.set_option('display.width',250); pd.set_option('display.max_columns',50); pd.set_option('display.max_colwidth',80)
for f in ['data/raw/eth/wgnk_transfers.parquet','data/raw/db/bridge_events.parquet','data/raw/db/bridge_requests_status.parquet']:
    d=pd.read_parquet(R+f); print(f, d.shape); print(d.dtypes); print(d.head(3)); print()
be=pd.read_parquet(R+'data/raw/db/bridge_events.parquet')
for c in be.columns:
    if be[c].nunique()<20: print(c, be[c].value_counts(dropna=False).to_dict())
def show(o,depth=0,maxd=3,pre=''):
    if isinstance(o,dict):
        ks=list(o.keys()); print(pre+f'dict[{len(ks)}] keys sample {ks[:12]}')
        if depth<maxd:
            for k in ks[:6]: print(pre+' key',k); show(o[k],depth+1,maxd,pre+'  ')
    elif isinstance(o,list):
        print(pre+f'list[{len(o)}]')
        if o and depth<maxd: show(o[0],depth+1,maxd,pre+'  ')
    else: print(pre+repr(o)[:200])
for f in glob.glob(R+'data/raw/gonka/*.json.gz')+[R+'data/raw/eth/twins.json.gz',R+'data/raw/eth/twins_bridge_check.json.gz',R+'data/raw/eth/payee_code.json.gz']:
    print('=====',f); show(json.loads(gzip.decompress(open(f,'rb').read())))
