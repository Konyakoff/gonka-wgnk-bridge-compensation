import pandas as pd
R='/v/02_work_v0.2/'
pd.set_option('display.width',280); pd.set_option('display.max_columns',50); pd.set_option('display.max_colwidth',60)
d=pd.read_csv(R+'registers/register_detailed.csv')
held=d.b0_wallet_wgnk+d.lp_wgnk_before
for v in ('v1','v2','v3'):
    x=d[d[f'{v}_paid']]
    over=x[x[f'{v}_gnk']>x.honest_wgnk+1e-6]
    print(v,'paid rows where GNK payout > honest WGNK at snapshot:',len(over), 'excess sum',(over[f'{v}_gnk']-over.honest_wgnk).sum())
    print(over[['payee_eth_address','category','b0_wallet_wgnk','lp_wgnk_before','b0_pending_burn_wgnk',f'{v}_gnk',f'{v}_wgnk_v2']].head(10).to_string())
    z=x[(x[f'{v}_wgnk_v2']>0)&(held[x.index]<=0)]
    print(v,'paid, wgnk_v2>0, held==0:',len(z))
    print(v,'paid rows by form: wgnk_v2 only',((x[f'{v}_wgnk_v2']>0)&(x[f'{v}_gnk_native']==0)).sum(),'native only',((x[f'{v}_wgnk_v2']==0)&(x[f'{v}_gnk_native']>0)).sum(),'both',((x[f'{v}_wgnk_v2']>0)&(x[f'{v}_gnk_native']>0)).sum(),'no GNK part',((x[f'{v}_gnk']==0)).sum())
u=d[~(d.v1_paid|d.v2_paid|d.v3_paid)]
print('unpaid rows with wgnk_v2>0 and no WGNK at snapshot:'); print(u[(u.v1_wgnk_v2>0)&(held[u.index]<=0)][['payee_eth_address','category','b0_wallet_wgnk','lp_wgnk_before','v1_gnk','v1_wgnk_v2','v3_gnk','v3_value_usd','payee_address_kind']].to_string())
print('kind for unpaid rows:',u.payee_address_kind.fillna('<empty>').value_counts().to_dict(), u.payee_is_contract.value_counts().to_dict())
p=d[(d.v1_paid|d.v2_paid|d.v3_paid)]
print('kind for paid rows:',p.payee_address_kind.fillna('<empty>').value_counts().to_dict(), p.payee_is_contract.value_counts().to_dict())
print('gnk_native_gonka_address filled rows:',d.gnk_native_gonka_address.notna().sum())
# option lists gnk_native_gonka_address
for n in (1,2,3):
    o=pd.read_csv(R+f'registers/option_{n}_payouts.csv')
    print(n,'list rows',len(o),'native>0',(o.gnk_native>0).sum(),'addr filled',o.gnk_native_gonka_address.notna().sum(),'mismatch fill', ((o.gnk_native>0)!=o.gnk_native_gonka_address.notna()).sum())
    print(o[o.gnk_native>0][['rank','payee_eth_address','wgnk_v2','gnk_native','gnk_native_gonka_address','wgnk_v2_units','gnk_native_ngonka']].to_string())
    j=o.merge(d,on='payee_eth_address',suffixes=('','_d'))
    v=f'v{n}'
    for a,b in (('wgnk_v2',f'{v}_wgnk_v2'),('gnk_native',f'{v}_gnk_native'),('wgnk_v2_units',f'{v}_wgnk_v2_units'),('gnk_native_ngonka',f'{v}_gnk_native_ngonka'),('payee_address_kind','payee_address_kind'),('payee_eth_address_checksum','payee_eth_address_checksum')):
        bb=b if b not in o.columns else b+'_d'
        print('   ',a,'vs register:',len(j),'rows, differ',(j[a].astype(str)!=j[bb].astype(str)).sum())
    print('   paid set equals list set:', set(o.payee_eth_address)==set(d[d[f'{v}_paid']].payee_eth_address))
# register.csv
r=pd.read_csv(R+'registers/register.csv'); j=r.merge(d,on='payee_eth_address',suffixes=('','_d'))
for n in (1,2,3):
    for k in ('wgnk_v2','gnk_native'):
        print('register.csv',f'option{n}_{k}','max abs diff vs detailed (rounded 6):',(j[f'option{n}_{k}']-j[f'v{n}_{k}'].round(6)).abs().max())
    print('   option gnk - (wgnk_v2+native) max abs:',(r[f'option{n}_gnk']-r[f'option{n}_wgnk_v2']-r[f'option{n}_gnk_native']).abs().max())
    # register.csv includes rows not paid in option n; do they carry amounts?
    np_=j[~j[f'v{n}_paid']]
    print('   rows in register.csv not paid in option',n,':',len(np_),'with wgnk_v2>0:',(np_[f'option{n}_wgnk_v2']>0).sum(),'with gnk>0',(np_[f'option{n}_gnk']>0).sum(), 'sum',np_[f'option{n}_wgnk_v2'].sum())
print('register.csv kind differ:',(j.payee_address_kind.astype(str)!=j.payee_address_kind_d.astype(str)).sum())
