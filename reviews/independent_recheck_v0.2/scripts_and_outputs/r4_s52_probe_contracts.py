# Check 5b: probe contract payees and 7702 delegation targets (read-only eth_call / eth_getStorageAt at latest), batched
# usage: python3 s52_probe_contracts.py <out.json> [address ...]   (default addresses: contracts.json)
import json, sys, time, urllib.request
OUT='<tmp-dir>'
src=open(OUT+'s40_addresses.py').read().split("rows=list(csv.DictReader")[0]
ns={}; argv=sys.argv[:]; sys.argv=['x','/nonexistent/']; exec(src,ns); sys.argv=argv; keccak256=ns['keccak256']
sel=lambda s:'0x'+keccak256(s.encode()).hex()[:8]
URLS=['https://ethereum-rpc.publicnode.com','https://gateway.tenderly.co/public/mainnet']
def batch(calls):
    body=json.dumps([{'jsonrpc':'2.0','id':i,**c} for i,c in enumerate(calls)]).encode(); last=None
    for attempt in range(5):
        for u in URLS:
            try:
                req=urllib.request.Request(u,data=body,headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 (compatible; rpc-check/1.0)'})
                with urllib.request.urlopen(req,timeout=60) as r: res=json.loads(r.read())
                if isinstance(res,list) and len(res)==len(calls):
                    by={x['id']:x for x in res}
                    return [by[i]['result'] if 'result' in by[i] else {'error':str(by[i].get('error'))[:120]} for i in range(len(calls))]
                last=res
            except Exception as e: last=e
        time.sleep(2+attempt)
    raise RuntimeError(str(last)[:200])
FUN=['getOwners()','getThreshold()','owner()','token0()','token1()','entryPoint()','name()','symbol()','VERSION()','version()','implementation()','admin()','masterCopy()','factory()','chainId()','governanceChainId()','getImplementation()','eip712Domain()','accountId()','getNonce()','nonce()','signer()','getAdmin()','wallet()','getDeposit()','WETH()','router()','pool()','asset()','totalSupply()','decimals()','getOwner()','pendingOwner()','executor()','operator()','beneficiary()','controller()','ownerCount()','nextOwnerIndex()','UPGRADE_INTERFACE_VERSION()','proxiableUUID()','wormhole()','isInitialized(address)','getFallbackHandler()','DOMAIN_SEPARATOR()','domainSeparator()']
SLOTS={'impl':'0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc','admin':'0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103','beacon':'0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50','slot0':'0x0','slot1':'0x1','slot2':'0x2'}
WGNK='0x972a7a92d92796a98801a8818bcf91f1648f2f68'
def probe(a):
    calls=[{'method':'eth_getCode','params':[a,'latest']},{'method':'eth_getTransactionCount','params':[a,'latest']},{'method':'eth_getBalance','params':[a,'latest']},
           {'method':'eth_call','params':[{'to':WGNK,'data':'0x70a08231'+'0'*24+a[2:]},'latest']}]
    for f in FUN:
        data=sel(f)+('0'*64 if '(address)' in f or '(uint256)' in f else '')
        calls.append({'method':'eth_call','params':[{'to':a,'data':data},'latest']})
    calls.append({'method':'eth_call','params':[{'to':a,'data':sel('isValidSignature(bytes32,bytes)')+'0'*64+'0'*62+'40'+'0'*64},'latest']})
    calls+= [{'method':'eth_getStorageAt','params':[a,s,'latest']} for s in SLOTS.values()]
    r=[]
    for i in range(0,len(calls),20): r+=batch(calls[i:i+20]); time.sleep(0.3)
    o={'code':r[0],'nonce':r[1],'eth':r[2],'wgnk_now':r[3],'calls':{},'errors':{}}
    for f,x in zip(FUN,r[4:4+len(FUN)]):
        if isinstance(x,dict): o['errors'][f]=x['error']
        elif x not in ('0x',None): o['calls'][f]=x
    o['erc1271']=r[4+len(FUN)]
    o['slots']=dict(zip(SLOTS,r[5+len(FUN):]))
    return o
name=sys.argv[1]; targets=sys.argv[2:] or json.load(open(OUT+'contracts.json'))
fn=OUT+name
try: res=json.load(open(fn))
except Exception: res={}
for a in targets:
    a=a.lower()
    if a in res: continue
    res[a]=probe(a); print(a,'done',flush=True)
    json.dump(res,open(fn,'w'),indent=1)
