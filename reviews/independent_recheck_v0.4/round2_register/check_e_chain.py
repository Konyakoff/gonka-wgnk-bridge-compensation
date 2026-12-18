# Check E: on-chain facts behind the decisions that I question (Mimic tasks, operators, money rows).
import sys
from rpc import *
HIST='https://rpc.mevblocker.io'; NOW='https://ethereum-rpc.publicnode.com'; SNAP=26443612
WGNK='0x972a7a92d92796a98801a8818bcf91f1648f2f68'; USDT='0xdac17f958d2ee523a2206206994597c13d831ec7'; WETH='0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2'
def safe(name,fn):
    try: return fn()
    except Exception as e: print('NOT RE-READ',name,str(e)[:200]); return None
def bal(t,a,b,url=HIST): return toint(call(url,t,sel('balanceOf(address)')+a32(a),b))
print('--- Mimic Depositor clones')
for T in ('0xcd654003e2fb3d5c517329cf8dc84ccd78d0b2c7','0x6378457208561584c2e4d5b2dd90a4b0c20043ff'):
    print(T)
    for blk,url,tag in ((SNAP,HIST,'snapshot'),('latest',NOW,'now')):
        sv=safe('smartVault',lambda: toaddr(words(call(url,T,sel('smartVault()'),blk))[0]))
        d=safe('defaultTokenThreshold',lambda: words(call(url,T,sel('defaultTokenThreshold()'),blk)))
        g=safe('getTokenThreshold',lambda: words(call(url,T,sel('getTokenThreshold(address)')+a32(WGNK),blk)))
        al=safe('isTokenAllowed',lambda: toint(call(url,T,sel('isTokenAllowed(address)')+a32(WGNK),blk)))
        at=safe('tokensAcceptanceType',lambda: toint(call(url,T,sel('tokensAcceptanceType()'),blk)))
        b=safe('bal',lambda: bal(WGNK,T,blk,url))
        print(f'   {tag}: smartVault {sv} | defaultTokenThreshold token {toaddr(d[0]) if d else None} min {int(d[1],16) if d else None} max {int(d[2],16) if d else None} | threshold for WGNK: token {toaddr(g[0]) if g else None} min {int(g[1],16) if g else None} | tokensAcceptanceType {at} (0=deny list,1=allow list) isTokenAllowed(old WGNK) {al} | old-WGNK balance {b}')
    if T.startswith('0xcd'):
        sv=toaddr(words(call(HIST,T,sel('smartVault()'),SNAP))[0])
        po=safe('priceOracle',lambda: toaddr(words(call(NOW,sv,sel('priceOracle()'),'latest'))[0])); print('   smart vault priceOracle now:',po)
        dai='0x6b175474e89094c44da98b954eedeac495271d0f'
        for q in (dai,):
            r=safe('oracle getPrice(WGNK,DAI) [on-chain feed]',lambda: toint(call(NOW,po,sel('getPrice(address,address)')+a32(WGNK)+a32(q),'latest')))
            print('   oracle on-chain price for old WGNK in DAI:',r)
print('--- FeeCollector 0x90cbe4…: operator; FulfillHelper: guardian; TokenJar: releaser/owner')
for name,to,sig in (('FeeCollector operator()','0x90cbe4bdd538d6e9b379bff5fe72c3d67a521de5','operator()'),('FulfillHelper guardian()','0x3e07be15370d8b12d80a159a7ef14b9e51869497','guardian()'),('TokenJar releaser()','0xfee5fee50000062bd986e86502c5acdf989067a0','releaser()'),('TokenJar owner()','0xfee5fee50000062bd986e86502c5acdf989067a0','owner()')):
    a=safe(name,lambda: toaddr(words(call(HIST,to,sel(sig),SNAP))[0])); b=safe(name,lambda: toaddr(words(call(NOW,to,sel(sig),'latest'))[0]))
    code=safe('code',lambda: rpc(NOW,'eth_getCode',[a,'latest'])) if a else None
    print(f'   {name}: snapshot {a} now {b} | code bytes of that address now: {(len(code)-2)//2 if code else None}')
print('--- money row 0x0faeb60e…: USDT transfers out of 0xad2eae16… in blocks 26448853-26449208')
T_TR=topic('Transfer(address,address,uint256)')
PAY='0xad2eae16157002a97e11b4201d111e6cd4c977ca'; C='0x0faeb60e1b406c2f84454f169a2512a5792e1aa8'
lg=safe('USDT logs',lambda: rpc(HIST,'eth_getLogs',[{'address':USDT,'topics':[T_TR,'0x'+a32(PAY)],'fromBlock':hex(26448853),'toBlock':hex(26449208)}]))
if lg is not None:
    txs={}; 
    for l in lg: txs.setdefault(l['transactionHash'],[]).append((toaddr(l['topics'][2]),int(l['data'],16)))
    tot=sum(v for x in txs.values() for _,v in x)
    print('   USDT Transfer events from 0xad2eae16…:',len(lg),'in',len(txs),'transactions, total',tot/1e6,'USDT; recipients:',sorted({r for x in txs.values() for r,_ in x}))
    # WGNK received by 0x0faeb60e in the same txs
    wl=safe('WGNK logs',lambda: rpc(HIST,'eth_getLogs',[{'address':WGNK,'topics':[T_TR,None,'0x'+a32(C)],'fromBlock':hex(26448853),'toBlock':hex(26449208)}]))
    if wl is not None:
        wt={l['transactionHash'] for l in wl}
        print('   WGNK transfers into 0x0faeb60e… in the same blocks:',len(wl),'in',len(wt),'transactions; purchases whose USDT came from 0xad2eae16…:',len(wt&set(txs)),'; purchases without a USDT transfer from it:',len(wt-set(txs)))
        ul=safe('USDT from C',lambda: rpc(HIST,'eth_getLogs',[{'address':USDT,'topics':[T_TR,'0x'+a32(C)],'fromBlock':hex(26448853),'toBlock':hex(26449208)}]))
        print('   USDT transfers out of 0x0faeb60e… itself in these blocks:',None if ul is None else len(ul))
        snd=set()
        for h in sorted(wt)[:30]:
            t=safe('tx',lambda: rpc(HIST,'eth_getTransactionByHash',[h],pause=0.4))
            if t: snd.add(t['from'])
        print('   senders of the purchase transactions:',len(snd))
print('   owner() of 0x0faeb60e… and 0xad2eae16…:',[safe('owner',lambda: toaddr(words(call(HIST,x,sel('owner()'),SNAP))[0])) for x in (C,PAY)])
print('--- money row 0xead01808…: WETH legs at blocks 26443958 and 26443964')
K='0xa45a2e929c6d07419ac2b52fa656528f132fe613'; RB='0xead01808c8b8271f0a150cafee9a9e65dc79d4f1'
o=safe('WETH out of key',lambda: rpc(HIST,'eth_getLogs',[{'address':WETH,'topics':[T_TR,'0x'+a32(K)],'fromBlock':hex(26443950),'toBlock':hex(26443970)}]))
i=safe('WETH into key',lambda: rpc(HIST,'eth_getLogs',[{'address':WETH,'topics':[T_TR,None,'0x'+a32(K)],'fromBlock':hex(26443950),'toBlock':hex(26443970)}]))
if o is not None and i is not None:
    so=sum(int(l['data'],16) for l in o); si=sum(int(l['data'],16) for l in i)
    print('   WETH out of 0xa45a2e92…:',[(int(l['blockNumber'],16),int(l['data'],16)/1e18,l['transactionHash'][:12]) for l in o],'| WETH back:',[(int(l['blockNumber'],16),int(l['data'],16)/1e18,l['transactionHash'][:12]) for l in i],'| net loss',(so-si)/1e18,'ETH (register: 0.001570444)')
    for l in o+i:
        t=safe('tx',lambda: rpc(HIST,'eth_getTransactionByHash',[l['transactionHash']])); 
        if t: print('     tx',l['transactionHash'][:12],'from',t['from'],'to',t['to'])
print('   owner() of 0xead01808…:',safe('owner',lambda: toaddr(words(call(HIST,RB,sel('owner()'),SNAP))[0])))
