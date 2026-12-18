from rpc import *
for name,url,m,p in [('mevblocker','https://rpc.mevblocker.io','eth_getBlockByNumber',[hex(26443612),False]),('publicnode','https://ethereum-rpc.publicnode.com','eth_blockNumber',[]),('tenderly-arb','https://arbitrum.gateway.tenderly.co','eth_getBlockByNumber',[hex(525393119),False]),('arb1','https://arb1.arbitrum.io/rpc','eth_blockNumber',[]),('hyper','https://rpc.hyperliquid.xyz/evm','eth_getBlockByNumber',[hex(51614095),False]),('solana','https://api.mainnet-beta.solana.com','getTokenSupply',['69BfE1WXH7vtzg4qbyQuWeaEm2JteuBDAT3SFbXS25pb'])]:
    try:
        r=rpc(url,m,p)
        if isinstance(r,dict) and 'timestamp' in r: print(name,'OK block',int(r['number'],16),'ts',int(r['timestamp'],16),'hash',r['hash'])
        else: print(name,'OK',str(r)[:200])
    except Exception as e: print(name,'FAIL',e)
