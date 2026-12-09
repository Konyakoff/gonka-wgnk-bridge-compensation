import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, copy
from pay import *
from lib import Data
D = Data(); px_snap = D.price(26443612)
part = pd.read_parquet("/work/cand/model/parquet/participants.parquet"); pos = lp_part("cand"); kp = k_pool("cand")
rows0 = model_rows("cand")
base = payouts(rows0, part, pos, px_snap, kp)
def show(tag, ents, res, ref=base):
    for e in ents:
        for v in ("v1", "v2", "v3"):
            a, b = ref.get(e, {}).get(v), res.get(e, {}).get(v)
            fmt = lambda p: " ".join(f"{k}={p[k]:.9f}" for k in ("gnk","USDT","USDC","DAI","ETH") if abs(p[k]) > 1e-12) if p else "-"
            print(f"  {tag} {e[:12]} {v}: now [{fmt(a)}] -> corrected [{fmt(b)}]")
def find(rows, tx_prefix, addr_prefix):
    return [r for r in rows if r["tx"].startswith(tx_prefix) and r["address"].startswith(addr_prefix)]
# F1 invisible purchase 0x2c84c67e
rows = copy.deepcopy(rows0)
for txp, usd in (("0xaece1ea8ae3a", 105.687454), ("0x6bee0f7815f4", 28.522197)):
    r = find(rows, txp, "0x2c84c67ef4")[0]; r["tok"] = {"USDT": -usd}; print("ts", r["ts"], k_of(r["ts"]))
show("F1", ["0x2c84c67ef47c83a0dda2ff9d399575cd14a8380b"], payouts(rows, part, pos, px_snap, kp))
# F2 private pools clustered with their owners
for owner, pool in (("0xb2423de403f9944cde3799daff8ed2f6d78f8e76", "0xf7c99bdbdbde5a179d78b0fb9c72932348ccfb68"), ("0x437a7520c38d794cf9d5fbe01ae4ea99d04d55d8", "0x115d27453a4f8283ac18100aed0ca694fada1717")):
    rows = copy.deepcopy(rows0)
    for r in rows:
        if r["entity"] == pool: r["entity"] = owner
    p2 = part[part.entity != pool]
    res = payouts(rows, p2, pos, px_snap, kp)
    print("  pool recorded:", {v: {k: round(x, 6) for k, x in base[pool][v].items() if abs(x) > 1e-9} for v in ("v3",)}, "net_b pool", base[pool]["net_b"], "owner net_b", base[owner]["net_b"], "combined", res[owner]["net_b"], "k", res[owner]["k"])
    show("F2", [owner], res)
# F3 0x1ad29e builder tip
rows = copy.deepcopy(rows0)
for r in find(rows, "0xe61caec1f1b4", "0x1ad29e2ee4"): r["tok"] = {}
show("F3", ["0x1ad29e2ee41d850929431638b13efe57d79e64f7"], payouts(rows, part, pos, px_snap, kp))
# F4 0x291d84 bundler refund
rows = copy.deepcopy(rows0)
for txp in ("0x8056dc3a75a1", "0xed7cda3bcac1"):
    for r in find(rows, txp, "0x291d846397"): print("   was", r["tok"]); r["tok"] = {}
show("F4", ["0x291d8463971a74ca5ab4e9f6b87896ad565b99e5"], payouts(rows, part, pos, px_snap, kp))
# F5 builder tips counted as purchase cost
rows = copy.deepcopy(rows0)
for txp, ap in (("0x76f6c92fcbcf", "0x0c0988e882"), ("0x7f0a26e7464b", "0x0c0988e882"), ("0xb02ad22ac6ae", "0x0c0988e882"), ("0x332530fc021f", "0xa243d7d2e2"), ("0xf3221e1a945d", "0xa243d7d2e2"), ("0x792d825920f3", "0x3ee18b2214"), ("0xfaf4ba710af7", "0x3ee18b2214")):
    for r in find(rows, txp, ap): print("   was", txp, ap, r["tok"]); r["tok"] = {}
# 0xb31958: only 0x076cb6's 0.005911156 WETH is purchase money, split pro rata by WGNK among the three receivers as the model does
tot = 47.941906499 + 819.522105671 + 2.610222705
for ap, w in (("0x0c0988e882", 47.941906499), ("0x111ac775b6", 819.522105671), ("0x1111115af6", 2.610222705)):
    for r in find(rows, "0xb319582dd191", ap): print("   was", ap, r["tok"]); r["tok"] = {"ETH": -0.005911156 * w / tot}
res = payouts(rows, part, pos, px_snap, kp)
show("F5", ["0x0c0988e882ceffff0f8da4a645759265d2ca51a5", "0x111ac775b6a84b4bbbaf8d9fb69441f9192c0e7a", "0xa243d7d2e2e7984511331dbbf2cf3acfe7dccc96", "0x3ee18b2214aff97000d974cf647e7c347e8fa585"], res)
# F6 0x4c6c61 valued at what was delivered (14.599005 stable) instead of pool leg 17.144753
rows = copy.deepcopy(rows0)
for r in find(rows, "0xeff9138e3855", "0x4c6c610f5a"): r["tok"] = {"USDT": 14.599005}
show("F6", ["0x4c6c610f5aaac7b0dbc389744d73de279d8877e0"], payouts(rows, part, pos, px_snap, kp))
# F7 0xfcabab full pool leg (38.855272) instead of pro-rata 37.844730
rows = copy.deepcopy(rows0)
for r in find(rows, "0xe1c13ce7ed4e", "0xfcabab61e6"): r["tok"] = {"USDT": -38.855272}
show("F7", ["0xfcabab61e617d76f91184db56168d33c91c924c1"], payouts(rows, part, pos, px_snap, kp))
print("eth price now", json.load(open("/work/cand/raw/return.json"))["eth_usd_now"])
