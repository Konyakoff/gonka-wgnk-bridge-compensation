# Check 2b: pre-attack pending burns from raw data (own code)
import pandas as pd, json, gzip
R='/v/02_work_v0.2/'
WG='0x972a7a92d92796a98801a8818bcf91f1648f2f68'; HACK=26443613
g=json.loads(gzip.decompress(open(R+'data/raw/gonka/gonka.json.gz','rb').read()))
print('gonka collected_at',g['collected_at'])
bt=[x for x in g['bridge_transactions'] if x['contractAddress'].lower()==WG]
print('gonka bridge records for WGNK:',len(bt))
from collections import Counter
print(Counter(x['status'] for x in bt))
be=pd.read_parquet(R+'data/raw/db/bridge_events.parquet')
burns=be[be.kind=='burn'].copy()
tr=pd.read_parquet(R+'data/raw/eth/wgnk_transfers.parquet')
txi=dict(zip(tr.tx_hash,tr.tx_index))
burns['tx_index']=burns.tx_hash.map(txi)
print('burn events total',len(burns),'before hack block',(burns.block_number<HACK).sum(),'tx_index missing',burns.tx_index.isna().sum())
print('burns: origin_eoa != from_addr:',(burns.origin_eoa!=burns.from_addr).sum())
print(burns[burns.origin_eoa!=burns.from_addr][['block_number','tx_hash','from_addr','origin_eoa','tx_to','amount_raw']].to_string())
# is a burn a Transfer to zero in the transfer log?
z=tr[tr.to_addr=='0x'+'0'*40]
print('transfers to zero',len(z),'; to bridge contract',(tr.to_addr==WG).sum())
# match Ethereum burn events to Gonka records by (block, tx_index==receiptIndex, amount) exact
key_g={}
for x in bt:
    key_g.setdefault((int(x['blockNumber']),int(x['receiptIndex']),int(x['amount'])),[]).append(x)
dups=[k for k,v in key_g.items() if len(v)>1]; print('duplicate gonka keys',len(dups))
m=un=0; rows=[]
used=set()
for _,b in burns.iterrows():
    k=(int(b.block_number),int(b.tx_index) if pd.notna(b.tx_index) else -1,int(b.amount_raw))
    recs=key_g.get(k)
    if recs:
        m+=1; used.add(k); rows.append((b,recs[0]))
    else:
        un+=1; rows.append((b,None))
print('burn events matched to a Gonka record (block,txindex,amount):',m,'unmatched',un)
unm=[(b.block_number,b.tx_hash,b.from_addr,int(b.amount_raw)/1e9) for b,r in rows if r is None]
print('unmatched burns before hack block:',[u for u in unm if u[0]<HACK])
print('unmatched burns at/after hack block:',len([u for u in unm if u[0]>=HACK]), 'sum', sum(u[3] for u in unm if u[0]>=HACK))
for u in unm[:40]: print('  ',u)
print('Gonka WGNK records without an Ethereum burn event:',[ (k,[v['status'] for v in vs]) for k,vs in key_g.items() if k not in used][:20])
# pre-attack burns status
pre=[(b,r) for b,r in rows if b.block_number<HACK]
print('pre-attack burns',len(pre), Counter((r['status'] if r else 'NO RECORD') for b,r in pre))
tw=json.loads(gzip.decompress(open(R+'data/raw/eth/twins.json.gz','rb').read()))
out=[]
print('--- pre-attack burns whose Gonka record is not COMPLETED:')
for b,r in pre:
    if r is None or r['status']!='BRIDGE_COMPLETED':
        t=tw.get(b.from_addr,{})
        print(b.block_number,str(b.block_time)[:19],b.tx_hash,'from',b.from_addr,'origin',b.origin_eoa,'units',b.amount_raw,'| gonka owner',r and r['ownerAddress'],r and r['status'],'epoch',r and r['epochIndex'],'| twin',t.get('kind'),t.get('gonka'))
        out.append({'block':int(b.block_number),'tx':b.tx_hash,'from_addr':b.from_addr,'origin_eoa':b.origin_eoa,'units':int(b.amount_raw),'gonka_owner':r and r['ownerAddress'],'status':r and r['status'],'twin':t.get('gonka')})
json.dump(out,open('/s/pending_pre_own.json','w'),indent=1)
agg={}
for o in out: agg.setdefault((o['from_addr'],o['gonka_owner']),0); agg[(o['from_addr'],o['gonka_owner'])]+=o['units']
print('--- by owner:'); [print(k,v,v/1e9) for k,v in agg.items()]
print('total pending pre units',sum(agg.values()))
det=pd.read_csv(R+'registers/register_detailed.csv',dtype=str)
d=det[det.b0_pending_burn_wgnk.astype(float)>0]
print('--- register rows with b0_pending_burn_wgnk>0:',len(d))
for _,r in d.iterrows():
    print(r.payee_eth_address,'wallet',r.b0_wallet_wgnk,'pend',r.b0_pending_burn_wgnk,'lp',r.lp_wgnk_before,'honest',r.honest_wgnk,'cat',r.category,'| v1/2/3 gnk',r.v1_gnk,r.v2_gnk,r.v3_gnk,'| native',r.v1_gnk_native,r.v2_gnk_native,r.v3_gnk_native,'| wgnk2',r.v1_wgnk_v2,'| to',r.gnk_native_gonka_address,'| gonka_address',r.gonka_address,r.gonka_address_status,'| paid',r.v1_paid,r.v2_paid,r.v3_paid,'| netA',r.net_a_usd,'netB',r.net_b_usd,'| group',r.all_addresses)
# all burns of those owners incl. completed status by time
print('--- mint events (ETH) recipients for those owners / completion timing of neighbours')
for b,r in pre[-12:]:
    print(b.block_number,str(b.block_time)[:19],b.from_addr,int(b.amount_raw)/1e9,r and r['status'],r and r['ownerAddress'])
