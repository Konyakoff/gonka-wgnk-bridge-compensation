import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json
from pay import *
from lib import Data
D = Data(); px_snap = D.price(26443612)
for work, regp in (("cand", "/v/02_work_v0.2/registers/register_detailed.csv"), ("base", "/v/00_baseline_v0.1/registers/register_detailed.csv")):
    part = pd.read_parquet(f"/work/{work}/model/parquet/participants.parquet")
    pos = lp_part(work); kp = k_pool(work)
    res = payouts(model_rows(work), part, pos, px_snap, kp)
    reg = pd.read_csv(regp)
    g = reg.groupby("owner_group")[[f"{v}_{c}" for v in ("v1","v2","v3") for c in ("gnk","usdt","usdc","dai","eth")]].sum()
    bad = 0; mx = 0
    for e, row in g.iterrows():
        if e not in res: print("missing", e); continue
        for v in ("v1","v2","v3"):
            for c, k in (("gnk","gnk"),("usdt","USDT"),("usdc","USDC"),("dai","DAI"),("eth","ETH")):
                dlt = abs(row[f"{v}_{c}"] - res[e][v][k]); mx = max(mx, dlt)
                if dlt > 1e-6:
                    bad += 1
                    if bad < 15: print(work, e, v, c, row[f"{v}_{c}"], res[e][v][k])
    print(work, "owners", len(g), "mismatch cells", bad, "max diff", mx, "kpool", kp)
