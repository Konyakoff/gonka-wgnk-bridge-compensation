import pandas as pd, json, gzip, glob
R='/v/02_work_v0.2/'
pd.set_option('display.width',250); pd.set_option('display.max_columns',50); pd.set_option('display.max_colwidth',80)
g=json.loads(gzip.decompress(open(R+'data/raw/gonka/gonka.json.gz','rb').read()))
bt=pd.DataFrame(g['bridge_transactions'])
print(bt.columns.tolist()); print(bt.iloc[5].to_dict())
print(bt.groupby(['contractAddress','status']).size())
for f in ['twins.json.gz','twins_bridge_check.json.gz','payee_code.json.gz']:
    o=json.loads(gzip.decompress(open(R+'data/raw/eth/'+f,'rb').read()))
    print('=====',f,type(o),len(o))
    if isinstance(o,dict):
        ks=list(o.keys()); print(ks[:10])
        for k in ks[:5]:
            v=o[k]; s=json.dumps(v,ensure_ascii=False)[:1500]; print(k,'->',s)
print(open(R+'model/payee_address_check.json').read()[:3000])
print(open(R+'model/critique/contract_payees.csv').read()[:6000])
