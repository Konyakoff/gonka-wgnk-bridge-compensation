import pandas as pd, json
R='/v/02_work_v0.2/'
tr=pd.read_parquet(R+'data/raw/eth/wgnk_transfers.parquet')
d=pd.read_csv(R+'registers/register_detailed.csv').set_index('payee_eth_address')
code=json.load(open('/s/rpc_code.json'))['publicnode']['code']
def k(a):
    if a in code:
        c=code[a]; return 'payee:'+('key' if c=='0x' else '7702' if c.startswith('0xef0100') else 'contract')
    return 'row' if a in d.index else 'not-in-register'
for a in ['0xd0162a989355b507f696feec3b835f073fe092d3','0x0faeb60e1b406c2f84454f169a2512a5792e1aa8','0xa1e16bc461142117207382f02f365407722bfca7','0xcd654003e2fb3d5c517329cf8dc84ccd78d0b2c7','0x90cbe4bdd538d6e9b379bff5fe72c3d67a521de5','0x8f0382db29d2467bb565c15138ae07ff1730eda8','0x3e07be15370d8b12d80a159a7ef14b9e51869497','0x12a5c9eeca7424afccecd84ea030cb371a604892','0x43de2d77bf8027e25dbd179b491e8d64f38398aa','0xfee5fee50000062bd986e86502c5acdf989067a0','0x4ff1d40fb7b56665bf95d8d8e3a5320de46709a1','0x6378457208561584c2e4d5b2dd90a4b0c20043ff','0x3ee18b2214aff97000d974cf647e7c347e8fa585','0xe6b738da243e8fa2a0ed5915645789add5de5152']:
    i=tr[tr.to_addr==a]; o=tr[tr.from_addr==a]
    print('==',a,d.loc[a,'payee_address_kind'],'cat',d.loc[a,'category'],'snap',d.loc[a,'b0_wallet_wgnk'])
    print('  IN from:',[(x,round(v,3),k(x)) for x,v in i.groupby('from_addr').value_wgnk.sum().sort_values(ascending=False).head(5).items()])
    print('  OUT to:',[(x,round(v,3),k(x)) for x,v in o.groupby('to_addr').value_wgnk.sum().sort_values(ascending=False).head(5).items()])
    txs=tr[tr.tx_hash.isin(set(i.tx_hash)|set(o.tx_hash))]
    print('  blocks in:',i.block_number.min() if len(i) else None,'-',i.block_number.max() if len(i) else None,'| sample tx',list(i.tx_hash.head(2)),list(o.tx_hash.head(1)))
