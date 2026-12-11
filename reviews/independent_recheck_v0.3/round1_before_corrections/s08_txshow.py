"""Офлайн: книга движений по транзакции из сырых данных модели + строки модели по ней.  usage: s08_txshow.py 0x.. 0x.."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
from lib_ledger import *
W = "/v3/01_external_review/independent_review/work_base"
d = load(W + "/raw")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 200)
for h in sys.argv[1:]:
    L = ledger(d, h); px = price(d, L["block"])
    print(f"\n=== {h} block {L['block']} from {L['from']} to {L['to']} ethusd {px:.2f}")
    for a in sorted(set(L["dw"]) | set(L["tok"])):
        t = L["tok"].get(a, {})
        if a in L["dw"] or t:
            print(f"   {a} dWGNK {L['dw'].get(a, 0):>16.6f} usd {usd(t, px):>14.6f} {json.dumps({k: round(v, 6) for k, v in t.items()})} {'other:' + ','.join(x[:8] for x in L['other'][a]) if a in L['other'] else ''}")
    for s in L["v4swap"]: print("   v4swap", s[0][:12], s[1], s[2], s[3])
    for s in L["v4mod"]: print("   v4mod", s[0][:12], s[1], "dLiq", s[2], "salt", s[3])
    for n in L["nft"]: print("   nft", n)
    g = dl[dl.tx_hash == h]
    print(g[["address", "d_wgnk", "d_usd", "tokens", "is_lp_tx", "via_third_party", "valued_how", "via_detail"]].to_string())
