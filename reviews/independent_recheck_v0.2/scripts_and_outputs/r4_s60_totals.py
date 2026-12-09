# Check 6: totals vs payout_form_summary.csv, parameters_and_totals.csv, XLSX sheets
import pandas as pd, csv, math
from decimal import Decimal
from fractions import Fraction
R='/v/02_work_v0.2/registers/'
rows=list(csv.DictReader(open(R+'register_detailed.csv',newline='')))
pm=dict(csv.reader(open(R+'parameters_and_totals.csv',newline='')))
fs=list(csv.DictReader(open(R+'payout_form_summary.csv',newline='')))
fl=list(csv.DictReader(open(R+'bridge_requests_in_flight.csv',newline='')))
per={}
for x in fl: per[x['gonka_sender']]=per.get(x['gonka_sender'],Decimal(0))+Decimal(x['gnk'])
infl={a:v for a,v in per.items() if v>=Decimal('0.5')}
print('in-flight: all',len(per),sum(per.values()),'| >=0.5 GNK',len(infl),sum(infl.values()),'| parameters in_flight_gnk_native',pm['in_flight_gnk_native'])
cmp=0;bad=0
def chk(name,mine,theirs,tol=1e-6):
    global cmp,bad
    cmp+=1; ok=abs(float(mine)-float(theirs))<=tol
    if not ok: bad+=1
    print(('OK  ' if ok else 'DIFF'),name,'mine',float(mine),'file',theirs)
for n in (1,2,3):
    v=f'v{n}'; paid=[r for r in rows if r[f'{v}_paid']=='True']
    tot={k:math.fsum(float(r[f'{v}_{k}']) for r in paid) for k in ('wgnk_v2','gnk_native','usdt','usdc','eth','gnk')}
    totx={k:sum(Fraction(Decimal(r[f'{v}_{k}'])) for r in paid) for k in ('wgnk_v2','gnk_native','gnk')}
    cnt={k:sum(float(r[f'{v}_{k}'])>0 for r in paid) for k in ('wgnk_v2','gnk_native','usdt','usdc','eth')}
    chk(f'{v}_total_wgnk_v2 (parameters)',tot['wgnk_v2'],pm[f'{v}_total_wgnk_v2']); chk(f'{v}_total_gnk_native (parameters)',tot['gnk_native'],pm[f'{v}_total_gnk_native'])
    chk(f'{v} wgnk_v2+native vs {v}_total_gnk (parameters)',tot['wgnk_v2']+tot['gnk_native'],pm[f'{v}_total_gnk'])
    chk(f'{v} recipients',len(paid),pm[f'{v}_recipients'],0)
    for form,k in (('WGNK v2','wgnk_v2'),('native GNK (burned before the attack, not delivered)','gnk_native'),('USDT','usdt'),('USDC','usdc'),('ETH','eth')):
        f=[x for x in fs if x['option']==str(n) and x['form']==form][0]
        chk(f'summary opt{n} {form} total',tot[k],f['total']); chk(f'summary opt{n} {form} recipients',cnt[k],f['recipients'],0)
    f=[x for x in fs if x['option']==str(n) and x['form'].startswith('native GNK (GNK')][0]
    chk(f'summary opt{n} in-flight total',sum(infl.values()),f['total']); chk(f'summary opt{n} in-flight recipients',len(infl),f['recipients'],0)
    for k in ('usdt','usdc','eth'): chk(f'{v}_total_{k} (parameters)',tot[k],pm[f'{v}_total_{k}'])
    # per-option csv
    o=list(csv.DictReader(open(R+f'option_{n}_payouts.csv',newline='')))
    chk(f'option_{n}_payouts.csv sum wgnk_v2',math.fsum(float(x['wgnk_v2']) for x in o),pm[f'{v}_total_wgnk_v2']); chk(f'option_{n}_payouts.csv sum gnk_native',math.fsum(float(x['gnk_native']) for x in o),pm[f'{v}_total_gnk_native'])
    print('   units: wgnk_v2',sum(int(x['wgnk_v2_units']) for x in o),'native',sum(int(x['gnk_native_ngonka']) for x in o),'| exact sum of float cells wgnk_v2',float(totx['wgnk_v2']),'native',float(totx['gnk_native']))
print('summary rows',len(fs),'forms per option',{n:sum(x['option']==str(n) for x in fs) for n in (1,2,3)})
# XLSX
X=R+'Gonka_Compensation_Register_3_Options.xlsx'
xl=pd.ExcelFile(X); print('sheets',xl.sheet_names)
old=pd.ExcelFile('/s/old/reg.xlsx'); print('old sheets',old.sheet_names)
def same(df_x,csv_path,name):
    global cmp,bad
    c=pd.read_csv(csv_path,dtype=str,keep_default_na=False)
    x=df_x.copy()
    cmp+=1
    if list(x.columns)!=list(c.columns) or len(x)!=len(c):
        bad+=1; print('DIFF',name,'shape/cols',x.shape,c.shape,[k for k in c.columns if k not in x.columns]); return
    nd=0; cells=0; ex=[]
    for col in c.columns:
        for i,(a,b) in enumerate(zip(x[col],c[col])):
            cells+=1
            if a is None or (isinstance(a,float) and math.isnan(a)): a=''
            if isinstance(a,bool): a=str(a)
            sa=str(a)
            if sa==b: continue
            try:
                if abs(float(sa)-float(b))<=1e-9*max(1,abs(float(b))): continue
            except Exception: pass
            nd+=1; ex.append((col,i,sa,b))
    if nd: bad+=1
    print(('OK  ' if nd==0 else 'DIFF'),name,'rows',len(c),'cells',cells,'differ',nd,ex[:5])
for n in (1,2,3): same(xl.parse(f'Option {n}',dtype=object),R+f'option_{n}_payouts.csv',f'XLSX Option {n} vs option_{n}_payouts.csv')
same(xl.parse('Payout form',dtype=object),R+'payout_form_summary.csv','XLSX Payout form vs payout_form_summary.csv')
same(xl.parse('All addresses (detailed)',dtype=object),R+'register_detailed.csv','XLSX All addresses (detailed) vs register_detailed.csv')
same(xl.parse('All options',dtype=object),R+'register.csv','XLSX All options vs register.csv')
same(xl.parse('Bridge requests in flight',dtype=object),R+'bridge_requests_in_flight.csv','XLSX in flight vs csv')
same(xl.parse('Parameters and totals',dtype=object),R+'parameters_and_totals.csv','XLSX parameters vs csv')
same(xl.parse('Changes vs v0.1',dtype=object),R+'changes_vs_v0.1.csv','XLSX changes vs csv')
same(xl.parse('Attacker addresses',dtype=object),R+'attacker_addresses.csv','XLSX attackers vs csv')
same(xl.parse('Bridge reserve (Gonka)',dtype=object),R+'bridge_reserve_holders_gonka.csv','XLSX reserve vs csv')
# XLSX sums by sheet
for n in (1,2,3):
    s=xl.parse(f'Option {n}'); d=xl.parse('All addresses (detailed)'); p=d[d[f'v{n}_paid']==True]
    print(f'XLSX Option {n}: rows',len(s),'sum wgnk_v2',s.wgnk_v2.sum(),'sum native',s.gnk_native.sum(),'| detailed sheet paid rows',len(p),'sum wgnk_v2',p[f'v{n}_wgnk_v2'].sum(),'native',p[f'v{n}_gnk_native'].sum(),'| parameters',pm[f'v{n}_total_wgnk_v2'],pm[f'v{n}_total_gnk_native'])
    # unit columns as stored in xlsx: text or number? precision loss check
    su=xl.parse(f'Option {n}',dtype=object)
    print('    unit column cell types:',{c:set(type(v).__name__ for v in su[c]) for c in ('wgnk_v2_units','gnk_native_ngonka','eth_wei','usdt_units')})
print('comparisons',cmp,'bad',bad)
