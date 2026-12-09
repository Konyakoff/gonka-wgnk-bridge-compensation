# Check 5: eth_getCode at latest for every address paid in any option, from two public RPCs (read-only)
import csv, json, sys, time, urllib.request
R='<work-root>/02_work_v0.2/'
OUT='<tmp-dir>'
RPCS={'publicnode':'https://ethereum-rpc.publicnode.com','tenderly':'https://gateway.tenderly.co/public/mainnet'}
def call(url,payload):
    for attempt in range(6):
        try:
            req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 (compatible; rpc-check/1.0)'})
            with urllib.request.urlopen(req,timeout=40) as r: res=json.loads(r.read())
            if isinstance(payload,list):
                if not isinstance(res,list) or any('error' in x for x in res): raise RuntimeError(str(res)[:200])
            elif 'error' in res: raise RuntimeError(str(res)[:200])
            return res
        except Exception as e:
            err=e; time.sleep(1.5*(attempt+1))
    raise err
rows=list(csv.DictReader(open(R+'registers/register_detailed.csv',newline='')))
paid=[r['payee_eth_address'] for r in rows if 'True' in (r['v1_paid'],r['v2_paid'],r['v3_paid'])]
print('paid in any option:',len(paid))
res={}
for name,url in RPCS.items():
    bn=call(url,{'jsonrpc':'2.0','id':1,'method':'eth_blockNumber','params':[]})['result']
    print(name,'block',int(bn,16))
    out={}
    B=40 if name=='publicnode' else 20
    for i in range(0,len(paid),B):
        chunk=paid[i:i+B]
        try:
            rr=call(url,[{'jsonrpc':'2.0','id':j,'method':'eth_getCode','params':[a,bn]} for j,a in enumerate(chunk)])
            for x in rr: out[chunk[x['id']]]=x['result']
        except Exception as e:
            for a in chunk:
                out[a]=call(url,{'jsonrpc':'2.0','id':1,'method':'eth_getCode','params':[a,bn]})['result']
        time.sleep(0.2)
    res[name]={'block':int(bn,16),'code':out}
    print(name,'got',len(out))
json.dump(res,open(OUT+'rpc_code.json','w'))
