import pandas as pd
R='/v/02_work_v0.2/'
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',70)
tr=pd.read_parquet(R+'data/raw/eth/wgnk_transfers.parquet')
d=pd.read_csv(R+'registers/register_detailed.csv').set_index('payee_eth_address')
a='0xa1e16bc461142117207382f02f365407722bfca7'
print(tr[(tr.from_addr==a)|(tr.to_addr==a)][['block_number','time','tx_hash','from_addr','to_addr','value_wgnk']].to_string())
for x in [a,'0xa4a80480bb0bd578d92a13111bd8b46c99a17f7a','0x3ee18b2214aff97000d974cf647e7c347e8fa585','0x0faeb60e1b406c2f84454f169a2512a5792e1aa8','0xd0162a989355b507f696feec3b835f073fe092d3']:
    r=d.loc[x]; print(x,{k:r[k] for k in ['category','b0_wallet_wgnk','honest_wgnk','net_a_usd','net_b_usd','v1_gnk','v1_usdt','v1_eth','v2_usdt','v3_gnk','v3_usdt','v3_eth','v1_paid','v3_paid','payee_address_kind','gonka_address_status']})
b='0x3ee18b2214aff97000d974cf647e7c347e8fa585'
x=tr[((tr.from_addr==b)|(tr.to_addr==b))&(tr.block_number>26443000)][['block_number','tx_hash','from_addr','to_addr','value_wgnk']]; print(x.to_string())
td=pd.read_csv(R+'model/tx_deltas_windows.csv'); print(td[td.address==b][['tx_hash','block','d_wgnk','d_usd','tokens','tx_from','tx_to','win']].to_string())
