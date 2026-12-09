import csv, json, gzip
R='<work-root>/02_work_v0.2/'
OUT='<tmp-dir>'
res=json.load(open(OUT+'rpc_code.json'))
rows={r['payee_eth_address']:r for r in csv.DictReader(open(R+'registers/register_detailed.csv',newline=''))}
pc=json.loads(gzip.decompress(open(R+'data/raw/eth/payee_code.json.gz','rb').read()))
tw=json.loads(gzip.decompress(open(R+'data/raw/eth/twins.json.gz','rb').read()))
def kind(code):
    if code in ('0x','',None): return 'key'
    if code.lower().startswith('0xef0100'): return '7702'
    return 'contract'
def regkind(k):
    if k=='key address': return 'key'
    if k=='key address with EIP-7702 delegation': return '7702'
    if k.startswith('contract'): return 'contract'
    return '?'+k
a,b=res['publicnode']['code'],res['tenderly']['code']
print('addresses',len(a),len(b),'blocks',res['publicnode']['block'],res['tenderly']['block'],'project file block',pc['read_at_block'])
print('two RPCs disagree on kind:',[x for x in a if kind(a[x])!=kind(b[x])],'| code differs:',sum(a[x]!=b[x] for x in a))
from collections import Counter
print('my kinds',Counter(kind(a[x]) for x in a)); print('register kinds',Counter(regkind(rows[x]['payee_address_kind']) for x in a))
d=[(x,kind(a[x]),rows[x]['payee_address_kind']) for x in a if kind(a[x])!=regkind(rows[x]['payee_address_kind'])]
print('kind differs from register:',len(d),d)
print('payee_is_contract mismatches:',[(x,rows[x]['payee_is_contract']) for x in a if (kind(a[x])=='contract')!=(rows[x]['payee_is_contract']=='True')])
# compare with project file: code size and head
dd=[]
for x in a:
    p=pc['addresses'].get(x)
    if p is None: dd.append((x,'missing in payee_code')); continue
    n=(len(a[x])-2)//2
    if n!=p['code_bytes'] or not a[x].startswith(p['code_head']): dd.append((x,n,p['code_bytes'],a[x][:30],p['code_head'][:30]))
print('code size/head differs from payee_code.json.gz:',len(dd),dd[:10]); print('addresses in payee_code not paid:',len(set(pc['addresses'])-set(a)))
# 7702 delegates
dl=Counter(a[x][8:48] for x in a if kind(a[x])=='7702')
print('7702 delegation targets:',len(dl)); [print('  0x'+k,v) for k,v in dl.most_common()]
# 7702 size sanity
print('7702 code lengths',Counter((len(a[x])-2)//2 for x in a if kind(a[x])=='7702'))
# compare with twins kind at 19 Nov
ch=Counter((tw.get(x,{}).get('kind'),kind(a[x])) for x in a); print('twins kind (Nov) -> now:',ch)
print('eoa in Nov, 7702 now:',[x for x in a if tw.get(x,{}).get('kind')=='eoa' and kind(a[x])=='7702'])
print('7702 in Nov, plain now:',[x for x in a if tw.get(x,{}).get('kind')=='eoa_7702' and kind(a[x])=='key'])
cs=[x for x in a if kind(a[x])=='contract']
json.dump(cs,open(OUT+'contracts.json','w'))
for x in cs: print(x,(len(a[x])-2)//2,rows[x]['payee_address_kind'],'| v3: wgnk2',rows[x]['v3_wgnk_v2'],'usdt',rows[x]['v3_usdt'],'usdc',rows[x]['v3_usdc'],'eth',rows[x]['v3_eth'],'| cat',rows[x]['category'],'| gonka',rows[x]['gonka_address'],rows[x]['gonka_address_status'],'| code',a[x][:60])
