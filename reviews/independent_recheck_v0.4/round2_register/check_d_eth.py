# Check D (Ethereum): re-read the facts from public nodes. Sequential, with pauses.
import csv, json, gzip, sys
from rpc import *
B4='/v4/02_work_v0.4'
HIST='https://rpc.mevblocker.io'; NOW='https://ethereum-rpc.publicnode.com'
SNAP=26443612; WGNK='0x972a7a92d92796a98801a8818bcf91f1648f2f68'
def rd(p): return list(csv.DictReader(open(p)))
N={r['payee_eth_address']:r for r in rd(B4+'/registers/contract_payee_notes.csv')}
CP={r['payee_eth_address']:r for r in rd(B4+'/model/critique/contract_payees.csv')}
BEN=rd(B4+'/registers/contract_beneficiaries.csv')
EV=json.load(gzip.open(B4+'/data/raw/eth/contract_evidence.json.gz')); BR=json.load(gzip.open(B4+'/data/raw/bridges/bridged_wgnk.json.gz'))
res={'pass':0,'fail':0,'noread':0}
def chk(name,got,exp):
    ok=(got==exp); res['pass' if ok else 'fail']+=1
    print(('PASS ' if ok else 'FAIL ')+name,'| chain:',got,'| package:',exp); sys.stdout.flush()
def safe(name,fn):
    try: return fn()
    except Exception as e:
        res['noread']+=1; print('NOT RE-READ '+name,'|',str(e)[:200]); sys.stdout.flush(); return None
def bal(tok,a,block=SNAP,url=HIST): return toint(call(url,tok,sel('balanceOf(address)')+a32(a),block))
def supply(tok,block=SNAP,url=HIST): return toint(call(url,tok,sel('totalSupply()'),block))
b=rpc(HIST,'eth_getBlockByNumber',[hex(SNAP),False]); print('snapshot block',SNAP,'timestamp',int(b['timestamp'],16),'hash',b['hash'])
chk('snapshot time',int(b['timestamp'],16),1795024919)
print('decimals',toint(call(HIST,WGNK,sel('decimals()'),SNAP)))
print('--- WGNK balances at the snapshot vs pre-rule amount of the row (v1_wgnk_v2)')
third={'0x74eb970cb623634168904a92ca4c54d2d25a6e64','0x45a6e007c874ffc6321d6fb90eac272dd6864bfa','0xad2eae16157002a97e11b4201d111e6cd4c977ca'}
from fractions import Fraction as F
n26=0
for a in N:
    if a in third: continue
    n26+=1
    v=safe('balance '+a,lambda: bal(WGNK,a))
    if v is None: continue
    exp=int(F(CP[a]['v1_wgnk_v2'])*10**9)
    if N[a]['decision']=='pay_contract' or CP[a]['v1_wgnk_v2']!='0.0': chk(f'WGNK balance {a} ({N[a]["decision"]})',v,exp)
    else: chk(f'WGNK balance {a} ({N[a]["decision"]}, money row)',v,0)
print('contracts read:',n26)
for a in third:
    v=safe('balance '+a,lambda: bal(WGNK,a)); print('   (beneficiary-contract) WGNK balance at snapshot',a,v)
print('--- Wormhole')
WH='0x3ee18b2214aff97000d974cf647e7c347e8fa585'
v=safe('outstandingBridged',lambda: toint(call(HIST,WH,sel('outstandingBridged(address)')+a32(WGNK),SNAP)))
if v is not None: chk('outstandingBridged(WGNK)',v,int(BR['ethereum']['wormhole']['outstandingBridged_8_decimals']))
print('--- deBridge')
GATE='0x43de2d77bf8027e25dbd179b491e8d64f38398aa'
did='0x'+keccak((1).to_bytes(32,'big')+bytes.fromhex(WGNK[2:])).hex()
chk('debridgeId = keccak(chainId 1, token)',did,BR['ethereum']['debridge']['debridge_id'])
r=safe('getDebridge',lambda: words(call(HIST,GATE,sel('getDebridge(bytes32)')+did[2:],SNAP)))
if r:
    print('   getDebridge words:',[int(w,16) if i!=4 else toaddr(w) for i,w in enumerate(r)])
    chk('getDebridge.balance',int(r[2],16),int(BR['ethereum']['debridge']['locked_balance_units']))
    chk('getDebridge.tokenAddress',toaddr(r[4]),WGNK); print('   chainId',int(r[0],16),'lockedInStrategies',int(r[3],16),'exist',int(r[6],16))
r=safe('getDebridgeFeeInfo',lambda: words(call(HIST,GATE,sel('getDebridgeFeeInfo(bytes32)')+did[2:],SNAP)))
if r:
    print('   getDebridgeFeeInfo words:',[int(w,16) for w in r])
    chk('getDebridgeFeeInfo.collectedFees',int(r[0],16),int(BR['ethereum']['debridge']['collected_fees_units'])); chk('getDebridgeFeeInfo.withdrawnFees',int(r[1],16),int(BR['ethereum']['debridge']['withdrawn_fees_units']))
print('--- Ammalgam pool')
POOL='0xd0162a989355b507f696feec3b835f073fe092d3'; st=EV['share_tokens'][POOL]
toks=[]
for i in range(6):
    t=safe(f'tokens({i})',lambda: toaddr(words(call(HIST,POOL,sel('tokens(uint256)')+u32(i),SNAP))[0])); toks.append(t)
print('   tokens(0..5):',toks)
chk('tokens(0) = share token',toks[0],st['token']); chk('tokens(3) = debt token',toks[3],st['debt_token']['token'])
sup=[safe(f'supply token {i}',lambda: supply(t)) if t else None for i,t in enumerate(toks)]
print('   totalSupply of the six accounting tokens:',sup)
chk('share token supply',sup[0],int(st['total_supply_at_snapshot'])); chk('debt token supply',sup[3],int(st['debt_token']['total_supply_at_snapshot']))
chk('other four tokens: zero supply',[sup[i] for i in (1,2,4,5)],[0,0,0,0])
hold=sorted(set(st['holders_at_snapshot'])|set(st['debt_token']['holders_at_snapshot']))
net={}
for h in hold:
    s=safe('share bal',lambda: bal(toks[0],h)); d=safe('debt bal',lambda: bal(toks[3],h))
    chk(f'share balance {h}',s,int(st['holders_at_snapshot'].get(h,0))); chk(f'debt balance {h}',d,int(st['debt_token']['holders_at_snapshot'].get(h,0)))
    net[h]=(s or 0)-(d or 0)
    for i in (1,2,4,5):
        x=safe('other',lambda: bal(toks[i],h))
        if x: print('   NON-ZERO other accounting token',i,h,x)
print('   net positions:',net,'sum',sum(net.values()))
for bn in BEN:
    if bn['contract_eth_address']==POOL: chk('pool share '+bn['beneficiary_eth_address'],(net.get(bn['beneficiary_eth_address']),sum(net.values())),(int(bn['share_numerator']),int(bn['share_denominator'])))
r=safe('getReserves',lambda: words(call(HIST,POOL,sel('getReserves()'),SNAP)))
if r: print('   getReserves:',[int(w,16) for w in r[:3]],'| WGNK balance of the pool',bal(WGNK,POOL))
print('--- GonkaMarketV2')
MK='0xa1e16bc461142117207382f02f365407722bfca7'; m=EV['ledgers']['market_offers']
cnt=safe('count',lambda: toint(call(HIST,MK,sel('count()'),SNAP))); chk('market count()',cnt,m['count'])
esc=0
for i in range(0,(cnt or 4)+2):
    r=safe(f'offers({i})',lambda: call(HIST,MK,sel('offers(uint256)')+u32(i),SNAP))
    if r is None: continue
    w=words(r); print(f'   offers({i}) raw words:',[toaddr(x) if int(x,16)>10**30 else int(x,16) for x in w])
    if str(i) in m['offers']:
        o=m['offers'][str(i)]
        vals=[int(x,16) for x in w]; addrs=[toaddr(x) for x in w]
        chk(f'offers({i}) maker present',o['maker'] in addrs,True); chk(f'offers({i}) escrow present',int(o['escrow']) in vals,True)
        if o['sells']: esc+=int(o['escrow'])
chk('escrow of sell offers = WGNK balance',esc,bal(WGNK,MK))
print('--- AugustusFeeVault')
FV='0x00700052c0608f670705380a4900e0a8080010cc'; fv=EV['ledgers']['fee_vault_accounts']
tot=0
for a,u in fv['accounts'].items():
    v=safe('getBalance',lambda: toint(call(HIST,FV,sel('getBalance(address,address)')+a32(WGNK)+a32(a),SNAP))); chk(f'getBalance(WGNK,{a})',v,int(u)); tot+=v or 0
af=safe('allocatedFees',lambda: toint(call(HIST,FV,sel('allocatedFees(address)')+a32(WGNK),SNAP))); chk('allocatedFees(WGNK)',af,int(fv['allocatedFees']))
chk('sum of the two accounts = allocatedFees = balance',(tot,af),(bal(WGNK,FV),bal(WGNK,FV)))
print('--- kind of every beneficiary address NOW on Ethereum (publicnode) and at the snapshot (mevblocker)')
def kind(code):
    if code in ('0x','0x0',None,''): return 'key address'
    if code.lower().startswith('0xef0100') and len(code)==2+46: return 'key address with EIP-7702 delegation -> 0x'+code[8:]
    return f'contract ({(len(code)-2)//2} bytes)'
R={r['payee_eth_address']:r for r in rd(B4+'/registers/register_detailed.csv')}
for a in sorted({b['beneficiary_eth_address'] for b in BEN}):
    kn=safe('code now',lambda: kind(rpc(NOW,'eth_getCode',[a,'latest']))); ks=safe('code snap',lambda: kind(rpc(HIST,'eth_getCode',[a,hex(SNAP)])))
    nn=safe('nonce',lambda: toint(rpc(NOW,'eth_getTransactionCount',[a,'latest'])))
    regk=R[a]['payee_address_kind'] if a in R else None
    exp_now=EV['beneficiaries'][a]['code_bytes_now']
    okk=(kn or '').split(' ->')[0].split(' (')[0]
    cons = (regk=='' ) or (regk or '').startswith(okk) or (okk=='contract' and (regk or '').startswith('contract'))
    res['pass' if cons else 'fail']+=1
    print(('PASS ' if cons else 'FAIL ')+f'kind {a} | now: {kn} | at snapshot: {ks} | nonce now {nn} | register: "{regk}" | raw code bytes now {exp_now}')
print('RESULT eth:',res)
