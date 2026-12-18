import json,glob,os,sys
cand=json.load(open('extra/candidates.json'))
def kind(a):
    c=cand.get(a)
    if not c: return '?'
    k='KEY' if c.get('code_bytes_now')==0 else 'CONTRACT(%s,%s)'%(c.get('code_bytes_now'),c.get('source_name'))
    return '%s nonce=%s reg=%s cat=%s'%(k,c.get('transactions_sent'),c.get('in_register_v0.3'),c.get('register_category'))
only=sys.argv[1:] 
for f in sorted(glob.glob('transfers/*.json')):
    d=json.load(open(f)); a=d['address']
    if only and not any(a.startswith(o) for o in only): continue
    print('=====',a,'bal snap',d['balance_units'],'first block',d['first_block'])
    print(' IN total',d['in']['transfers'],'before',d['in']['before_snapshot'])
    for s in d['in']['senders']: print('    from',s['address'],'n',s['transfers'],'before',s['before_snapshot'],'units',s['units'],'|',kind(s['address']))
    print(' OUT total',d['out']['transfers'],'before',d['out']['before_snapshot'])
    for s in d['out']['recipients']: print('    to  ',s['address'],'n',s['transfers'],'before',s['before_snapshot'],'units',s['units'],'|',kind(s['address']))
    print(' net-change txs',len(d['transactions_with_net_change']))
    t='txs/'+a+'.json'
    if os.path.exists(t):
        x=json.load(open(t))
        s=x.get('summary',{})
        print(' TXS summary:')
        for k,v in s.items():
            if isinstance(v,list):
                print('   ',k)
                for it in v:
                    extra=''
                    if isinstance(it,list) and isinstance(it[0],str) and it[0].startswith('0x') and len(it[0])==42: extra=' | '+kind(it[0])
                    print('       ',it,extra)
            else: print('   ',k,v)
        print('   keys',list(x.keys()), {k:len(v) for k,v in x.items() if isinstance(v,list)})
    t='senders/'+a+'.json'
    if os.path.exists(t):
        x=json.load(open(t))
        print(' SENDERS: out_tx',x['out_transactions'],'before',x['out_transactions_before_snapshot'],'direct before',x['direct_calls_before_snapshot'])
        for it in x['senders_before_snapshot']: print('     before',it,'|',kind(it[0]))
        for it in x['senders_all']: print('     all   ',it,'|',kind(it[0]))
        tos={}
        for tx in x['transactions']:
            key=(tx['to'],tx['direct_call_to_contract'],tx['before_snapshot'])
            tos[key]=tos.get(key,0)+1
        for k,v in tos.items(): print('     tx.to',k,v,'|',kind(k[0]))
