# Check D (Arbitrum, HyperEVM, Solana): re-read from public nodes.
import csv, json, gzip, sys
from rpc import *
B4='/v4/02_work_v0.4'
ARB_CALL='https://arbitrum.gateway.tenderly.co'; ARB_LOGS='https://arb1.arbitrum.io/rpc'; HYP='https://rpc.hyperliquid.xyz/evm'; SOL='https://api.mainnet-beta.solana.com'
TS=1795024919
def rd(p): return list(csv.DictReader(open(p)))
BEN=rd(B4+'/registers/contract_beneficiaries.csv'); BR=json.load(gzip.open(B4+'/data/raw/bridges/bridged_wgnk.json.gz'))
res={'pass':0,'fail':0,'noread':0}
def chk(name,got,exp):
    ok=(got==exp); res['pass' if ok else 'fail']+=1
    print(('PASS ' if ok else 'FAIL ')+name,'| chain:',got,'| package:',exp); sys.stdout.flush()
def safe(name,fn):
    try: return fn()
    except Exception as e:
        res['noread']+=1; print('NOT RE-READ '+name,'|',str(e)[:260]); sys.stdout.flush(); return None
def kind(code):
    if code in ('0x','0x0',None,''): return 'key address'
    if code.lower().startswith('0xef0100') and len(code)==2+46: return 'key address with EIP-7702 delegation -> 0x'+code[8:]
    return f'contract ({(len(code)-2)//2} bytes)'
def bal(url,tok,a,block): return toint(call(url,tok,sel('balanceOf(address)')+a32(a),block))
print('=========== ARBITRUM')
A=BR['arbitrum']; AB=A['block_at_snapshot_time']; TOK=A['wrapped_token']; PM=A['uniswap_v4']['pool_manager']; POSM=A['uniswap_v4']['position_manager']; OWN='0x824b8734da970f4746ee10248ee2a7b596881139'
PID=A['uniswap_v4']['pools'][0]['pool_id']
for n in (AB,AB+1):
    b=safe('block',lambda: rpc(ARB_CALL,'eth_getBlockByNumber',[hex(n),False]))
    if b: print('   block',n,'timestamp',int(b['timestamp'],16),'(snapshot',TS,')')
    if b and n==AB: chk('block at snapshot time: ts <= snapshot',int(b['timestamp'],16)<=TS,True)
    if b and n==AB+1: chk('next block is after the snapshot time',int(b['timestamp'],16)>TS,True)
v=safe('totalSupply',lambda: toint(call(ARB_CALL,TOK,sel('totalSupply()'),AB))); chk('wrapped totalSupply',v,int(A['total_supply_units']))
print('   decimals',safe('dec',lambda: toint(call(ARB_CALL,TOK,sel('decimals()'),AB))))
pmb=safe('bal PM',lambda: bal(ARB_CALL,TOK,PM,AB)); chk('balanceOf(PoolManager)',pmb,int(A['uniswap_v4']['token_balance_units']))
ob=safe('bal owner',lambda: bal(ARB_CALL,TOK,OWN,AB)); chk('balanceOf(0x824b…)',ob,3360)
x=safe('bal 0x3e09',lambda: bal(ARB_CALL,TOK,'0x3e0954d9b32f823aff2f66173ffed5f453dedd93',AB)); chk('balanceOf(0x3e0954d9…)',x,1)
pf=safe('protocolFeesAccrued',lambda: toint(call(ARB_CALL,PM,sel('protocolFeesAccrued(address)')+a32(TOK),AB))); chk('protocolFeesAccrued(token)',pf,int(A['uniswap_v4']['protocol_fees_accrued_units']))
ow=safe('ownerOf',lambda: toaddr(words(call(ARB_CALL,POSM,sel('ownerOf(uint256)')+u32(205821),AB))[0])); chk('ownerOf(205821)',ow,OWN)
if None not in (pmb,pf,ob):
    wb=[b for b in BEN if b['beneficiary_eth_address']==OWN][0]
    chk('PoolManager balance - protocol fees + direct = numerator',pmb-pf+ob,int(wb['share_numerator']))
# position liquidity and pool liquidity through extsload? use StateView-free approach: getPoolAndPositionInfo / getPositionLiquidity on PositionManager
pl=safe('getPositionLiquidity',lambda: toint(call(ARB_CALL,POSM,sel('getPositionLiquidity(uint256)')+u32(205821),AB)))
print('   getPositionLiquidity(205821):',pl,'| package liquidity',A['uniswap_v4']['pools'][0]['positions'][0]['liquidity'])
# pool total liquidity: PoolManager.extsload(slot) ; pools mapping slot 6, liquidity at +3
slot=keccak(bytes.fromhex(PID[2:])+ (6).to_bytes(32,'big'))
liq=safe('extsload liquidity',lambda: toint(call(ARB_CALL,PM,sel('extsload(bytes32)')+u32(int.from_bytes(slot,'big')+3),AB)))
print('   pool active liquidity (extsload, slot pools[id]+3):',liq)
if liq is not None and pl is not None: chk('active liquidity of the pool == liquidity of position 205821 (full-range position => no other in-range liquidity)',liq,pl)
print('   kind of 0x824b… on Arbitrum at block:',safe('code',lambda: kind(rpc(ARB_CALL,'eth_getCode',[OWN,hex(AB)]))),'| now:',safe('code',lambda: kind(rpc(ARB_CALL,'eth_getCode',[OWN,'latest']))))
print('   kind of PoolManager on Arbitrum:',safe('code',lambda: kind(rpc(ARB_CALL,'eth_getCode',[PM,hex(AB)]))[:20]))
# logs
first=A['token_first_block']
def logs(url,addr,topics,frm,to,step):
    out=[]; b=frm
    while b<=to:
        e=min(b+step-1,to)
        r=rpc(url,'eth_getLogs',[{'address':addr,'topics':topics,'fromBlock':hex(b),'toBlock':hex(e)}],pause=0.8)
        out+=r; b=e+1
    return out
T_ML=topic('ModifyLiquidity(bytes32,address,int24,int24,int256,bytes32)'); T_INIT=topic('Initialize(bytes32,address,address,uint24,int24,address,uint160,int24)'); T_TR=topic('Transfer(address,address,uint256)')
print('   topic0 ModifyLiquidity',T_ML)
def trylogs(name,addr,topics,frm,to):
    for step in (to-frm+1,5_000_000,1_000_000,100_000):
        try:
            r=logs(ARB_LOGS,addr,topics,frm,to,step); print(f'   {name}: {len(r)} logs, blocks {frm}..{to}, step {step}'); return r
        except Exception as e:
            print(f'   {name}: step {step} refused: {str(e)[:160]}')
            if step==100_000: res['noread']+=1; print('NOT RE-READ '+name); return None
ml=trylogs('ModifyLiquidity of the pool id',PM,[T_ML,PID],first,AB)
if ml is not None:
    for l in ml:
        w=words(l['data']); 
        def s(x,bits=256):
            v=int(x,16); return v-(1<<256) if v>>255 else v
        print('      block',int(l['blockNumber'],16),'tx',l['transactionHash'],'sender',toaddr(l['topics'][2]),'ticks',s(w[0]),s(w[1]),'liquidityDelta',s(w[2]),'salt',int(w[3],16))
    chk('ModifyLiquidity events of the pool up to the snapshot block',len(ml),1)
    if ml:
        w=words(ml[0]['data']); chk('the only position: sender = PositionManager, salt = NFT 205821',(toaddr(ml[0]['topics'][2]),int(w[3],16)),(POSM,205821))
for nm,tp in (('Initialize with token as currency1',[T_INIT,None,None,'0x'+a32(TOK)]),('Initialize with token as currency0',[T_INIT,None,'0x'+a32(TOK)])):
    il=trylogs(nm,PM,tp,first,AB)
    if il is not None:
        for l in il: print('      block',int(l['blockNumber'],16),'pool id',l['topics'][1],'currency0',toaddr(l['topics'][2]),'currency1',toaddr(l['topics'][3]))
        if 'currency1' in nm: chk('pools initialised with the token as currency1',[l['topics'][1] for l in il],[PID])
        else: chk('pools initialised with the token as currency0',len(il),0)
tl=trylogs('Transfer logs of the wrapped token',TOK,[T_TR],first,AB)
if tl is not None:
    h={}
    for l in tl:
        f=toaddr(l['topics'][1]); t=toaddr(l['topics'][2]); v=int(l['data'],16); h[f]=h.get(f,0)-v; h[t]=h.get(t,0)+v
    h={a:v for a,v in h.items() if v and a!='0x'+'0'*40}
    chk('number of Transfer events',len(tl),A['transfer_events']); chk('holders rebuilt from Transfer logs',h,{x['address']:int(x['units']) for x in A['holders']})
# after-snapshot: any other pool/position? (information only)
print('=========== HYPEREVM')
H=BR['hyperevm']; HB=H['block_at_snapshot_time']; HT=H['wrapped_token']
for n in (HB,HB+1):
    b=safe('block',lambda: rpc(HYP,'eth_getBlockByNumber',[hex(n),False]))
    if b: print('   block',n,'timestamp',int(b['timestamp'],16))
    if b and n==HB: chk('block at snapshot time: ts <= snapshot',int(b['timestamp'],16)<=TS,True)
    if b and n==HB+1: chk('next block is after the snapshot time',int(b['timestamp'],16)>TS,True)
v=safe('totalSupply hyper',lambda: toint(call(HYP,HT,sel('totalSupply()'),HB))); 
if v is not None: chk('wrapped totalSupply at block',v,int(H['total_supply_units']))
tot=0; allok=True
for x in H['holders']:
    a=x['address']; isb=any(b['beneficiary_eth_address']==a for b in BEN if b['contract_eth_address']==H['gate'])
    v=safe('balanceOf hyper '+a,lambda: bal(HYP,HT,a,HB))
    if v is not None: chk(f'balanceOf {a} ({"beneficiary" if isb else "gate" if a==H["gate"] else "other holder"})',v,int(x['units'])); tot+=v
    k=safe('code hyper '+a,lambda: kind(rpc(HYP,'eth_getCode',[a,hex(HB)]))); kn=safe('code hyper now '+a,lambda: kind(rpc(HYP,'eth_getCode',[a,'latest'])))
    if k is not None:
        okk=k.split(' (')[0].split(' ->')[0]
        chk(f'   kind on HyperEVM at block {a}',okk,x['kind_on_hyperevm']); print('      now:',kn)
print('   sum of balances read:',tot)
print('   now: totalSupply',safe('ts now',lambda: toint(call(HYP,HT,sel('totalSupply()'),'latest'))))
print('=========== SOLANA')
MINT=BR['solana']['wrapped_mint']
s=safe('getTokenSupply',lambda: rpc(SOL,'getTokenSupply',[MINT]))
if s: chk('mint supply (now)',(s['value']['amount'],s['value']['decimals']),(BR['solana']['supply_units_now'],BR['solana']['decimals']))
la=safe('getTokenLargestAccounts',lambda: rpc(SOL,'getTokenLargestAccounts',[MINT]))
if la:
    got={x['address']:x['amount'] for x in la['value']}
    print('   largest accounts now:',got)
    chk('token accounts and amounts (now)',{k:v for k,v in got.items() if v!='0'},{x['token_account']:x['units_now'] for x in BR['solana']['accounts'] if x['units_now']!='0'})
    for acc in got:
        info=safe('getAccountInfo',lambda: rpc(SOL,'getAccountInfo',[acc,{'encoding':'jsonParsed'}]))
        if info and info['value']:
            p=info['value']['data']['parsed']['info']; own=p['owner']
            oi=safe('owner info',lambda: rpc(SOL,'getAccountInfo',[own,{'encoding':'base64'}]))
            print('     ',acc,'owner',own,'amount',p['tokenAmount']['amount'],'owner program',oi['value']['owner'] if oi and oi['value'] else None)
        sg=safe('signatures',lambda: rpc(SOL,'getSignaturesForAddress',[acc,{'limit':20}]))
        if sg is not None:
            after=[x for x in sg if (x.get('blockTime') or 0)>TS]
            print('        transactions read',len(sg),'last time',max((x.get('blockTime') or 0) for x in sg) if sg else None,'after the snapshot time:',len(after))
print('RESULT other networks:',res)
