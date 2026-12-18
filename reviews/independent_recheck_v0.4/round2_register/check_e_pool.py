# Check E (pool): are share units of DEPOSIT_L and BORROW_L comparable? assets vs shares in the pool's own books at the snapshot.
from rpc import *
from fractions import Fraction as F
HIST='https://rpc.mevblocker.io'; SNAP=26443612; POOL='0xd0162a989355b507f696feec3b835f073fe092d3'
names=['DEPOSIT_L','DEPOSIT_X','DEPOSIT_Y','BORROW_L','BORROW_X','BORROW_Y']
for wi in (0,1):
    try:
        w=words(call(HIST,POOL,sel('totalAssetsAndShares(bool)')+u32(wi),SNAP)); v=[int(x,16) for x in w]
        A=v[:6]; S=v[6:12]
        print('totalAssetsAndShares(withInterest=%d) at the snapshot:'%wi); 
        for i,n in enumerate(names): print('   %-10s assets %d shares %d'%(n,A[i],S[i]))
        dl=F(A[0],S[0]); bl=F(A[3],S[3])
        print('   assets per share: DEPOSIT_L %.9f  BORROW_L %.9f'%(float(dl),float(bl)))
        sh={'0x57fb':74557932898,'0x74eb':21036079,'factory':1000}; debt={'0x57fb':40019998639}
        net={k:sh[k]*dl-debt.get(k,0)*bl for k in sh}; tot=sum(net.values())
        U=2892400789834
        print('   net position in ASSETS (liquidity units):',{k:float(v) for k,v in net.items()},'sum',float(tot))
        for k in net: print('     %s share by assets %.9f%% -> %.9f WGNK | by share units (package) %.9f%% -> %.9f WGNK'%(k,float(net[k]/tot*100),float(net[k]/tot*U/10**9),float(F(sh[k]-debt.get(k,0),34558971338)*100),float(F(sh[k]-debt.get(k,0),34558971338)*U/10**9)))
    except Exception as e: print('NOT RE-READ totalAssetsAndShares(%d):'%wi,str(e)[:200])
