import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 50); pd.set_option("display.max_rows", 500)
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
EPS = {"0x0000000071727de22e5e9d8baf0edac6f37da032", "0x5ff137d4b0fdcd49dca30c7cf57e578a026d2789", "0x4337084d9e255ff0702461cf8895ce9e3b5ff108"}
rows = []
for h in D.txs:
    n = D.nets(h)
    ep = [a for a in n if a in EPS and abs(n[a].get("ETH", 0)) > 0]
    if (D.txs[h].get("to") or "") in EPS or ep:
        g = o[o.tx == h]
        for r in g.itertuples():
            rows.append(dict(h=h[:14], to=(D.txs[h].get("to") or "")[:10], a=r.address[:12], d_wgnk=round(r.d_wgnk, 3), model=round(r.model_usd, 4), base=round(r.base_usd, 4), own=round(r.own_usd, 4), tok=r.model_tok, via=(r.via or "")[:10] if isinstance(r.via, str) else "",
                             ep_eth={a[:8]: round(n[a].get("ETH", 0), 9) for a in ep}, v3=reg.v3_value_usd.get(r.address), win=r.win))
x = pd.DataFrame(rows)
print(len(x)); print(x.to_string())
