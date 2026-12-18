# Minimal independent JSON-RPC helper + pure-python keccak256 (no project code).
import json, time, urllib.request
RC=[0x1,0x8082,0x800000000000808A,0x8000000080008000,0x808B,0x80000001,0x8000000080008081,0x8000000000008009,0x8A,0x88,0x80008009,0x8000000A,0x8000808B,0x800000000000008B,0x8000000000008089,0x8000000000008003,0x8000000000008002,0x8000000000000080,0x800A,0x800000008000000A,0x8000000080008081,0x8000000000008080,0x80000001,0x8000000080008008]
ROT=[[0,36,3,41,18],[1,44,10,45,2],[62,6,43,15,61],[28,55,25,21,56],[27,20,39,8,14]]
M=(1<<64)-1
def _rol(x,n): return ((x<<n)|(x>>(64-n)))&M if n else x
def _f(A):
    for rc in RC:
        C=[A[x][0]^A[x][1]^A[x][2]^A[x][3]^A[x][4] for x in range(5)]
        D=[C[(x-1)%5]^_rol(C[(x+1)%5],1) for x in range(5)]
        A=[[A[x][y]^D[x] for y in range(5)] for x in range(5)]
        B=[[0]*5 for _ in range(5)]
        for x in range(5):
            for y in range(5): B[y][(2*x+3*y)%5]=_rol(A[x][y],ROT[x][y])
        A=[[B[x][y]^((~B[(x+1)%5][y])&B[(x+2)%5][y]) for y in range(5)] for x in range(5)]
        A[0][0]^=rc
    return A
def keccak(data:bytes)->bytes:
    rate=136; p=bytearray(data); p.append(0x01)
    while len(p)%rate: p.append(0)
    p[-1]|=0x80
    A=[[0]*5 for _ in range(5)]
    for off in range(0,len(p),rate):
        for i in range(rate//8):
            A[i%5][i//5]^=int.from_bytes(p[off+8*i:off+8*i+8],'little')
        A=_f(A)
    out=b''
    for i in range(4): out+=A[i%5][i//5].to_bytes(8,'little')
    return out
assert keccak(b'').hex()=='c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470'
def sel(sig): return '0x'+keccak(sig.encode())[:4].hex()
def topic(sig): return '0x'+keccak(sig.encode()).hex()
def a32(addr): return addr.lower().replace('0x','').rjust(64,'0')
def u32(n): return hex(n)[2:].rjust(64,'0')
LOG=[]
def rpc(url,method,params,tries=5,pause=0.6,timeout=40):
    last=None
    for t in range(tries):
        time.sleep(pause*(1+2*t) if t else pause)
        try:
            req=urllib.request.Request(url,data=json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(),headers={'Content-Type':'application/json','User-Agent':'recheck/1.0'})
            r=json.loads(urllib.request.urlopen(req,timeout=timeout).read())
            if 'error' in r: last='rpc error: '+json.dumps(r['error'])[:300]; 
            else: return r['result']
            if 'rate' not in last.lower() and '429' not in last and 'limit' not in last.lower() and 'timeout' not in last.lower(): break
        except Exception as e:
            last='http/net error: '+str(e)[:300]
    raise RuntimeError(f'{method} @ {url}: {last}')
def call(url,to,data,block='latest'):
    return rpc(url,'eth_call',[{'to':to,'data':data},block if isinstance(block,str) else hex(block)])
def words(h): 
    h=h[2:]; return [h[i:i+64] for i in range(0,len(h),64)]
def toint(h): return int(h,16) if h not in ('0x','') else None
def toaddr(w): return '0x'+w[-40:]
