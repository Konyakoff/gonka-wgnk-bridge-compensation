"""Cause of the differences in base units at five liquidity providers: my exact position amounts, the package's
floating-point amounts (model/lp_positions.csv) and the amounts of the chain-state re-check of v0.1
(reviews/lp_recheck/lp_recompute.json.gz, integer arithmetic of the pool contracts, read from the chain on 23 Nov 2026)."""
import json, gzip, pickle, collections
from fractions import Fraction as F
from decimal import Decimal
import pandas as pd
pos = pickle.load(open("/out/my_lp_positions.pkl","rb"))
pk = pd.read_csv("/repo/model/lp_positions.csv", keep_default_na=False, dtype=str)
pm = {(r.pos, r.state): r for r in pk.itertuples()}
lr = {p["pos"].split("|")[-1]: p for p in json.load(gzip.open("/repo/reviews/lp_recheck/lp_recompute.json.gz"))["positions"]}
OWN = ["0x17202376885264105471e8d443786bd6d49ec112","0x20e63816e5704a2c05f7fc7cccd056dd554d7583","0x244186297b43ba43c92d68efe78c04170fbc0b10","0x6c07e00cc3847b687fbde78baa184c5098116c51","0x94f54486593069fd969737889f957b4b8be4fbfb"]
fx = lambda x: F(Decimal(str(x)))
tot = collections.defaultdict(lambda: collections.defaultdict(F)); n=0; mx=F(0)
for r in pos:
    o = r["owner"]
    if r["state"] != "snap": continue
    p = pm.get((r["pos"], "snap")); c = lr.get(r["pos"])
    if c and "snap" not in c["states"]: c = None
    cw = fx(c["states"]["snap"]["mine"]["wgnk"]) if c else None; cm = fx(c["states"]["snap"]["mine"]["money_amount"]) if c else None
    if c and (r["wgnk"] or cw):
        n += 1; mx = max(mx, abs(r["wgnk"] - cw))
    if o in OWN:
        tot[o]["mine_w"] += r["wgnk"]; tot[o]["pkg_w"] += fx(p.wgnk); tot[o]["chain_w"] += cw if cw is not None else 0
        tot[o]["mine_m"] += r["money_amount"]; tot[o]["pkg_m"] += fx(p.money_amount); tot[o]["chain_m"] += cm if cm is not None else 0
        if r["wgnk"] or r["money_amount"]:
            print(f"  {o[:10]} {r['pos'][-14:]:>14} {r['money_token']:>5} L={r['liquidity']}: WGNK mine {float(r['wgnk']):.9f} pkg {float(fx(p.wgnk)):.9f} chain-recheck {float(cw):.9f} | mine-pkg {float(r['wgnk']-fx(p.wgnk)):+.3e} mine-chain {float(r['wgnk']-cw):+.3e} || money mine {float(r['money_amount']):.9f} pkg {float(fx(p.money_amount)):.9f} chain {float(cm):.9f} | mine-pkg {float(r['money_amount']-fx(p.money_amount)):+.3e} mine-chain {float(r['money_amount']-cm):+.3e}")
print("positions with WGNK at the snapshot compared with the chain re-check:", n, "| largest |mine - chain re-check|, WGNK:", float(mx))
for o in OWN:
    t = tot[o]; print(o, "snapshot WGNK in positions: mine-pkg %+.3e, mine-chain %+.3e | money: mine-pkg %+.3e, mine-chain %+.3e" % (float(t["mine_w"]-t["pkg_w"]), float(t["mine_w"]-t["chain_w"]), float(t["mine_m"]-t["pkg_m"]), float(t["mine_m"]-t["chain_m"])))
