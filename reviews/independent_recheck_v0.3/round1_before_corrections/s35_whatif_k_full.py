"""Что если: K по рынку (k_pool) со всеми сделками v4 окна Б — три пропущенные транзакции (претензия 2) + сделки в пулах v4 с токеном без цены
(AURS, UDS), оценённые по цене ближайшей по времени сделки в пулах v3. Код модели не меняется: обёртка над pool_legs в comp_variants."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
from lib_whatif import *
import numpy as np
T1 = 26445519
ch = pd.read_csv(R / "s13_v4_swaps_chain.csv")
USDT, USDC, Z = "0xdac17f958d2ee523a2206206994597c13d831ec7", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "0x" + "0" * 40
un = ch[(ch.win == "B") & ~ch.other.isin([USDT, USDC, Z])].copy()
sw = pd.read_parquet(R / "work_base/raw/db/swaps.parquet"); sw = sw[(sw.block_number > T1) & (sw.pool_version == "v3")]
sb, sp = sw.block_number.values, sw.price_usdt.astype(float).values
un["price"] = [float(sp[np.argmin(np.abs(sb - b))]) for b in un.block]
un["usd"] = un.wgnk.abs() * un.price
print("unpriced v4 legs in window B:", len(un), "WGNK", round(un.wgnk.abs().sum(), 3), "USD at nearest v3 price", round(un.usd.sum(), 4))
un[["tx", "block", "pool", "other", "wgnk", "price", "usd"]].to_csv(R / "s35_unpriced_legs_B.csv", index=False)
orig = comp_variants.pool_legs
def legs(d):
    out = orig(d)
    out["_rows"] = out["_rows"] + [{"tx_hash": r.tx, "block": int(r.block), "sign": 1 if r.wgnk > 0 else -1, "usd": float(r.usd), "wgnk": abs(float(r.wgnk)), "version": "v4-unpriced"} for r in un.itertuples()]
    return out
comp_variants.pool_legs = legs
work = R / "work_kfull"
import shutil
if work.exists(): shutil.rmtree(work)
work.mkdir(); (work / "raw").symlink_to(R / "work_c2" / "raw", target_is_directory=True)
P = Paths(work); exploit_model.build(P); s = comp_variants.compute(P)
sb_ = json.load(open(R / "work_base/model/comp3.json"))
print("k_pool base", sb_["k_pool"]["ladder"], "→ with missed txs + unpriced legs", s["k_pool"]["ladder"])
d = diff(work, s, "s35_kfull")
pd.set_option("display.width", 250); pd.set_option("display.float_format", lambda v: f"{v:.9f}")
print(d[["address", "v2_usdt_was", "v2_usdt_now", "v2_change_usd"]].to_string())
