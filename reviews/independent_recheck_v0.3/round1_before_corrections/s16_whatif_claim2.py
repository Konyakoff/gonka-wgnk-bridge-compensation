"""Что если (претензия 2): в сырые данные добавлены три пропущенные транзакции со сделками v4 без перевода WGNK. Код модели не меняется."""
import sys, json, shutil, os
sys.path.insert(0, "/v3/01_external_review/independent_review")
from lib_whatif import *
src, dst = R / "work_base" / "raw", R / "work_c2" / "raw"
if (R / "work_c2").exists():
    shutil.rmtree(R / "work_c2")
shutil.copytree(src, dst)
add = json.load(open(R / "s14_claim2_missing_txs.json"))
for name, key in (("post_txs.json", "txs"), ("post_receipts.json", "rcs"), ("block_ts.json", "block_ts"), ("block_miner.json", "block_miner")):
    j = json.load(open(dst / "eth" / name)); j.update(add[key]); json.dump(j, open(dst / "eth" / name, "w"))
j = json.load(open(dst / "eth" / "post_internal.json")); j.update({h: [] for h in add["txs"]}); json.dump(j, open(dst / "eth" / "post_internal.json", "w"))
p = Paths(R / "work_c2")
exploit_model.build(p)
s = comp_variants.compute(p)
sb = json.load(open(R / "work_base" / "model" / "comp3.json"))
print("k_pool base:", sb["k_pool"]); print("k_pool new :", s["k_pool"])
d = diff(R / "work_c2", s, "s16_claim2")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.float_format", lambda v: f"{v:.9f}")
print(d.to_string())
# объём ног пулов в окне Б
from gonka_research.exploit_model import _load, pool_legs
for nm in ("work_base", "work_c2"):
    dd = _load(Paths(R / nm)); lr = pd.DataFrame([r for r in pool_legs(dd)["_rows"] if r["block"] > 26445519])
    print(nm, "legs in B:", len(lr), "usd:", round(lr.usd.sum(), 6), "by version:", lr.groupby("version").usd.sum().round(6).to_dict())
