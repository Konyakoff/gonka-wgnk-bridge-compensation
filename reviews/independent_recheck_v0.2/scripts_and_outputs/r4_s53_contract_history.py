# Check 5c (offline): WGNK history of contract payees in the raw transfer log; WGNK v2 by 7702 delegation target
import pandas as pd, json
R='/v/02_work_v0.2/'
pd.set_option('display.width',250)
tr=pd.read_parquet(R+'data/raw/eth/wgnk_transfers.parquet')
d=pd.read_csv(R+'registers/register_detailed.csv').set_index('payee_eth_address')
cs=json.load(open('/s/contracts.json'))
SNAP=26443612
for a in cs:
    o=tr[tr.from_addr==a]; i=tr[tr.to_addr==a]
    print(a,d.loc[a,'payee_address_kind'],'| in',len(i),'out',len(o),'| out before snap',(o.block_number<=SNAP).sum(),'out after',(o.block_number>SNAP).sum(),'| first in block',i.block_number.min() if len(i) else None,'last out block',o.block_number.max() if len(o) else None,'| bal snap',d.loc[a,'b0_wallet_wgnk'],'| senders to it',i.from_addr.nunique(),'| out to',o.to_addr.nunique())
code=json.load(open('/s/rpc_code.json'))['publicnode']['code']
rows=[]
for a,c in code.items():
    if c.lower().startswith('0xef0100'):
        rows.append((('0x'+c[8:48]).lower(),a,d.loc[a,'v3_wgnk_v2'],d.loc[a,'v3_usdt']+d.loc[a,'v3_usdc'],d.loc[a,'v3_eth']))
x=pd.DataFrame(rows,columns=['target','addr','wgnk_v2','usd','eth'])
print(x.groupby('target').agg(n=('addr','count'),wgnk_v2=('wgnk_v2','sum'),usd=('usd','sum'),eth=('eth','sum')).sort_values('wgnk_v2',ascending=False).to_string())
print('total 7702: n',len(x),'wgnk_v2',x.wgnk_v2.sum(),'share of all',x.wgnk_v2.sum()/d[d.v3_paid].v3_wgnk_v2.sum())
x.to_csv('/s/delegations_7702.csv',index=False)
p=d[d.v1_paid|d.v2_paid|d.v3_paid]
print(p.groupby('payee_address_kind').agg(n=('category','count'),v1=('v1_wgnk_v2','sum'),v3=('v3_wgnk_v2','sum'),usdt3=('v3_usdt','sum'),eth3=('v3_eth','sum')).to_string())
u=d[~(d.v1_paid|d.v2_paid|d.v3_paid)]
print('unpaid rows: sum v1_wgnk_v2',u.v1_wgnk_v2.sum(),'v3',u.v3_wgnk_v2.sum(),'rows>0',(u.v3_wgnk_v2>0).sum(),'| native in unpaid',u.v3_gnk_native.sum())
print('gonka_address_status among paid:',p.gonka_address_status.value_counts().to_dict())
