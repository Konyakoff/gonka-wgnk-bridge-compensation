import pandas as pd, json, gzip
R='/v/02_work_v0.2/'
pd.set_option('display.width',280); pd.set_option('display.max_columns',50); pd.set_option('display.max_colwidth',70)
g=json.loads(gzip.decompress(open(R+'data/raw/gonka/gonka.json.gz','rb').read()))
bt=pd.DataFrame(g['bridge_transactions'])
w=bt[bt.contractAddress.str.lower()=='0x972a7a92d92796a98801a8818bcf91f1648f2f68'].copy()
w['block']=w.blockNumber.astype(int)
print(w.drop(columns=['validators','receiptsRoot']).sort_values('block').tail(12))
p=w[w.status=='BRIDGE_PENDING'].sort_values('block')
print(p.drop(columns=['validators','receiptsRoot']).to_string())
tb=json.loads(gzip.decompress(open(R+'data/raw/eth/twins_bridge_check.json.gz','rb').read()))
print(tb[:3]); 
be=pd.read_parquet(R+'data/raw/db/bridge_events.parquet')
b=be[be.kind=='burn']
print(b[b.block_number>=26443000].to_string())
print(b[b.link_status!='failed'].to_string())
print((b.origin_eoa!=b.from_addr).sum())
det=pd.read_csv(R+'registers/register_detailed.csv')
print(det.group_size.value_counts())
print(det[det.b0_pending_burn_wgnk>0][['payee_eth_address','all_addresses','gonka_address','category','b0_wallet_wgnk','b0_pending_burn_wgnk','lp_wgnk_before','honest_wgnk','v1_gnk','v2_gnk','v3_gnk','v1_gnk_native','v1_wgnk_v2','gnk_native_gonka_address','v1_paid','v3_paid']].to_string())
print(det[det.group_size>1][['payee_eth_address','all_addresses','b0_wallet_wgnk','lp_wgnk_before']].to_string())
lp=pd.read_csv(R+'model/lp_positions.csv'); print(lp.state.value_counts()); print(lp[lp.state=='snap'].wgnk.sum(), (lp.owner!=lp.entity).sum()); print(lp[(lp.owner!=lp.entity)].to_string())
