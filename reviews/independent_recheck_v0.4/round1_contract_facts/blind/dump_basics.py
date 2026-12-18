import json,glob,os,sys
for f in sorted(glob.glob('basics/*.json')):
    d=json.load(open(f))
    a=d['address']
    cb=d['code_bytes']; e=d['eip1967']
    print('=====',a)
    print(' code snap/now',cb['snapshot'],cb['now'],'same',cb['same_code_snapshot_and_now'])
    print(' eip1967 snap',e['snapshot'],'\n         now ',e['now'])
    print(' impl',d.get('implementation'),'| src',d['source'],'| implsrc',d.get('implementation_source'))
    print(' wgnk',d['wgnk_balance_units'])
    for k,v in d['views'].items():
        s=v.get('snapshot'); n=v.get('now')
        def sh(x):
            x=str(x)
            return x if len(x)<=140 else x[:140]+'...(%d)'%len(x)
        if s==n: print('   ',k,'=',sh(s))
        else: print('   ',k,'snap=',sh(s),' now=',sh(n))
    extra=set(d.keys())-{'address','code_bytes','eip1967','has_abi','implementation','implementation_source','read_at_block','snapshot_block','source','v0.3','views','wgnk_balance_units'}
    if extra: print(' EXTRA KEYS',extra, {k:d[k] for k in extra})
