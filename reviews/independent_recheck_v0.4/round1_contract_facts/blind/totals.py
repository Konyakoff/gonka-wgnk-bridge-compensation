import csv
from decimal import Decimal as D, getcontext
getcontext().prec=60
rows=list(csv.DictReader(open('00_inputs/v0.3_c9a0b34/contract_payees.csv')))
# my classification: address -> step
step={
'0xd0162a989355b507f696feec3b835f073fe092d3':3,
'0xa1e16bc461142117207382f02f365407722bfca7':2,
'0x3ee18b2214aff97000d974cf647e7c347e8fa585':4,
'0xcd654003e2fb3d5c517329cf8dc84ccd78d0b2c7':2,
'0xe6b738da243e8fa2a0ed5915645789add5de5152':1,
'0xbf2e4d86f5549af6539114e5b75fc8e7849e580c':1,
'0x8f0382db29d2467bb565c15138ae07ff1730eda8':2,
'0xb6b6e4e0660bccbc8ad520ca0718bc7029b92552':1,
'0x90cbe4bdd538d6e9b379bff5fe72c3d67a521de5':2,
'0x6378457208561584c2e4d5b2dd90a4b0c20043ff':2,
'0x3e07be15370d8b12d80a159a7ef14b9e51869497':2,
'0x12a5c9eeca7424afccecd84ea030cb371a604892':2,
'0x43de2d77bf8027e25dbd179b491e8d64f38398aa':4,
'0xa243d7d2e2e7984511331dbbf2cf3acfe7dccc96':2,
'0x28bf6006d87de7f44445905aa4f5cb8c0d8cba02':2,
'0xfee5fee50000062bd986e86502c5acdf989067a0':2,
'0xad3b67bca8935cb510c8d18bd45f0b94f54a968f':2,
'0x0d07033f478f3b585397b854df4a7163cbe8986f':2,
'0x4ff1d40fb7b56665bf95d8d8e3a5320de46709a1':2,
'0x00000688768803bbd44095770895ad27ad6b0d95':2,
'0x00700052c0608f670705380a4900e0a8080010cc':3,
'0x81463b0f960f247f704377661ec81c1fd65b5128':2,
'0xbf7a7b6300efef494cfe81f6c06818673f7e09d0':2,
'0xb36599414542f6630d411485d968f25592ca9091':2,
'0x0faeb60e1b406c2f84454f169a2512a5792e1aa8':2,
'0xead01808c8b8271f0a150cafee9a9e65dc79d4f1':2,
}
wallets={'0x74eb970cb623634168904a92ca4c54d2d25a6e64','0xffc41198cac84a5dc43aa5b641f9105ee98bf56c'}
import json
tot_all={1:0,2:0,3:0,4:0}; tot_np={1:0,2:0,3:0,4:0}; n_all={1:0,2:0,3:0,4:0}; n_np={1:0,2:0,3:0,4:0}
s_all=0; s_np=0; cnt=0; cnt_np=0
for r in rows:
    a=r['payee_eth_address']
    assert r['v1_wgnk_v2']==r['v2_wgnk_v2']==r['v3_wgnk_v2'], a
    if a in wallets: 
        print('wallet row',a,r['v1_wgnk_v2'],r['decision']); continue
    u=int((D(r['v1_wgnk_v2'])*D(10**9)).to_integral_value())
    assert D(u)/D(10**9)==D(r['v1_wgnk_v2']), (a,r['v1_wgnk_v2'])
    b=json.load(open('01_raw/eth/basics/%s.json'%a))
    assert int(b['wgnk_balance_units']['snapshot'])==u, (a,u,b['wgnk_balance_units'])
    st=step[a]; cnt+=1
    tot_all[st]+=u; n_all[st]+=1; s_all+=u
    if r['decision']=='not_paid':
        tot_np[st]+=u; n_np[st]+=1; s_np+=u; cnt_np+=1
    print(a,r['decision'],r['reason'],u,'step',st)
f=lambda u: '%d.%09d'%(u//10**9,u%10**9)
print('contracts',cnt,'not_paid',cnt_np)
print('ALL  ',{k:(n_all[k],f(v)) for k,v in tot_all.items()},'sum',f(sum(tot_all.values())),'csv sum',f(s_all))
print('NP17 ',{k:(n_np[k],f(v)) for k,v in tot_np.items()},'sum',f(sum(tot_np.values())),'csv sum',f(s_np))
# pool shares
P=2892400789834; T=74578969977
a1=P*74557932898//T; a2=P*21036079//T; fac=P*1000//T
print('pool',a1,a2,fac,'rem',P-a1-a2, 'check sum holders',74557932898+21036079, T-(74557932898+21036079))
print(f(a1),f(a2),f(P-a1-a2))
# remainder to largest
print('exact fractions', D(P)*D(74557932898)/D(T), D(P)*D(21036079)/D(T), D(P)*D(1000)/D(T))
# augustus
print(2011827327+155752, 2011983079)
# reserves decode
x=int('2a17085894a',16); y=int('18b54be8',16); print('reserves',x,y)
