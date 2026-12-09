# balances / nonces of payees delegated (EIP-7702) to targets that could not be identified by name
import json, csv, urllib.request, time
S='<tmp-dir>'
R='<work-root>/02_work_v0.2/'
c=json.load(open(S+'rpc_code.json'))['publicnode']['code']
rows={r['payee_eth_address']:r for r in csv.DictReader(open(R+'registers/register_detailed.csv',newline=''))}
UNK=['0x490aac77c960b0569c8e446ac7e12490bd44ca1d','0x0000fb7702036ff9f76044a501ac1aa74cbab16b','0xd5c74a2e83c754f849876847606570f15b4cce8d','0x3e30e4557623b7b3a589bbe0cf7648b99382dbce','0x535023ed14a1862444ec29d0fe07cf3092c73bc2']
WGNK='0x972a7a92d92796a98801a8818bcf91f1648f2f68'; USDT='0xdac17f958d2ee523a2206206994597c13d831ec7'
def batch(calls):
    body=json.dumps([{'jsonrpc':'2.0','id':i,**x} for i,x in enumerate(calls)]).encode()
    for u in ('https://ethereum-rpc.publicnode.com','https://gateway.tenderly.co/public/mainnet'):
        try:
            req=urllib.request.Request(u,data=body,headers={'Content-Type':'application/json','User-Agent':'Mozilla/5.0 (compatible; rpc-check/1.0)'})
            r=json.loads(urllib.request.urlopen(req,timeout=60).read()); by={x['id']:x for x in r}
            return [by[i].get('result') for i in range(len(calls))]
        except Exception as e: err=e
    raise err
for a,code in c.items():
    t=('0x'+code[8:48]).lower() if code.startswith('0xef0100') else None
    if t in UNK:
        r=batch([{'method':'eth_getBalance','params':[a,'latest']},{'method':'eth_getTransactionCount','params':[a,'latest']},
                 {'method':'eth_call','params':[{'to':WGNK,'data':'0x70a08231'+'0'*24+a[2:]},'latest']},{'method':'eth_call','params':[{'to':USDT,'data':'0x70a08231'+'0'*24+a[2:]},'latest']}])
        x=rows[a]
        print(t[:10],a,'eth',round(int(r[0],16)/1e18,5),'nonce',int(r[1],16),'WGNK now',round(int(r[2],16)/1e9,3),'USDT now',round(int(r[3],16)/1e6,2),'| v3 wgnk_v2',round(float(x['v3_wgnk_v2']),3),'usdt',round(float(x['v3_usdt']),2),'eth',x['v3_eth'],'| cat',x['category'],'| snap',x['b0_wallet_wgnk'])
        time.sleep(0.2)
