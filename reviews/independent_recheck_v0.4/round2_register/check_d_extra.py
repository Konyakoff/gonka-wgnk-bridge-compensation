# Check D extras: Uniswap v4 position entitlement from pool state; nonces on own networks; Solana accounts (retry).
import json, gzip, sys, time
from rpc import *
BR=json.load(gzip.open('/v4/02_work_v0.4/data/raw/bridges/bridged_wgnk.json.gz'))
ARB='https://arbitrum.gateway.tenderly.co'; HYP='https://rpc.hyperliquid.xyz/evm'; SOL='https://api.mainnet-beta.solana.com'; TS=1795024919
A=BR['arbitrum']; AB=A['block_at_snapshot_time']; PM=A['uniswap_v4']['pool_manager']; PID=A['uniswap_v4']['pools'][0]['pool_id']
base=int.from_bytes(keccak(bytes.fromhex(PID[2:])+(6).to_bytes(32,'big')),'big')
def ext(i): return toint(call(ARB,PM,sel('extsload(bytes32)')+u32(base+i),AB))
try:
    slot0=ext(0); fg0=ext(1); fg1=ext(2); L=ext(3)
    sqrtP=slot0&((1<<160)-1)
    amt1=L*sqrtP>>96; fees1=fg1*L>>128
    pmb=int(A['uniswap_v4']['token_balance_units']); pf=int(A['uniswap_v4']['protocol_fees_accrued_units'])
    print('Arbitrum v4 pool state at block: sqrtPriceX96',sqrtP,'liquidity',L,'feeGrowthGlobal1X128',fg1)
    print('  position principal in wrapped WGNK (L*sqrtP/2^96):',amt1,'| LP fees owed (fg1*L/2^128):',fees1,'| sum',amt1+fees1)
    print('  PoolManager balance - protocol fees:',pmb-pf,'| difference (balance - fees - position entitlement):',pmb-pf-(amt1+fees1),'units')
    print('  ',('PASS' if abs(pmb-pf-(amt1+fees1))<=10 else 'FAIL'),'the PoolManager balance less protocol fees is the entitlement of position 205821 (within rounding dust)')
except Exception as e: print('NOT RE-READ v4 pool state',e)
print('nonces on own network (a key that has sent transactions cannot be a not-yet-deployed contract address):')
for net,url,addrs in (('Arbitrum',ARB,['0x824b8734da970f4746ee10248ee2a7b596881139']),('HyperEVM',HYP,['0x35b3ccaab75fdad1ff1b8e32e4aeb0c17e5bbda4','0xde5ce22a56ed76bf7054121500b23a718399feb7','0x05008c08a20579ca5b9511f4a7b446479863e5e1','0x3692dea4346c95eb3957d8022c40373ab2a21369','0x64eb4bbcf7395232c7330801027cc7d53d72f1da'])):
    for a in addrs:
        try: print('  ',net,a,'nonce now',toint(rpc(url,'eth_getTransactionCount',[a,'latest'])))
        except Exception as e: print('   NOT RE-READ nonce',net,a,str(e)[:150])
print('Solana (retry, slow):')
MINT=BR['solana']['wrapped_mint']
for attempt in range(4):
    try:
        time.sleep(8*(attempt+1))
        la=rpc(SOL,'getTokenLargestAccounts',[MINT],tries=1,pause=1)
        print('   getTokenLargestAccounts:',{x['address']:x['amount'] for x in la['value']}); break
    except Exception as e: print('   getTokenLargestAccounts attempt',attempt+1,'refused:',str(e)[-60:]); la=None
for x in BR['solana']['accounts']:
    acc=x['token_account']
    try:
        time.sleep(3)
        info=rpc(SOL,'getAccountInfo',[acc,{'encoding':'jsonParsed'}],pause=2)
        p=info['value']['data']['parsed']['info']
        time.sleep(3)
        oi=rpc(SOL,'getAccountInfo',[p['owner'],{'encoding':'base64'}],pause=2)
        time.sleep(3)
        sg=rpc(SOL,'getSignaturesForAddress',[acc,{'limit':50}],pause=2)
        ok=(p['mint']==MINT and p['owner']==x['owner'] and p['tokenAmount']['amount']==x['units_now'] and (oi['value']['owner'] if oi['value'] else None)==x['owner_program'] and sum(1 for s in sg if (s.get('blockTime') or 0)>TS)==0)
        print('  ','PASS' if ok else 'FAIL','token account',acc,'mint ok',p['mint']==MINT,'owner',p['owner'],'amount',p['tokenAmount']['amount'],'(package',x['units_now'],') owner program',oi['value']['owner'] if oi['value'] else None,'| transactions',len(sg),'last',max((s.get('blockTime') or 0) for s in sg) if sg else None,'after snapshot',sum(1 for s in sg if (s.get('blockTime') or 0)>TS))
    except Exception as e: print('   NOT RE-READ token account',acc,str(e)[:200])
