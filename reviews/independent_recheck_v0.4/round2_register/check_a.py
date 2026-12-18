# Check A: rebuild expected v0.4 register from v0.3 register + decision tables. Independent code, exact rationals.
import csv, json, hashlib, sys
from fractions import Fraction as F
B3='/v4/00_baseline_v0.3'; B4='/v4/02_work_v0.4'
CUR=['gnk','usdt','usdc','dai','eth']; OPT=['v1','v2','v3']
def rd(p): return list(csv.DictReader(open(p)))
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()
files=['registers/register_detailed.csv','registers/contract_beneficiaries.csv','registers/contract_payee_notes.csv','registers/contract_amounts_not_issued.csv','registers/changes_vs_v0.3.csv','registers/change_reasons_v0.4.csv','model/critique/contract_payees.csv','model/summary_three_options.json','data/raw/bridges/bridged_wgnk.json.gz','data/raw/eth/contract_evidence.json.gz']
print('== sha256')
for f in files: print(' v0.4',sha(B4+'/'+f),f)
for f in ['registers/register_detailed.csv','registers/contract_beneficiaries.csv','model/critique/contract_payees.csv']: print(' v0.3',sha(B3+'/'+f),f)

R3={r['payee_eth_address']:r for r in rd(B3+'/registers/register_detailed.csv')}
R4={r['payee_eth_address']:r for r in rd(B4+'/registers/register_detailed.csv')}
CP3={r['payee_eth_address']:r for r in rd(B3+'/model/critique/contract_payees.csv')}
CP4={r['payee_eth_address']:r for r in rd(B4+'/model/critique/contract_payees.csv')}
BEN3=rd(B3+'/registers/contract_beneficiaries.csv'); BEN4=rd(B4+'/registers/contract_beneficiaries.csv')
N4={r['payee_eth_address']:r for r in rd(B4+'/registers/contract_payee_notes.csv')}
N3={r['payee_eth_address']:r for r in rd(B3+'/registers/contract_payee_notes.csv')}
print('rows v0.3',len(R3),'v0.4',len(R4),'| notes v0.3',len(N3),'v0.4',len(N4),'| contract_payees v0.3',len(CP3),'v0.4',len(CP4))

def amt(row):
    return {(o,c):F(row[f'{o}_{c}']) for o in OPT for c in CUR}
def cp_amt(row):
    d={}
    for o in OPT:
        d[(o,'gnk')]=F(row[f'{o}_wgnk_v2']); d[(o,'usdt')]=F(row[f'{o}_usdt']); d[(o,'usdc')]=F(row[f'{o}_usdc']); d[(o,'dai')]=F(0); d[(o,'eth')]=F(row[f'{o}_eth'])
    return d
ZERO={(o,c):F(0) for o in OPT for c in CUR}

# 1. pre-rule amounts
P={a:amt(r) for a,r in R3.items()}
unpaid3=[a for a,r in CP3.items() if r['decision']=='not_paid']
routed3=[a for a,r in CP3.items() if r['decision']=='pay_beneficiaries']
print('v0.3: not_paid',len(unpaid3),'pay_beneficiaries',len(routed3),'pay_contract',sum(r['decision']=='pay_contract' for r in CP3.values()))
# pre-rule columns of the 21 contracts must be the same in the v0.4 table
bad=0
for a in unpaid3+routed3:
    for k in [f'{o}_{c}' for o in OPT for c in ('wgnk_v2','usdt','usdc','eth')]:
        if a not in CP4 or CP3[a][k]!=CP4[a][k]:
            bad+=1; print('  PRE-RULE MISMATCH',a,k,CP3[a][k],CP4.get(a,{}).get(k))
print('pre-rule columns v0.3 table == v0.4 table for the 21 contracts: mismatches',bad,'(string compare, 21x12 cells)')
for a in unpaid3+routed3:
    # in v0.3 these rows must be zero in the register
    assert all(v==0 for v in P[a].values()), a
    P[a]=cp_amt(CP3[a])
# undo v0.3 routing
for b in BEN3:
    c=b['contract_eth_address']; x=b['beneficiary_eth_address']; s=F(int(b['share_numerator']),int(b['share_denominator']))
    for k,v in cp_amt(CP3[c]).items(): P[x][k]-=s*v
# shares of v0.3 that did not sum to 1 (remainder dropped in v0.3)
# 2. apply v0.4
E={a:dict(v) for a,v in P.items()}
via={}
for a,n in N4.items():
    if n['decision']=='pay_beneficiaries':
        E.setdefault(a,dict(ZERO))
        if a not in P: print('  contract without pre-rule amounts',a)
for a,n in N4.items():
    if n['decision']!='pay_beneficiaries': continue
    src=P.get(a,ZERO)
    bens=[b for b in BEN4 if b['contract_eth_address']==a]
    if not bens: print('  pay_beneficiaries without beneficiaries',a)
    for b in bens:
        x=b['beneficiary_eth_address']; s=F(int(b['share_numerator']),int(b['share_denominator']))
        E.setdefault(x,dict(ZERO))
        for (o,c),v in src.items():
            if b['scope']=='all' or (b['scope']=='wgnk' and c=='gnk'):
                E[x][(o,c)]+=s*v
            elif b['scope'] not in('all','wgnk'): print('  unknown scope',b)
        via[x]=via.get(x,F(0))+s*src[('v1','gnk')]
    E[a]=dict(ZERO)
for b in BEN4:
    if N4.get(b['contract_eth_address'],{}).get('decision')!='pay_beneficiaries': print('  beneficiaries for non-pay_beneficiaries contract',b['contract_eth_address'])
    x=b['beneficiary_eth_address']
    if x in N4 and N4[x]['decision']!='pay_contract': print('  beneficiary is itself routed further:',x,N4[x]['decision'])

# 3. compare
touched=set(N4)|set(N3)|{b['beneficiary_eth_address'] for b in BEN3+BEN4}|{b['contract_eth_address'] for b in BEN3+BEN4}
allz=lambda d: all(abs(v)<F(1,10**12) for v in d.values())
exp_rows={a for a in E if not (a not in R3 and allz(E[a]))}
print('address set: only in expected',sorted(a for a in exp_rows-set(R4)), '| only in v0.4',sorted(set(R4)-exp_rows))
for a in sorted(exp_rows-set(R4)): print('   expected-only row',a,'all zero:',allz(E[a]),{k:float(v) for k,v in E[a].items() if v})
ncell=0; maxd=F(0); maxwhere=None; diffs=[]
for a in sorted(set(R4)|exp_rows):
    e=E.get(a,ZERO); r=amt(R4[a]) if a in R4 else ZERO
    for k in e:
        ncell+=1; d=abs(e[k]-r[k])
        if d>maxd: maxd=d; maxwhere=(a,k)
        if d>F(1,10**6): diffs.append((a,k,float(e[k]),float(r[k])))
print('cells compared (addresses x 3 options x 5 currencies):',ncell,'addresses',len(set(R4)|exp_rows))
print('largest absolute difference: %.3e'%float(maxd),maxwhere)
print('cells differing by more than 1e-6:',len(diffs))
for d in diffs: print('   DIFF',d)
# untouched addresses: every cell (all columns) identical to v0.3
unt=[a for a in R4 if a not in touched]
cols=list(next(iter(R4.values())).keys())
nd=0; ncmp=0
for a in unt:
    if a not in R3: print('   untouched address missing in v0.3',a); nd+=1; continue
    for c in cols:
        ncmp+=1
        if R3[a][c]!=R4[a][c]: nd+=1; print('   UNTOUCHED CHANGED',a,c,R3[a][c],'->',R4[a][c])
print('untouched addresses',len(unt),'cells compared as strings (all',len(cols),'columns):',ncmp,'differences',nd)
miss=[a for a in R3 if a not in R4]
print('rows of v0.3 missing in v0.4:',miss,'| new rows in v0.4:',sorted(a for a in R4 if a not in R3))
# touched addresses: non-amount columns that changed
print('touched addresses: other columns that changed (not amounts/units/value/paid):')
skip=lambda c: c[:3] in('v1_','v2_','v3_')
for a in sorted(touched):
    if a in R3 and a in R4:
        ch=[(c,R3[a][c],R4[a][c]) for c in cols if not skip(c) and R3[a][c]!=R4[a][c]]
        if ch: print('   ',a,ch)
# units columns
print('unit columns vs exact amounts (floor):')
U={'gnk':('gnk_ngonka',9),'usdt':('usdt_units',6),'usdc':('usdc_units',6),'dai':('dai_wei',18),'eth':('eth_wei',18)}
nu=0; ub=[]
for a in R4:
    if a not in touched: continue
    for o in OPT:
        for c,(col,dec) in U.items():
            nu+=1
            ex=E[a][(o,c)]*10**dec
            got=int(R4[a][f'{o}_{col}'])
            if abs(ex-got)>=1 and abs(ex-got)>F(1,1000)*0+1: ub.append((a,o,c,float(ex),got))
print('  cells',nu,'off by one unit or more:',len(ub))
for u in ub: print('   ',u)
# via_contract_wgnk
vb=[(a,float(via.get(a,0)),R4[a]['via_contract_wgnk']) for a in R4 if abs(F(R4[a]['via_contract_wgnk'])-via.get(a,F(0)))>F(1,10**6)]
print('via_contract_wgnk mismatches:',len(vb),vb)
# decisions column
db=[(a,R4[a]['contract_decision'],N4[a]['decision']) for a in N4 if a in R4 and R4[a]['contract_decision']!=N4[a]['decision']]
print('contract_decision column vs notes mismatches:',db,'| notes rows not in register:',[a for a in N4 if a not in R4])
print('rows with payee_is_contract=True not in notes:',[a for a,r in R4.items() if r['payee_is_contract']=='True' and a not in N4])

# 4. paid flags
ETH=F(str(json.load(open(B4+'/model/summary_three_options.json'))['eth_usd_now']))
def rules(g,usd,usdt,usdc,dai,eth):
    return {'gnk>0.5 or money_usd>0.01':g>F(1,2) or usd>F(1,100),
            'gnk>=0.5 or money_usd>=0.01':g>=F(1,2) or usd>=F(1,100),
            'any amount>0':g>0 or usd>0,
            'gnk>0.5 or any single money>0.01':g>F(1,2) or max(usdt,usdc,dai)>F(1,100) or eth*ETH>F(1,100)}
for name,REG in (('v0.3',R3),('v0.4',R4)):
    cnt={}; tot=0; ex={}
    for a,r in REG.items():
        for o in OPT:
            g=F(r[f'{o}_gnk']); usdt=F(r[f'{o}_usdt']);usdc=F(r[f'{o}_usdc']);dai=F(r[f'{o}_dai']);eth=F(r[f'{o}_eth'])
            usd=usdt+usdc+dai+eth*ETH; flag=r[f'{o}_paid']=='True'; tot+=1
            for k,v in rules(g,usd,usdt,usdc,dai,eth).items():
                if v!=flag: cnt[k]=cnt.get(k,0)+1; ex.setdefault(k,[]).append((a,o,float(g),float(usd),flag))
    print('paid flag',name,'cells',tot,'mismatches per candidate rule:',{k:cnt.get(k,0) for k in rules(F(0),F(0),F(0),F(0),F(0),F(0))})
    for k in ex:
        if len(ex[k])<=6: print('    ',k,ex[k])
# expected flags from expected amounts
fb=[]
for a in R4:
    for o in OPT:
        e=E[a]; g=e[(o,'gnk')]; usd=e[(o,'usdt')]+e[(o,'usdc')]+e[(o,'dai')]+e[(o,'eth')]*ETH
        exp=(g>F(1,2) or usd>F(1,100))
        if exp!=(R4[a][f'{o}_paid']=='True'): fb.append((a,o,float(g),float(usd),R4[a][f'{o}_paid']))
print('paid flags expected (rule gnk>0.5 or money_usd>0.01 on MY amounts) vs v0.4:',len(R4)*3,'cells, mismatches',len(fb),fb)
# closest margins among touched rows
print('touched rows near the threshold or unpaid with a non-zero amount:')
for a in sorted(touched):
    if a in R4:
        for o in OPT:
            g=float(E[a][(o,'gnk')]); usd=float(E[a][(o,'usdt')]+E[a][(o,'usdc')]+E[a][(o,'dai')]+E[a][(o,'eth')]*ETH)
            if (g or usd) and R4[a][f'{o}_paid']!='True': print('   not paid:',a,o,'gnk',g,'money_usd',usd)

# 5. changes_vs_v0.3
CH=rd(B4+'/registers/changes_vs_v0.3.csv'); RS={r['address']:r for r in rd(B4+'/registers/change_reasons_v0.4.csv')}
print('changes file rows',len(CH),'currencies',sorted({r['currency'] for r in CH}),'options',sorted({r['option'] for r in CH}))
mine={}
cm={'gnk':'GNK','usdt':'USDT','usdc':'USDC','dai':'DAI','eth':'ETH'}
for a in set(R3)|set(R4):
    for o in OPT:
        for c in CUR:
            x=F(R3[a][f'{o}_{c}']) if a in R3 else F(0); y=F(R4[a][f'{o}_{c}']) if a in R4 else F(0)
            if x!=y: mine[(a,o[1],cm[c])]=(x,y)
theirs={(r['payee_eth_address'],r['option'],r['currency']):r for r in CH}
print('changed cells: mine',len(mine),'file',len(theirs),'only mine',sorted(set(mine)-set(theirs)),'only file',sorted(set(theirs)-set(mine)))
vb=0
for k in set(mine)&set(theirs):
    r=theirs[k]
    if abs(F(r['v0.3'])-mine[k][0])>F(1,10**9) or abs(F(r['v0.4'])-mine[k][1])>F(1,10**9) or abs(F(r['change'])-(mine[k][1]-mine[k][0]))>F(1,10**9): vb+=1; print('   VALUE MISMATCH',k,r['v0.3'],r['v0.4'],r['change'],[float(z) for z in mine[k]])
print('value mismatches in changes file:',vb)
ca={k[0] for k in mine}
print('changed addresses',len(ca),'reasons rows',len(RS),'changed without reason',sorted(ca-set(RS)),'reason without change',sorted(set(RS)-ca))
print('empty reasons in changes file:',sum(1 for r in CH if not r['reason'].strip()),'| reason text differs from reasons table:',sum(1 for r in CH if RS.get(r['payee_eth_address'],{}).get('reason')!=r['reason']))
small=[(k,float(v[1]-v[0])) for k,v in mine.items() if abs(v[1]-v[0])<F(1,10**6)]
print('changed cells smaller than 1e-6:',small)
# paid flags that changed
pf=[(a,o,R3[a][f'{o}_paid'] if a in R3 else None,R4[a][f'{o}_paid'] if a in R4 else None) for a in sorted(set(R3)|set(R4)) for o in OPT if (R3.get(a,{}).get(f'{o}_paid','False')=='True')!=(R4.get(a,{}).get(f'{o}_paid','False')=='True')]
print('paid flags changed v0.3->v0.4:',len(pf))
for x in pf: print('   ',x)

# 6. totals
S=json.load(open(B4+'/model/summary_three_options.json'))['variants']; S3=json.load(open(B3+'/model/summary_three_options.json'))['variants']
for o in OPT:
    paid=[a for a in R4 if R4[a][f'{o}_paid']=='True']
    t={c:sum(E[a][(o,c)] for a in paid) for c in CUR}
    tall={c:sum(E[a][(o,c)] for a in R4) for c in CUR}
    s=S[o]
    print(o,'recipients mine',len(paid),'summary',s['recipients'],'(v0.3:',S3[o]['recipients'],')')
    for c in CUR:
        print('    %-4s mine(paid rows) %.9f  mine(all rows) %.9f  summary %.9f  diff(paid) %.3e'%(c,float(t[c]),float(tall[c]),s['totals'][c],float(t[c])-s['totals'][c]), ' v0.3 summary %.9f delta %.9f'%(S3[o]['totals'][c],s['totals'][c]-S3[o]['totals'][c]))
    print('    recipients_gnk mine',sum(1 for a in paid if E[a][(o,'gnk')]>0),'summary',s.get('recipients_gnk'),'recipients_money mine',sum(1 for a in paid if any(E[a][(o,c)]>0 for c in CUR[1:])),'summary',s.get('recipients_money'))
