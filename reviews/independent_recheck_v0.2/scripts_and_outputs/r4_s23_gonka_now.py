# Extra: current status on Gonka (public LCD, read-only) of the pre-attack pending burn records and balances of the native recipients
import json, urllib.request, urllib.parse, time
OUT='<tmp-dir>'
B="https://node1.gonka.ai:8443/chain-api"
def get(path):
    for i in range(5):
        try:
            req=urllib.request.Request(B+path,headers={'User-Agent':'Mozilla/5.0 (compatible; rpc-check/1.0)'})
            with urllib.request.urlopen(req,timeout=60) as r: return json.loads(r.read())
        except Exception as e: err=e; time.sleep(2)
    raise err
allr=[]; key=None
while True:
    p="/productscience/inference/inference/bridge_transactions?pagination.limit=500"+("&pagination.key="+urllib.parse.quote(key) if key else "")
    d=get(p); allr+=d['bridgeTransactions']; key=d.get('pagination',{}).get('next_key')
    if not key: break
print('records now',len(allr))
json.dump(allr,open(OUT+'gonka_bridge_now.json','w'))
lb=get('/cosmos/base/tendermint/v1beta1/blocks/latest'); print('gonka latest height',lb['block']['header']['height'],lb['block']['header']['time'])
WG='0x972a7a92d92796a98801a8818bcf91f1648f2f68'
w=[x for x in allr if x['contractAddress'].lower()==WG]
from collections import Counter
print('WGNK records now',len(w),Counter(x['status'] for x in w))
pend=json.load(open(OUT+'pending_pre_own.json'))
idx={(int(x['blockNumber']),int(x['amount'])):x for x in w}
for p in pend:
    x=idx.get((p['block'],p['units']))
    print(p['block'],p['from_addr'],p['units']/1e9,'| now:',x and x['status'],x and x['ownerAddress'],'validators',x and len(x['validators']),'power',x and x['totalValidationPower'],'| owner same as snapshot file:',x and x['ownerAddress']==p['gonka_owner'])
pre=[x for x in w if int(x['blockNumber'])<26443613]
print('pre-attack WGNK records now:',len(pre),Counter(x['status'] for x in pre))
for a in sorted({p['gonka_owner'] for p in pend}):
    try:
        b=get('/cosmos/bank/v1beta1/balances/'+a); print('balance',a,b.get('balances'))
    except Exception as e: print('balance ERR',a,e)
