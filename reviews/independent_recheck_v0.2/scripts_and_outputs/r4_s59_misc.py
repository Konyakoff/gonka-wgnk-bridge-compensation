import pandas as pd, json
R='/v/02_work_v0.2/'
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',90)
d=pd.read_csv(R+'registers/register_detailed.csv')
print(d[d.group_size>1][['payee_eth_address','owner_group','all_addresses','category','v1_gnk','v3_gnk','v3_usdt','v3_eth','v1_wgnk_v2','v3_paid','payee_address_kind']].to_string())
x=pd.read_csv('/s/delegations_7702.csv').sort_values('wgnk_v2',ascending=False).head(8); print(x.to_string())
pb=pd.read_csv(R+'model/critique/pending_burns_after_attack.csv')
m=pb.merge(d,left_on='entity',right_on='payee_eth_address')
print('post-attack pending-burn owners in register:',len(m),'paid any:',(m.v1_paid|m.v2_paid|m.v3_paid).sum(),'with v3_wgnk_v2>0:',(m.v3_wgnk_v2>0).sum(),'sum v3_wgnk_v2',m.v3_wgnk_v2.sum(),'native>0',(m.v3_gnk_native>0).sum())
print(m[m.v3_wgnk_v2>0][['entity','honest_wgnk_x','burn_pending_post','v3_wgnk_v2','v3_gnk_native','b0_pending_burn_wgnk']].to_string())
lp=pd.read_csv(R+'model/lp_positions.csv'); s=lp[(lp.state=='snap')&(lp.wgnk>0)]
print(s.groupby(['version','owner']).wgnk.agg(['count','sum']).sort_values('sum',ascending=False).to_string())
j=s.groupby('owner').wgnk.sum().to_frame('lp').join(d.set_index('payee_eth_address')[['lp_wgnk_before','payee_address_kind','v3_wgnk_v2','v3_paid']])
print(j.to_string())
