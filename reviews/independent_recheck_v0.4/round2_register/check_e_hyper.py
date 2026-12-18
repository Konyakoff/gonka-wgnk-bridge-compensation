# Check E: what are the contract-holders of wrapped WGNK on HyperEVM that were NOT looked through (compare with the Arbitrum PoolManager, which was)
from rpc import *
HYP='https://rpc.hyperliquid.xyz/evm'; B=51614095; TOK='0xdca43b4fe8331a5cdb10a8e8a98649f6ba7de4ea'
def t(to,sig,blk=B):
    try:
        r=call(HYP,to,sel(sig),blk); return r if len(r)<=66 else r[:66]+'…'
    except Exception as e: return 'revert/err'
for a in ('0x6d7a3177f3500bea64914642a49d0b5c0a7dae6d','0x6ca6b2c4eaebdc41bfa7e1c03af9af84f6f66050','0x5dc93e34e5d172911c4ad5ba4f117a15bbbfc06a','0x8f10b468b06c6fd214b65f87778827f7d113f996'):
    print(a)
    for sig in ('token0()','token1()','liquidity()','factory()','fee()','getReserves()','totalSupply()','owner()','symbol()'):
        r=t(a,sig)
        if r!='revert/err' and r!='0x': print('    ',sig,'->',r)
    try:
        adm=rpc(HYP,'eth_getStorageAt',[a,'0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103',hex(B)]); imp=rpc(HYP,'eth_getStorageAt',[a,'0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc',hex(B)])
        print('     eip1967 admin',adm[-40:],'impl',imp[-40:])
    except Exception as e: print('     storage not read',str(e)[:100])
