import json, sys
OUT='<tmp-dir>'
p=json.load(open(OUT+sys.argv[1]))
def dec(v):
    if not isinstance(v,str): return v
    h=v[2:]
    if len(h)==64:
        if h.startswith('0'*24) and int(h,16)>0xffffffff: return 'addr:0x'+h[24:]
        n=int(h,16); return n if n<10**30 else v[:20]+'..'
    # try string
    try:
        b=bytes.fromhex(h)
        if len(b)>=96 and int.from_bytes(b[:32],'big')==32:
            ln=int.from_bytes(b[32:64],'big')
            if ln<200:
                s=b[64:64+ln]
                if all(32<=c<127 for c in s): return 'str:'+s.decode()
        # eip712Domain: find printable strings
        import re
        ss=re.findall(rb'[\x20-\x7e]{4,}',b)
        if ss: return 'bytes('+str(len(b))+') strings:'+','.join(x.decode() for x in ss[:4])
    except Exception: pass
    return v[:40]+('..(%d bytes)'%(len(h)//2) if len(h)>38 else '')
for a,o in p.items():
    code=o['code']; n=(len(code)-2)//2
    print('==',a,'code',n,'bytes, head',code[:50],'| nonce',int(o['nonce'],16),'| eth',int(o['eth'],16)/1e18,'| WGNK now',int(o['wgnk_now'],16)/1e9)
    print('   calls:',{k:dec(v) for k,v in o['calls'].items()})
    print('   erc1271:',o['erc1271'] if isinstance(o['erc1271'],dict) else o['erc1271'][:20],'| slots:',{k:dec(v) for k,v in o['slots'].items() if isinstance(v,str) and int(v,16)!=0})
    if 'getOwners()' in o['calls']:
        h=o['calls']['getOwners()'][2:]; k=int(h[64:128],16); print('   owners:',['0x'+h[128+64*i+24:128+64*i+64] for i in range(k)])
