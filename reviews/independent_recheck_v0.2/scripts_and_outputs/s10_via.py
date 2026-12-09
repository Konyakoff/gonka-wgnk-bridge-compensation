import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, numpy as np, collections
from lib import *
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 40); pd.set_option("display.max_rows", 800)
D = Data()
BUILDERS = {"0x4838b106fce9647bdf1e7877bf73ce8b0bad5f97", "0x95222290dd7278aa3ddd389cc1e1d165cc4bafe5", "0xdafea492d9c6733ae3d56b7ed1adb60692c98bc5",
            "0x1f9090aae28b8a3dceadf281b0f12828e676c326", "0x388c818ca8b9251b393131c08a736a67ccb19297", "0xdf1fb1568b77207524d6f0cffff7a269d0aa9cc1"}
t = pd.read_csv("/out/cross_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
v = t[t.via.notna()].copy()
v["v3"] = v.address.map(reg.v3_value_usd).round(2)
rows = []
for r in v.itertuples():
    h = r.tx; b = D.block(h); miner = D.miner.get(str(b)); px = D.price(b)
    used = r.via.split(";")
    # where does each used third party's money go to / come from (direct counterparties, tracked money only)
    cp = collections.defaultdict(float)
    for kind, tok, f, to, amt, li in D.ledger(h):
        if tok in ("USDT", "USDC", "DAI", "WETH", "ETH") and kind in ("erc20", "value", "internal"):
            u = amt * (px if tok in ("WETH", "ETH") else 1)
            if f in used: cp[to] += u
            if to in used: cp[f] -= u
    tot_out = sum(x for x in cp.values() if x > 0); tot_in = -sum(x for x in cp.values() if x < 0)
    to_builders = sum(x for a, x in cp.items() if x > 0 and (a in BUILDERS or a == miner))
    refv = abs(r.d_wgnk) * r.cmp_p
    rows.append(dict(h=h[:14], block=b, win=r.win, a=r.address[:12], d_wgnk=round(r.d_wgnk, 2), model=round(r.model_usd, 3), refv=round(refv, 3), ratio=round(abs(r.model_usd) / refv, 3) if refv else None,
                     n_legs=r.n_legs, pool_w=round(r.pool_w, 1), n_mov=r.n_movers, used=";".join(u[:10] for u in used), n_used=len(used),
                     to_builders=round(to_builders, 4), bshare=round(to_builders / abs(r.model_usd), 3) if abs(r.model_usd) > 0 else 0, v3=r.v3, tx_from_is_used=r.tx_from in used, tx_from_is_addr=r.tx_from == r.address))
o = pd.DataFrame(rows)
o.to_csv("/out/via_rows.csv", index=False)
print(len(o), "via rows; third-party money summed:", o.model.abs().sum())
print("== payer money went (partly) to builders/fee recipient:")
print(o[o.to_builders > 0].sort_values("to_builders", ascending=False).to_string())
print("== ratio outliers (model vs ref value) <0.8 or >1.25, |gap|>0.5:")
x = o[((o.ratio < 0.8) | (o.ratio > 1.25)) & ((o.model.abs() - o.refv).abs() > 0.5)]
print(x.sort_values("refv", ascending=False).to_string())
print("== used third party frequency:")
print(o.used.value_counts().head(40).to_string())
