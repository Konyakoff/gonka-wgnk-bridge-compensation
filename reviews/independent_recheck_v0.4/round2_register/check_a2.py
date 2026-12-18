# Check A2: payout lists and other register files against register_detailed.csv (v0.4)
import csv, hashlib
from fractions import Fraction as F
B4='/v4/02_work_v0.4/registers/'
def rd(p): return list(csv.DictReader(open(B4+p)))
R={r['payee_eth_address']:r for r in rd('register_detailed.csv')}
N={r['payee_eth_address']:r for r in rd('contract_payee_notes.csv')}
BEN=rd('contract_beneficiaries.csv')
for f in ['option_1_payouts.csv','option_2_payouts.csv','option_3_payouts.csv','register.csv','below_payout_threshold.csv']:
    print('sha256',hashlib.sha256(open(B4+f,'rb').read()).hexdigest(),f)
for i in (1,2,3):
    P={r['payee_eth_address']:r for r in rd(f'option_{i}_payouts.csv')}
    paid={a for a,r in R.items() if r[f'v{i}_paid']=='True'}
    bad=0
    for a in paid&set(P):
        r=R[a]; p=P[a]
        pairs=[(p['wgnk_v2'],r[f'v{i}_wgnk_v2']),(p['gnk_native'],r[f'v{i}_gnk_native']),(p['usdt'],r[f'v{i}_usdt']),(p['usdc'],r[f'v{i}_usdc']),(p['eth'],r[f'v{i}_eth']),(p['wgnk_v2_units'],r[f'v{i}_wgnk_v2_units']),(p['usdt_units'],r[f'v{i}_usdt_units']),(p['usdc_units'],r[f'v{i}_usdc_units']),(p['eth_wei'],r[f'v{i}_eth_wei']),(p['payee_address_kind'],r['payee_address_kind'])]
        if any(x!=y for x,y in pairs): bad+=1; print('   MISMATCH',a,[(x,y) for x,y in pairs if x!=y])
    routed=[a for a in P if N.get(a,{}).get('decision')=='pay_beneficiaries']
    su=sum(int(p['wgnk_v2_units']) for p in P.values()); sn=sum(int(p['gnk_native_ngonka']) for p in P.values())
    print(f'option {i}: payout rows {len(P)} | paid flags {len(paid)} | only in list {len(set(P)-paid)} only flagged {len(paid-set(P))} | rows with different cells {bad} | routed contracts present in the list: {routed} | sum wgnk_v2_units {su} gnk_native_ngonka {sn} usdt_units {sum(int(p["usdt_units"]) for p in P.values())} usdc_units {sum(int(p["usdc_units"]) for p in P.values())} eth_wei {sum(int(p["eth_wei"]) for p in P.values())}')
    kinds={}
    for a,p in P.items():
        if p['payee_address_kind'].startswith('contract'): kinds[a]=p['payee_address_kind']
    print('   contracts in the payout list:',len(kinds),'| not in notes:',[a for a in kinds if a not in N],'| notes pay_contract rows absent from the list:',[a for a,n in N.items() if n['decision']=='pay_contract' and a not in P])
    print('   rows with empty address kind in the payout list:',[a for a,p in P.items() if not p['payee_address_kind']])
bt={r['payee_eth_address'] for r in rd('below_payout_threshold.csv')}
exp={a for a,r in R.items() if r['v3_paid']!='True' and r['v1_paid']!='True' and r['v2_paid']!='True' and any(F(r[f'v{i}_{c}'])>0 for i in (1,2,3) for c in ('gnk','usdt','usdc','dai','eth'))}
print('below_payout_threshold.csv rows',len(bt),'| my set (non-zero amount, never paid)',len(exp),'| only file',sorted(bt-exp)[:5],'| only mine',sorted(exp-bt)[:5])
print('   small beneficiaries in the file:',{a:(a in bt) for a in ['0x05008c08a20579ca5b9511f4a7b446479863e5e1','0x3692dea4346c95eb3957d8022c40373ab2a21369','0xde5ce22a56ed76bf7054121500b23a718399feb7']})
rg={r['payee_eth_address']:r for r in rd('register.csv')}
print('register.csv rows',len(rg),'columns',list(next(iter(rg.values())).keys())[:40])
cols=[c for c in next(iter(rg.values())).keys() if c in next(iter(R.values()))]
d=sum(1 for a in rg for c in cols if a in R and rg[a][c]!=R[a][c]); print('   register.csv vs register_detailed.csv: common columns',len(cols),'different cells',d,'| addresses only in one:',len(set(rg)^set(R)))
print('beneficiaries: owner group / group size')
for a in sorted({b['beneficiary_eth_address'] for b in BEN}):
    r=R[a]; print('  ',a,'group',r['owner_group'][:12],'size',r['group_size'],'category',r['category'],'gonka status:',r['gonka_address_status'])
