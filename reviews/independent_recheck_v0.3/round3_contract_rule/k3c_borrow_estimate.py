#!/usr/bin/env python3
"""k3c: Ammalgam pair — what the split of the pair's amount would be if the borrowed liquidity were taken into account.
Inputs: k3a_ammalgam.json (my rebuild of the six tokens at the snapshot) and the pair's amounts before the rule.
No network. Estimate: the debt token BORROW_L is counted one-to-one against the deposit token DEPOSIT_L (interest index
ignored: sqrt(reserveX*reserveY) differs from DEPOSIT_L - BORROW_L by 0.2 %)."""
import csv, json, math, os
from fractions import Fraction as F
HERE = os.path.dirname(os.path.abspath(__file__))
P0 = 0.1427372322301924
am = json.load(open(f"{HERE}/k3a_ammalgam.json"))["tokens"]
dep, bor = {k: int(v) for k, v in am["DEPOSIT_L"]["holders_snap"].items()}, {k: int(v) for k, v in am["BORROW_L"]["holders_snap"].items()}
D, B = sum(dep.values()), sum(bor.values())
print("DEPOSIT_L total", D, "BORROW_L total", B, f"borrowed share of deposits {B / D:.6%}", "| net (D - B)", D - B, "| sqrt(reserves) = sqrt(2892400789834*414534632) =", round(math.sqrt(2892400789834 * 414534632)))
pair = "0xd0162a989355b507f696feec3b835f073fe092d3"
old = {r["payee_eth_address"]: r for r in csv.DictReader(open(f"{HERE}/before_register_detailed.csv"))}[pair]
net = {k: dep.get(k, 0) - bor.get(k, 0) for k in dep}
print("\nholder                                      | DEPOSIT_L share | share net of own BORROW_L")
for k in dep:
    print(f"{k} | {dep[k] / D:.9%} | {net[k] / (D - B):.9%}")
safe, big = "0x74eb970cb623634168904a92ca4c54d2d25a6e64", "0x57fb054732068abc075e72b26b8ace60c1d28dcf"
print("\nper option: amount of the Safe (0.03 % holder) by DEPOSIT_L shares (as in the register) vs net of the borrowed liquidity")
for v in ("v1", "v2", "v3"):
    g, us = float(old[f"{v}_gnk"]), float(old[f"{v}_usdt"])
    a_g, a_u = g * dep[safe] / D, us * dep[safe] / D
    b_g, b_u = g * net[safe] / (D - B), us * net[safe] / (D - B)
    print(f"  {v}: pair amount {g:.9f} WGNK + {us:.6f} USDT | register: {a_g:.9f} WGNK + {a_u:.6f} USDT | net of borrow: {b_g:.9f} WGNK + {b_u:.6f} USDT | "
          f"difference {b_g - a_g:+.9f} WGNK ({(b_g - a_g) * P0:+.4f} USD) {b_u - a_u:+.6f} USDT; total {(b_g - a_g) * P0 + b_u - a_u:+.4f} USD (the same amount with the opposite sign for {big[:10]}…)")
fz = {k: int(v) for k, v in am["DEPOSIT_L"]["holders_freeze"].items()}
Dz = sum(fz.values())
print("\nshares at the data freeze:", {k[:10]: f"{v / Dz:.9%}" for k, v in fz.items()}, "| change of the Safe's share:", f"{fz[safe] / Dz - dep[safe] / D:+.9%}")
for v, b_loss in (("v2", 47.495032000000066 * 0.17646975346042376), ("v3", 47.495032000000066)):
    print(f"  {v}: part of the pair's USDT amount that comes from window B = {b_loss:.6f}; with freeze shares instead of snapshot shares the Safe would get {b_loss * (fz[safe] / Dz - dep[safe] / D):+.6f} USDT")
print("  window A part (113.810904 USDT): shares during window A lie between the two; upper bound of the shift", f"{113.810904 * (fz[safe] / Dz - dep[safe] / D):+.6f} USDT")
