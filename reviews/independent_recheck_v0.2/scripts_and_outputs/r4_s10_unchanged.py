# Check 1: nothing else changed vs commit 0690139 (text comparison)
import csv, hashlib
from decimal import Decimal
R='/v/02_work_v0.2/registers/'; O='/s/old/'
def rd(p):
    with open(p,newline='',encoding='utf-8') as f:
        r=list(csv.reader(f))
    return r[0], r[1:]
h0,r0=rd(O+'register_detailed.csv'); h1,r1=rd(R+'register_detailed.csv')
print('register_detailed rows old/new',len(r0),len(r1)); 
print('old cols',len(h0),'new cols',len(h1)); print('added cols',[c for c in h1 if c not in h0]); print('removed cols',[c for c in h0 if c not in h1])
print('old col order preserved as prefix:', h1[:len(h0)]==h0)
ix1={c:i for i,c in enumerate(h1)}
cells=diff=0
for a,b in zip(r0,r1):
    for i,c in enumerate(h0):
        cells+=1
        if a[i]!=b[ix1[c]]:
            diff+=1
            if diff<=20: print('DIFF',a[0],c,a[i],b[ix1[c]])
print('register_detailed: cells compared',cells,'differ',diff)
for n in (1,2,3):
    h0,r0=rd(O+f'option_{n}_payouts.csv'); h1,r1=rd(R+f'option_{n}_payouts.csv')
    i0={c:i for i,c in enumerate(h0)}; i1={c:i for i,c in enumerate(h1)}
    print(f'option {n}: rows old/new',len(r0),len(r1),'| removed cols',[c for c in h0 if c not in h1],'| added cols',[c for c in h1 if c not in h0])
    same_order=[a[i0['payee_eth_address']] for a in r0]==[b[i1['payee_eth_address']] for b in r1]
    print('  same addresses in same order:',same_order)
    common=[c for c in h0 if c in h1]
    cells=diff=0
    for a,b in zip(r0,r1):
        for c in common:
            cells+=1
            if a[i0[c]]!=b[i1[c]]:
                diff+=1
                if diff<=10: print('  DIFF',a[1],c,a[i0[c]],b[i1[c]])
    print('  common cols',common); print('  cells compared',cells,'differ',diff)
    # gnk split
    bad_u=bad_f=0; maxd=Decimal(0)
    for a,b in zip(r0,r1):
        if int(b[i1['wgnk_v2_units']])+int(b[i1['gnk_native_ngonka']])!=int(a[i0['gnk_ngonka']]):
            bad_u+=1; print('  UNITS',a[1],a[i0['gnk_ngonka']],b[i1['wgnk_v2_units']],b[i1['gnk_native_ngonka']])
        d=abs(Decimal(b[i1['wgnk_v2']])+Decimal(b[i1['gnk_native']])-Decimal(a[i0['gnk']]))
        maxd=max(maxd,d)
        if d>Decimal('1e-6'): bad_f+=1; print('  FLOAT',a[1],a[i0['gnk']],b[i1['wgnk_v2']],b[i1['gnk_native']])
    print('  units sum mismatches',bad_u,'| float sum mismatches >1e-6',bad_f,'max abs diff',maxd)
for f in ['changes_vs_v0.1.csv','below_payout_threshold.csv','attacker_addresses.csv','change_reasons.csv','bridge_reserve_holders_gonka.csv']:
    a=open(O+f,'rb').read(); b=open(R+f,'rb').read()
    print(f,'identical bytes:',a==b, hashlib.sha256(b).hexdigest()[:16])
# register.csv
h0,r0=rd(O+'register.csv'); h1,r1=rd(R+'register.csv'); i1={c:i for i,c in enumerate(h1)}
print('register.csv rows',len(r0),len(r1),'added',[c for c in h1 if c not in h0],'removed',[c for c in h0 if c not in h1])
cells=diff=0
for a,b in zip(r0,r1):
    for i,c in enumerate(h0):
        cells+=1
        if a[i]!=b[i1[c]]: diff+=1; print('DIFF',a[0],c,a[i],b[i1[c]]) if diff<10 else None
print('register.csv old cells compared',cells,'differ',diff)
# parameters
h0,r0=rd(O+'parameters_and_totals.csv'); h1,r1=rd(R+'parameters_and_totals.csv')
d0=dict(r0); d1=dict(r1)
print('parameters: old',len(d0),'new',len(d1),'changed old keys',[k for k in d0 if d1.get(k)!=d0[k]],'new keys',[k for k in d1 if k not in d0])
# in flight
h0,r0=rd(O+'bridge_requests_in_flight.csv'); h1,r1=rd(R+'bridge_requests_in_flight.csv')
print('in_flight rows',len(r0),len(r1),'added',[c for c in h1 if c not in h0]); 
print('in_flight old cells identical:', all(a==b[:len(h0)] for a,b in zip(r0,r1)) and h1[:len(h0)]==h0, 'payout_form values',set(b[-1] for b in r1))
