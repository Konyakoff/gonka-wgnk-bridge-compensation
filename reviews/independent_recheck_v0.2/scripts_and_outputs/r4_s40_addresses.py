# Check 4: address format, EIP-55 (own keccak-256), duplicates, attackers, bech32 of Gonka addresses (own code)
import csv, re, sys
R=sys.argv[1] if len(sys.argv)>1 else '/v/02_work_v0.2/'
# --- keccak-256 (own implementation)
RC=[0x0000000000000001,0x0000000000008082,0x800000000000808A,0x8000000080008000,0x000000000000808B,0x0000000080000001,0x8000000080008081,0x8000000000008009,0x000000000000008A,0x0000000000000088,0x0000000080008009,0x000000008000000A,0x000000008000808B,0x800000000000008B,0x8000000000008089,0x8000000000008003,0x8000000000008002,0x8000000000000080,0x000000000000800A,0x800000008000000A,0x8000000080008081,0x8000000000008080,0x0000000080000001,0x8000000080008008]
ROT=[[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
M=(1<<64)-1
def rol(x,n): return ((x<<n)|(x>>(64-n)))&M if n else x
def f1600(A):
    for rnd in range(24):
        C=[A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D=[C[(x-1)%5]^rol(C[(x+1)%5],1) for x in range(5)]
        A=[[A[x][y]^D[x] for y in range(5)] for x in range(5)]
        B=[[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                B[y][(2*x+3*y)%5]=rol(A[x][y],ROT[x][y])
        A=[[B[x][y]^((~B[(x+1)%5][y])&B[(x+2)%5][y]) for y in range(5)] for x in range(5)]
        A[0][0]^=RC[rnd]
    return A
def keccak256(data:bytes)->bytes:
    rate=136
    p=bytearray(data); p.append(0x01)
    while len(p)%rate: p.append(0)
    p[-1]|=0x80
    A=[[0]*5 for _ in range(5)]
    for off in range(0,len(p),rate):
        blk=p[off:off+rate]
        for i in range(rate//8):
            A[i%5][i//5]^=int.from_bytes(blk[8*i:8*i+8],'little')
        A=f1600(A)
    out=b''.join(A[i%5][i//5].to_bytes(8,'little') for i in range(4))
    return out
assert keccak256(b'').hex()=='c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470'
assert keccak256(b'abc').hex()=='4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45'
def eip55(a):
    h=a[2:].lower(); k=keccak256(h.encode()).hex()
    return '0x'+''.join(c.upper() if c in 'abcdef' and int(k[i],16)>=8 else c for i,c in enumerate(h))
assert eip55('0x5aaeb6053f3e94c9b9a09f33669435e7ef1beaed')=='0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed'
assert eip55('0xfb6916095ca1df60bb79ce92ce3ea74c37c5d359')=='0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359'
# --- bech32
CH='qpzry9x8gf2tvdw0s3jn54khce6mua7l'
def polymod(v):
    G=[0x3b6a57b2,0x26508e6d,0x1ea119fa,0x3d4233dd,0x2a1462b3]; c=1
    for x in v:
        b=c>>25; c=((c&0x1ffffff)<<5)^x
        for i in range(5):
            if (b>>i)&1: c^=G[i]
    return c
def bech32_ok(s,hrp='gonka'):
    if s!=s.lower() or not s.startswith(hrp+'1'): return False
    d=s[len(hrp)+1:]
    if any(c not in CH for c in d): return False
    data=[CH.index(c) for c in d]
    if polymod([ord(c)>>5 for c in hrp]+[0]+[ord(c)&31 for c in hrp]+data)!=1: return False
    # payload must be 20 bytes
    bits=0;acc=0;out=[]
    for v in data[:-6]:
        acc=(acc<<5)|v; bits+=5
        while bits>=8: bits-=8; out.append((acc>>bits)&255)
    return len(out)==20 and (acc&((1<<bits)-1))==0
assert bech32_ok('cosmos1qypqxpq9qcrsszg2pvxq6rs0zqg3yyc5lzv7xu','cosmos')
rows=list(csv.DictReader(open(R+'registers/register_detailed.csv',newline='')))
print('rows',len(rows))
bad_fmt=[r['payee_eth_address'] for r in rows if not re.fullmatch(r'0x[0-9a-f]{40}',r['payee_eth_address'])]
bad_ck=[(r['payee_eth_address'],r['payee_eth_address_checksum'],eip55(r['payee_eth_address'])) for r in rows if eip55(r['payee_eth_address'])!=r['payee_eth_address_checksum']]
addrs=[r['payee_eth_address'] for r in rows]
print('malformed lower-case address:',len(bad_fmt),'| EIP-55 mismatches (own keccak):',len(bad_ck),bad_ck[:3],'| duplicates:',len(addrs)-len(set(addrs)),'| checksum col duplicates',len(rows)-len({r['payee_eth_address_checksum'] for r in rows}))
att=list(csv.DictReader(open(R+'registers/attacker_addresses.csv',newline='')))
print('attackers:',[(a['chain'],a['address']) for a in att])
att_eth={a['address'].lower() for a in att if a['chain']=='Ethereum'}; att_g={a['address'] for a in att if a['chain']!='Ethereum'}
for r in rows:
    all_=set(r['all_addresses'].split(';'))|{r['payee_eth_address']}
    if all_&att_eth or r['category']=='hacker' or r['gonka_address'] in att_g or r['gnk_native_gonka_address'] in att_g:
        print('attacker-related row:',r['payee_eth_address'],r['category'],'paid',r['v1_paid'],r['v2_paid'],r['v3_paid'],'gnk',r['v1_gnk'],r['v3_gnk'],'usdt',r['v3_usdt'],'eth',r['v3_eth'],'wgnk_v2',r['v3_wgnk_v2'],'native',r['v3_gnk_native'],'kind',repr(r['payee_address_kind']))
special={'0x0000000000000000000000000000000000000000','0x000000000000000000000000000000000000dead','0x972a7a92d92796a98801a8818bcf91f1648f2f68','0x000000000004444c5dc75cb358380d2e3de08a90','0xc36442b4a4522e871399cd717abdd847ab11fe88','0xbd216513d74c8cf14cf4747e6aaa6420ff64ee9e','0xdbc0edbced03c87a7f287f9949e01c012511f117','0x203ee836d417cf944133bbdd2c62b4bc7388c55d'}
print('special/infra addresses among payee rows:',[(r['payee_eth_address'],r['v3_paid']) for r in rows if r['payee_eth_address'] in special])
# gonka addresses in register
ga=[r['gonka_address'] for r in rows if r['gonka_address']]
print('gonka_address filled',len(ga),'bech32 invalid',[g for g in ga if not bech32_ok(g)][:5], len([g for g in ga if not bech32_ok(g)]))
gn=[r['gnk_native_gonka_address'] for r in rows if r['gnk_native_gonka_address']]
print('gnk_native_gonka_address filled',len(gn),'bech32 invalid',[g for g in gn if not bech32_ok(g)])
print('gnk_native_gonka_address != gonka_address:',[(r['payee_eth_address'],r['gnk_native_gonka_address'],r['gonka_address']) for r in rows if r['gnk_native_gonka_address'] and r['gnk_native_gonka_address']!=r['gonka_address']])
# option lists
for n in (1,2,3):
    o=list(csv.DictReader(open(R+f'registers/option_{n}_payouts.csv',newline='')))
    a=[x['payee_eth_address'] for x in o]
    print(f'option {n}: rows',len(o),'malformed',sum(not re.fullmatch(r'0x[0-9a-f]{40}',x) for x in a),'eip55 mismatches',sum(eip55(x['payee_eth_address'])!=x['payee_eth_address_checksum'] for x in o),'dups',len(a)-len(set(a)),'attacker',len(set(a)&att_eth),'native addr bech32 bad',[x['gnk_native_gonka_address'] for x in o if x['gnk_native_gonka_address'] and not bech32_ok(x['gnk_native_gonka_address'])],'rank ok',[x['rank'] for x in o]==[str(i+1) for i in range(len(o))])
# in-flight
fl=list(csv.DictReader(open(R+'registers/bridge_requests_in_flight.csv',newline='')))
snd=[x['gonka_sender'] for x in fl]
print('in-flight rows',len(fl),'unique senders',len(set(snd)),'bech32 invalid',[s for s in snd if not bech32_ok(s)],'sender is attacker',[s for s in snd if s in att_g])
print('eth_destination malformed:',[x['eth_destination'] for x in fl if not re.fullmatch(r'0x[0-9a-fA-F]{40}',x['eth_destination'])])
from collections import Counter
print('after_attack',Counter(x['after_attack'] for x in fl),'match',Counter(x['match'] for x in fl))
from decimal import Decimal
print('sum gnk all',sum(Decimal(x['gnk']) for x in fl),'| before attack',sum(Decimal(x['gnk']) for x in fl if x['after_attack']=='False'),len([x for x in fl if x['after_attack']=='False']),'senders',len({x['gonka_sender'] for x in fl if x['after_attack']=='False'}),'| after attack',sum(Decimal(x['gnk']) for x in fl if x['after_attack']=='True'),len([x for x in fl if x['after_attack']=='True']),'senders',len({x['gonka_sender'] for x in fl if x['after_attack']=='True'}))
print('tx dup',len(fl)-len({x['gonka_tx'] for x in fl}),'request_id dup',len(fl)-len({x['request_id'] for x in fl}))
for x in fl:
    if x['after_attack']=='True': print('  after attack:',x['gonka_sender'],x['gnk'],x['time_utc'],x['eth_destination'])
