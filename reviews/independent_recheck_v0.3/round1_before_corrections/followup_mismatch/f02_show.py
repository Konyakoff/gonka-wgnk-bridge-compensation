"""Просмотр транзакции: usage f02_show.py <hash|номер в f01_flags.csv> ..."""
import csv, json, sys
from flib import *
d = load()
fl = list(csv.DictReader(open("f01_flags.csv")))
for arg in sys.argv[1:]:
    r = fl[int(arg) - 1] if not arg.startswith("0x") else next((x for x in fl if x["tx"] == arg), {"tx": arg})
    h = r["tx"]; L = ledger(d, h)
    print(f"\n=== #{arg} {h} blk {L['block']} win {'A' if L['block'] <= T1 else 'B'} from {lab(L['from'])} to {lab(L['to'])} sel {L['sel']} px {L['px']:.2f} miner {lab(L['miner'] or '')} | {r.get('flag')} diff {float(r.get('diff', 0)):.2f}")
    print("\n".join(L["lines"]))
    print("  net:")
    for a in sorted(set(L["dw"]) | set(L["tok"]) | set(L["other"])):
        t = L["tok"].get(a, {}); o = L["other"].get(a, {})
        if a in L["dw"] or t or o:
            print(f"    {a} {lab(a) if a in LABEL else '':<10} dW {L['dw'].get(a, 0):>16.4f} usd {usd(t, L['px']):>12.4f} {json.dumps({k: round(v, 6) for k, v in t.items()})} {'other:' + ','.join(f'{k[:8]}:{v}' for k, v in o.items()) if o else ''} paid[{paid(d, a) if a in d['reg'] else '-'}]")
    print("  journal:")
    for j in d["jr"].get(h, []):
        print(f"    {j['address']} dW {float(j['d_wgnk']):.4f} d_usd {float(j['d_usd']):.4f} tok {j['tokens']} via {j['via_third_party']} how {j['valued_how']} pool_leg {j['valued_by_pool_leg']} paid[{paid(d, j['address'])}]\n       detail {j['via_detail']}")
