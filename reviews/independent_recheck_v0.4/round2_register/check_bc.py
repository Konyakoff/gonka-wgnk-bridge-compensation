# Checks B (units conservation) and C (shares vs raw data), offline, exact integers.
import csv, json, gzip
from fractions import Fraction as F
B4='/v4/02_work_v0.4'
def rd(p): return list(csv.DictReader(open(p)))
BEN=rd(B4+'/registers/contract_beneficiaries.csv'); NI=rd(B4+'/registers/contract_amounts_not_issued.csv')
CP={r['payee_eth_address']:r for r in rd(B4+'/model/critique/contract_payees.csv')}
N={r['payee_eth_address']:r for r in rd(B4+'/registers/contract_payee_notes.csv')}
R={r['payee_eth_address']:r for r in rd(B4+'/registers/register_detailed.csv')}
BR=json.load(gzip.open(B4+'/data/raw/bridges/bridged_wgnk.json.gz')); EV=json.load(gzip.open(B4+'/data/raw/eth/contract_evidence.json.gz'))
def units(s):
    f=F(s)*10**9; assert f.denominator==1,s; return int(f)
print('=== B. units conservation')
tot_ni=0; ok=True
for r in NI:
    u=int(r['wgnk_units']); tot_ni+=u
    if units(r['wgnk'])!=u: ok=False; print('  NOT-ISSUED row: wgnk != wgnk_units',r)
print('not issued rows',len(NI),'sum units',tot_ni,'=',tot_ni/1e9,'WGNK; wgnk column == units column:',ok)
grand_paidable=0; grand_assigned=0
for c,n in N.items():
    if n['decision']!='pay_beneficiaries': continue
    U=units(CP[c]['v1_wgnk_v2']); assert CP[c]['v1_wgnk_v2']==CP[c]['v2_wgnk_v2']==CP[c]['v3_wgnk_v2']
    bens=[b for b in BEN if b['contract_eth_address']==c]
    fl=[(b['beneficiary_eth_address'],(int(b['share_numerator'])*U)//int(b['share_denominator']),F(int(b['share_numerator'])*U,int(b['share_denominator']))) for b in bens]
    s_fl=sum(x[1] for x in fl); s_ex=sum(x[2] for x in fl)
    ni=[r for r in NI if r['contract_eth_address']==c]; s_ni=sum(int(r['wgnk_units']) for r in ni)
    dens={b['share_denominator'] for b in bens}; sh=sum(F(int(b['share_numerator']),int(b['share_denominator'])) for b in bens)
    rem=U-s_fl-s_ni
    print(f'{c} units {U} | beneficiaries {len(bens)} floor-sum {s_fl} (exact {float(s_ex):.6f}) | not issued rows {len(ni)} sum {s_ni} | remainder {rem} | sum of shares {float(sh):.12f} denominators {dens}')
    # register check: units actually added
    for a,f,ex in fl:
        r=R.get(a); paid=[r[f'v{i}_paid'] for i in (1,2,3)] if r else None
        print(f'     {a} floor {f} exact {float(ex):.4f} via_contract_wgnk(register) {r["via_contract_wgnk"] if r else None} register units v1 {r["v1_wgnk_v2_units"] if r else None} paid {paid}')
        grand_assigned+=f
        if r and r['v1_paid']=='True': grand_paidable+=f
print('all pay_beneficiaries contracts: assigned (floor) units',grand_assigned,'of which to rows flagged paid in option 1:',grand_paidable,'assigned to rows below the threshold:',grand_assigned-grand_paidable)
# GNK delta vs v0.3: 17 unpaid contracts
CP3={r['payee_eth_address']:r for r in rd('/v4/00_baseline_v0.3/model/critique/contract_payees.csv')}
unp=sum(units(r['v1_wgnk_v2']) for r in CP3.values() if r['decision']=='not_paid')
print('WGNK units of the 17 contracts unpaid in v0.3:',unp)
print('money of pay_beneficiaries rows with scope=wgnk that is NOT routed (v1/v2/v3 usdt, eth):')
for c in {b['contract_eth_address'] for b in BEN if b['scope']=='wgnk'}:
    print('   ',c,[(CP[c][f'v{i}_usdt'],CP[c][f'v{i}_usdc'],CP[c][f'v{i}_eth']) for i in (1,2,3)])

print('\n=== C. shares vs raw data')
def chk(name,cond,detail=''): print(('PASS ' if cond else 'FAIL ')+name,detail)
bmap={(b['contract_eth_address'],b['beneficiary_eth_address']):b for b in BEN}
# pool
pool='0xd0162a989355b507f696feec3b835f073fe092d3'; st=EV['share_tokens'][pool]
sh={a:int(v) for a,v in st['holders_at_snapshot'].items()}; db={a:int(v) for a,v in st['debt_token']['holders_at_snapshot'].items()}
net={a:sh.get(a,0)-db.get(a,0) for a in set(sh)|set(db)}
print(' pool share',sh,'debt',db,'net',net,'net sum',sum(net.values()))
chk('pool: share supply == sum holders',int(st['total_supply_at_snapshot'])==sum(sh.values()))
chk('pool: debt supply == sum holders',int(st['debt_token']['total_supply_at_snapshot'])==sum(db.values()))
chk('pool: other accounting tokens zero supply',all(int(v)==0 for v in st['other_tokens_supply_at_snapshot'].values()),st['other_tokens_supply_at_snapshot'])
pb={b['beneficiary_eth_address']:b for b in BEN if b['contract_eth_address']==pool}
chk('pool: denominators == net sum',all(int(b['share_denominator'])==sum(net.values()) for b in pb.values()))
chk('pool: numerators == net positions',all(int(b['share_numerator'])==net[a] for a,b in pb.items()))
print('   pool: holders in raw not among beneficiaries:',{a:v for a,v in net.items() if a not in pb},'; negative nets:',{a:v for a,v in net.items() if v<0})
# market
m=EV['ledgers']['market_offers']; sells={k:o for k,o in m['offers'].items() if o['sells']}; buys={k:o for k,o in m['offers'].items() if not o['sells']}
chk('market: escrow of sell offers == WGNK balance',sum(int(o['escrow']) for o in sells.values())==int(m['wgnk_balance']),f"{sum(int(o['escrow']) for o in sells.values())} vs {m['wgnk_balance']}")
mk={o['maker'] for o in sells.values()}; mb=[b for b in BEN if b['contract_eth_address']==m['contract']]
chk('market: makers of sell offers == beneficiaries',mk=={b['beneficiary_eth_address'] for b in mb} and all(b['share_numerator']==b['share_denominator'] for b in mb),str(mk))
chk('market: offers listed == count',len(m['offers'])==m['count'],f"count {m['count']}")
print('   market: buy offers ignored by the tables (quote-token escrow, not WGNK):',{k:(o['maker'],o['escrow'],o['quote']) for k,o in buys.items()},'statuses',{k:o['status'] for k,o in m['offers'].items()})
# fee vault
fv=EV['ledgers']['fee_vault_accounts']; acc={a:int(v) for a,v in fv['accounts'].items()}
chk('vault: sum accounts == allocatedFees == balance',sum(acc.values())==int(fv['allocatedFees'])==int(fv['wgnk_balance']),f"{sum(acc.values())} {fv['allocatedFees']} {fv['wgnk_balance']}")
vb={b['beneficiary_eth_address']:b for b in BEN if b['contract_eth_address']==fv['contract']}
chk('vault: beneficiary numerator == its account, denominator == balance',all(int(b['share_numerator'])==acc[a] and int(b['share_denominator'])==int(fv['wgnk_balance']) for a,b in vb.items()))
print('   vault: accounts not among beneficiaries:',{a:v for a,v in acc.items() if a not in vb})
# wormhole
E=BR['ethereum']; A=BR['arbitrum']; S=BR['solana']; H=BR['hyperevm']
wb=int(E['wormhole']['wgnk_balance_units']); ob=int(E['wormhole']['outstandingBridged_8_decimals'])
arb=int(A['total_supply_units']); sol=int(S['supply_units_now'])*10**(9-S['decimals'])
chk('wormhole: outstandingBridged x10 == WGNK balance',ob*10==wb,f'{ob}*10 vs {wb}')
chk('wormhole: Arbitrum supply + Solana supply == balance',arb+sol==wb,f'{arb}+{sol}={arb+sol}')
chk('arbitrum: sum of holders == supply',sum(int(h['units']) for h in A['holders'])==arb)
chk('arbitrum: one v4 pool, one position',len(A['uniswap_v4']['pools'])==1 and len(A['uniswap_v4']['pools'][0]['positions'])==1)
pos=A['uniswap_v4']['pools'][0]['positions'][0]; own=pos['owner_at_block']
pm=int(A['uniswap_v4']['token_balance_units']); fee=int(A['uniswap_v4']['protocol_fees_accrued_units'])
direct={h['address']:int(h['units']) for h in A['holders']}
wbn=[b for b in BEN if b['contract_eth_address']==E['wormhole']['bridge']]
chk('arbitrum: PoolManager balance - protocol fees + owner direct == numerator',len(wbn)==1 and wbn[0]['beneficiary_eth_address']==own and pm-fee+direct.get(own,0)==int(wbn[0]['share_numerator']),f'{pm}-{fee}+{direct.get(own,0)}={pm-fee+direct.get(own,0)} vs {wbn[0]["share_numerator"]}')
chk('wormhole: denominator == bridge balance',int(wbn[0]['share_denominator'])==wb)
chk('arbitrum: PoolManager holder entry == uniswap token balance',direct[A['uniswap_v4']['pool_manager']]==pm)
print('   arbitrum holders not paid:',{a:u for a,u in direct.items() if a!=own},'position',pos['nft_id'],'liquidity',pos['liquidity'],'events',pos['events'],'owner kind arb/eth:',pos['owner_kind_on_arbitrum'],'/',pos['owner_kind_on_ethereum_now'])
print('   solana accounts:',[(a['owner'],a['units_now'],a['owner_program'],a['transactions_after_snapshot_time']) for a in S['accounts']],'NB: present state, not state at the snapshot')
chk('solana: sum accounts == supply',int(S['sum_of_accounts_units_now'])==int(S['supply_units_now'])==sum(int(a['units_now']) for a in S['accounts']))
# debridge
D=E['debridge']; lock=int(D['locked_balance_units']); cf=int(D['collected_fees_units']); gb=int(D['wgnk_balance_units']); hs=int(H['total_supply_units'])
chk('debridge: locked == HyperEVM supply',lock==hs,f'{lock} vs {hs}')
chk('debridge: locked + collected fees == gate balance',lock+cf-int(D['withdrawn_fees_units'])==gb,f'{lock}+{cf}-{D["withdrawn_fees_units"]} vs {gb}')
chk('hyperevm: sum of holders == supply',sum(int(h['units']) for h in H['holders'])==hs)
keys={h['address']:int(h['units']) for h in H['holders'] if h['kind_on_hyperevm'].startswith('key address')}
dbn={b['beneficiary_eth_address']:b for b in BEN if b['contract_eth_address']==D['gate']}
chk('debridge: beneficiaries == exactly the key-address holders on HyperEVM',set(keys)==set(dbn),f'{len(keys)} vs {len(dbn)}')
chk('debridge: numerators == balances, denominators == gate balance',all(int(b['share_numerator'])==keys.get(a) and int(b['share_denominator'])==gb for a,b in dbn.items()))
print('   hyperevm holders:'); 
for h in H['holders']: print('     ',h['address'],h['units'],'| hyper:',h['kind_on_hyperevm'],'| eth now:',h['kind_on_ethereum_now'],'| eth nonce',h['transactions_sent_on_ethereum'],'| beneficiary' if h['address'] in dbn else '| not issued')
ni={ (r['contract_eth_address'],r['part']):int(r['wgnk_units']) for r in NI}
exp_ni={}
for h in H['holders']:
    if h['address'] not in dbn: exp_ni[h['address']]=int(h['units'])
got=[(p,u) for (c,p),u in ni.items() if c==D['gate']]
chk('debridge: not-issued rows == non-key holders + collected fees',sorted(u for p,u in got)==sorted(list(exp_ni.values())+[cf]),str(got)[:0])
gotw=sorted(u for (c,p),u in ni.items() if c==E['wormhole']['bridge'])
chk('wormhole: not-issued rows == Solana + protocol fees + other Arbitrum holders',gotw==sorted([sol,fee]+[u for a,u in direct.items() if a not in (own,A['uniswap_v4']['pool_manager'])]),str(gotw))
# beneficiaries kinds in raw
print('   beneficiaries section of contract_evidence (code bytes at snapshot/now, nonce):')
allb={b['beneficiary_eth_address'] for b in BEN}
for a,v in EV['beneficiaries'].items(): print('     ',a,v['code_bytes_at_snapshot'],v['code_bytes_now'],v['transactions_sent_now'],'' if a in allb else '<- NOT in contract_beneficiaries.csv', 'register kind: '+R[a]['payee_address_kind'] if a in R else '(no register row)')
print('   beneficiaries missing from evidence:',allb-set(EV['beneficiaries']))
print('   contracts in evidence but not in notes:',set(EV['contracts'])-set(N),'| in notes but not in evidence:',set(N)-set(EV['contracts']))
for a,c in EV['contracts'].items():
    if c.get('eip1967')!=c.get('eip1967_at_snapshot') or c.get('owner')!=c.get('owner_at_snapshot') or c.get('code_bytes_now')!=c.get('code_bytes_at_snapshot'):
        print('   CHANGED since snapshot:',a,'snapshot:',c.get('eip1967_at_snapshot'),c.get('owner_at_snapshot'),c.get('code_bytes_at_snapshot'),'now:',c.get('eip1967'),c.get('owner'),c.get('code_bytes_now'),'| decision',N[a]['decision'],'| impl source',c.get('implementation_source'))
print('   categories of beneficiaries in the register (v0.4):')
for a in sorted(allb): print('     ',a,R[a]['category'] if a in R else None,'honest',R[a]['honest_wgnk'] if a in R else None,'net_a',R[a]['net_a_usd'] if a in R else None,'net_b',R[a]['net_b_usd'] if a in R else None,'kind',R[a]['payee_address_kind'] if a in R else None)
