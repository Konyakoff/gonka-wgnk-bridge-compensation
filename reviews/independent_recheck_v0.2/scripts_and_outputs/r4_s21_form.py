# Check 2/3: wallet balance at snapshot, LP, expected split for all rows and options (own code)
import pandas as pd, json, gzip, csv
from decimal import Decimal, ROUND_DOWN
from fractions import Fraction
R='/v/02_work_v0.2/'
SNAP=26443612
tr=pd.read_parquet(R+'data/raw/eth/wgnk_transfers.parquet')
print('transfers',len(tr),'max block',tr.block_number.max(),'dups (tx,log)',tr.duplicated(['tx_hash','log_index']).sum())
bal={}
n=0
for blk,f,t,v in zip(tr.block_number,tr.from_addr,tr.to_addr,tr.value_raw):
    if blk<=SNAP:
        n+=1; v=int(v); bal[f]=bal.get(f,0)-v; bal[t]=bal.get(t,0)+v
ZERO='0x'+'0'*40
print('transfers up to snapshot',n,'supply at snapshot (units)',-bal[ZERO],'negative balances (excl. zero):',[a for a,v in bal.items() if v<0 and a!=ZERO])
with open(R+'registers/register_detailed.csv',newline='') as f: rows=list(csv.DictReader(f))
print('rows',len(rows))
pend=json.load(open('/s/pending_pre_own.json'))
pu={}; pto={}
for p in pend:
    pu[p['from_addr']]=pu.get(p['from_addr'],0)+p['units']; pto.setdefault(p['from_addr'],set()).add(p['gonka_owner'])
lp=pd.read_csv(R+'model/lp_positions.csv')
snap=lp[lp.state=='snap']
print('lp snap rows',len(snap),'with wgnk>0',(snap.wgnk>0).sum(),'sum wgnk',snap.wgnk.sum(),'owner!=entity rows with wgnk>0',((snap.owner!=snap.entity)&(snap.wgnk>0)).sum())
print(snap[(snap.owner!=snap.entity)&(snap.wgnk>0)][['pos','version','owner','entity','wgnk']].to_string())
lp_ent=snap.groupby('entity').wgnk.sum().to_dict()
lp_owner=snap.groupby('owner').wgnk.sum().to_dict()
def u9(s):  # decimal string of a float -> units floor
    return int((Decimal(s)*Decimal(10**9)).to_integral_value(rounding=ROUND_DOWN))
# 2a wallet
bad_w=[];grp=[]
for r in rows:
    a=r['payee_eth_address']; addrs=r['all_addresses'].split(';')
    mine=sum(bal.get(x,0) for x in addrs)
    single=bal.get(a,0)
    reg=Decimal(r['b0_wallet_wgnk'])
    if len(addrs)>1: grp.append((a,addrs,[bal.get(x,0)/1e9 for x in addrs],r['b0_wallet_wgnk'],r['lp_wgnk_before']))
    if abs(Decimal(mine)/Decimal(10**9)-reg)>Decimal('1e-6'):
        bad_w.append((a,mine/1e9,single/1e9,r['b0_wallet_wgnk'],r['all_addresses']))
print('2a wallet: rows compared',len(rows),'differ (>1e-6, sum over all_addresses)',len(bad_w)); [print('  ',b) for b in bad_w]
bad_single=[(r['payee_eth_address'],bal.get(r['payee_eth_address'],0)/1e9,r['b0_wallet_wgnk']) for r in rows if abs(Decimal(bal.get(r['payee_eth_address'],0))/Decimal(10**9)-Decimal(r['b0_wallet_wgnk']))>Decimal('1e-6')]
print('   wallet of the payee address alone differs:',len(bad_single)); [print('  ',b) for b in bad_single]
print('group rows (group_size>1):',len(grp)); [print('  ',g) for g in grp]
# exact check in units: repr(float(units/1e9)) roundtrip
ex=sum(1 for r in rows if float(r['b0_wallet_wgnk'])!=sum(bal.get(x,0) for x in r['all_addresses'].split(';'))/1e9)
print('   wallet float not bit-identical to units/1e9:',ex)
# addresses with balance at snapshot not in register
reg_addrs=set(); [reg_addrs.update(r['all_addresses'].split(';')) for r in rows]
miss=[(a,v/1e9) for a,v in bal.items() if v>0 and a not in reg_addrs]
print('addresses holding WGNK at snapshot that are not in any register row:',len(miss)); [print('  ',m) for m in sorted(miss,key=lambda x:-x[1])[:15]]
# 2b pending
bad_p=[]
for r in rows:
    a=r['payee_eth_address']; mine=sum(pu.get(x,0) for x in r['all_addresses'].split(';'))
    if abs(Decimal(mine)/Decimal(10**9)-Decimal(r['b0_pending_burn_wgnk']))>Decimal('1e-6'): bad_p.append((a,mine/1e9,r['b0_pending_burn_wgnk']))
    exp_to=';'.join(sorted(set().union(*[pto.get(x,set()) for x in r['all_addresses'].split(';')])))
    if exp_to!=r['gnk_native_gonka_address']: bad_p.append(('ADDR',a,exp_to,r['gnk_native_gonka_address']))
print('2b pending burn: rows compared',len(rows),'differ',len(bad_p),bad_p)
print('   pending owners not in register:',[a for a in pu if a not in reg_addrs])
# 2c LP
bad_l=[]; cnt_lp=0
for r in rows:
    a=r['payee_eth_address']; e=lp_ent.get(a,0.0); 
    if float(r['lp_wgnk_before'])>0: cnt_lp+=1
    if abs(e-float(r['lp_wgnk_before']))>1e-6: bad_l.append((a,e,r['lp_wgnk_before']))
    if float(r['lp_wgnk_before'])>0:
        owners=set(snap[(snap.entity==a)&(snap.wgnk>0)].owner)
        if not owners<=set(r['all_addresses'].split(';')): bad_l.append(('OWNER_NOT_IN_ROW',a,owners,r['all_addresses']))
print('2c LP: rows compared',len(rows),'rows with LP>0',cnt_lp,'differ',len(bad_l)); [print('  ',b) for b in bad_l]
print('   LP entities with wgnk>0 not a payee row:',[(e,v) for e,v in lp_ent.items() if v>0 and e not in {r['payee_eth_address'] for r in rows}])
# honest = wallet+pend+lp
bh=[r['payee_eth_address'] for r in rows if abs(float(r['b0_wallet_wgnk'])+float(r['b0_pending_burn_wgnk'])+float(r['lp_wgnk_before'])-float(r['honest_wgnk']))>1e-6]
print('honest_wgnk != wallet+pending+lp:',len(bh))
# 2d split
cells=0; diffs=[]
nat_rows={}; 
for r in rows:
    a=r['payee_eth_address']; addrs=r['all_addresses'].split(';')
    w_u=sum(bal.get(x,0) for x in addrs); p_u=sum(pu.get(x,0) for x in addrs); l_u=u9(r['lp_wgnk_before'])
    comp=w_u+p_u+l_u
    for v in ('v1','v2','v3'):
        tot=int(r[f'{v}_gnk_ngonka']); g=Decimal(r[f'{v}_gnk'])
        if p_u==0: nat=0
        elif w_u+l_u==0: nat=tot
        else: nat=tot*p_u//comp
        wg=tot-nat
        # floats via exact rational
        if p_u==0: natf=Fraction(0)
        else: natf=Fraction(g)*Fraction(p_u,comp)
        wgf=Fraction(g)-natf
        for col,exp,kind in ((f'{v}_gnk_native_ngonka',nat,'u'),(f'{v}_wgnk_v2_units',wg,'u'),(f'{v}_gnk_native',natf,'f'),(f'{v}_wgnk_v2',wgf,'f')):
            cells+=1
            if kind=='u':
                if int(r[col])!=exp: diffs.append((a,col,r[col],exp))
            else:
                if abs(Fraction(Decimal(r[col]))-exp)>Fraction(1,10**6): diffs.append((a,col,r[col],float(exp)))
        if nat>0 or float(r[f'{v}_gnk_native'])>0: nat_rows.setdefault(a,{})[v]=(nat,r[f'{v}_gnk_native'],r[f'{v}_wgnk_v2_units'],tot)
        # unit columns consistent with float columns (floor of float to 9 decimals within 1 unit)
        for col_u,col_f in ((f'{v}_gnk_native_ngonka',f'{v}_gnk_native'),(f'{v}_wgnk_v2_units',f'{v}_wgnk_v2')):
            if abs(int(r[col_u])-Decimal(r[col_f])*10**9)>2: diffs.append((a,'UNITS_VS_FLOAT',col_u,r[col_u],r[col_f]))
print('2d split: cells compared',cells,'differ',len(diffs)); [print('  ',d) for d in diffs[:40]]
print('rows with native>0:',json.dumps(nat_rows,indent=1))
# 3 logic
print('--- logic')
for v in ('v1','v2','v3'):
    nat_no_burn=[r['payee_eth_address'] for r in rows if int(r[f'{v}_gnk_native_ngonka'])>0 and sum(pu.get(x,0) for x in r['all_addresses'].split(';'))==0]
    burn_no_nat=[(r['payee_eth_address'],r[f'{v}_gnk'],r[f'{v}_paid']) for r in rows if int(r[f'{v}_gnk_native_ngonka'])==0 and sum(pu.get(x,0) for x in r['all_addresses'].split(';'))>0]
    w2_nobasis=[(r['payee_eth_address'],r[f'{v}_wgnk_v2'],r['category'],r[f'{v}_paid']) for r in rows if (int(r[f'{v}_wgnk_v2_units'])>0 or float(r[f'{v}_wgnk_v2'])>0) and sum(bal.get(x,0) for x in r['all_addresses'].split(';'))<=0 and lp_ent.get(r['payee_eth_address'],0)<=0]
    gnk_unpaid=[(r['payee_eth_address'],r[f'{v}_gnk']) for r in rows if r[f'{v}_paid']=='False' and float(r[f'{v}_gnk'])>0]
    natu_unpaid=[(r['payee_eth_address'],r[f'{v}_gnk_native']) for r in rows if r[f'{v}_paid']=='False' and float(r[f'{v}_gnk_native'])>0]
    print(v,'native without pre-attack burn:',nat_no_burn,'| burn but no native:',burn_no_nat,'| WGNK v2 without wallet/LP WGNK at snapshot:',len(w2_nobasis),w2_nobasis[:10],'| rows not paid but gnk>0:',len(gnk_unpaid),'| not paid but native>0:',natu_unpaid)
    paid=[r for r in rows if r[f'{v}_paid']=='True']
    print('   paid',len(paid),'with wgnk_v2>0',sum(int(r[f'{v}_wgnk_v2_units'])>0 for r in paid),'native>0',sum(int(r[f'{v}_gnk_native_ngonka'])>0 for r in paid),
          'sum wgnk2 units',sum(int(r[f'{v}_wgnk_v2_units']) for r in paid),'sum native units',sum(int(r[f'{v}_gnk_native_ngonka']) for r in paid),'sum gnk units',sum(int(r[f'{v}_gnk_ngonka']) for r in paid))
    print('   paid rows where gnk>0 but units==0:',[(r['payee_eth_address'],r[f'{v}_gnk']) for r in paid if float(r[f'{v}_gnk'])>0 and int(r[f'{v}_gnk_ngonka'])==0])
tw=json.loads(gzip.decompress(open(R+'data/raw/eth/twins.json.gz','rb').read()))
for r in rows:
    if r['gnk_native_gonka_address']:
        t=tw.get(r['payee_eth_address'],{})
        print('native addr',r['payee_eth_address'],r['gnk_native_gonka_address'],'twin',t.get('gonka'),t.get('kind'),'same' if t.get('gonka')==r['gnk_native_gonka_address'] else 'DIFFERENT','| gonka_address col',r['gonka_address'],'| twin state',t.get('gonka_state'))
# gonka_address column vs twins for all rows
dd=[(r['payee_eth_address'],r['gonka_address'],tw.get(r['payee_eth_address'],{}).get('gonka')) for r in rows if r['gonka_address'] and r['gonka_address']!=tw.get(r['payee_eth_address'],{}).get('gonka')]
print('gonka_address column differs from twins:',len(dd),dd[:5])
