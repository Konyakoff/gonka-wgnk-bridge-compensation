"""The five liquidity providers with base-unit differences and the two addresses with different info columns:
their values in the published v0.3, in rc1 and in this build (registers/register_detailed.csv)."""
import pandas as pd, pickle
from fractions import Fraction as F
B = {"v0.3": "<v0.3-dir>/registers/", "rc1": "<earlier-build-dir>/registers/", "rc2": "/repo/registers/"}
R = {k: pd.read_csv(p + "register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address") for k, p in B.items()}
mine = pickle.load(open("/out/my_register.pkl", "rb"))
LP = ["0x17202376885264105471e8d443786bd6d49ec112","0x20e63816e5704a2c05f7fc7cccd056dd554d7583","0x244186297b43ba43c92d68efe78c04170fbc0b10","0x6c07e00cc3847b687fbde78baa184c5098116c51","0x94f54486593069fd969737889f957b4b8be4fbfb"]
for a in LP:
    print(a)
    for v in ("v1","v2","v3"):
        for col, k in (("gnk_ngonka","gnk"),("usdt_units","USDT")):
            vals = {b: R[b].loc[a, f"{v}_{col}"] if a in R[b].index else "-" for b in B}
            print(f"   {v} {col:11} v0.3 {vals['v0.3']:>18} rc1 {vals['rc1']:>18} rc2 {vals['rc2']:>18} mine {mine[a]['calc'][v]['units'][k]:>18}")
    print("   lp_wgnk_before:", {b: R[b].loc[a, 'lp_wgnk_before'] for b in B}, "mine", float(mine[a]["lp_w"]))
for a in ["0x57fb054732068abc075e72b26b8ace60c1d28dcf","0x74eb970cb623634168904a92ca4c54d2d25a6e64"]:
    print(a)
    for b in B:
        if a not in R[b].index: print("  ", b, "absent"); continue
        r = R[b].loc[a]
        print("  ", b, {c: r[c] for c in ("category","phi_option2","b0_wallet_wgnk","lp_wgnk_before","honest_wgnk","net_a_usd","net_b_usd","traded_after_warning","contract_decision","via_contract_wgnk")})
        print("     ", {f"{v}_{c}": r[f"{v}_{c}"] for v in ("v1","v2","v3") for c in ("gnk_ngonka","usdt_units","usdc_units","eth_wei","paid")})
    d = mine[a]
    print("   mine", {k: (float(d[k]) if not isinstance(d[k], (str, bool)) else d[k]) for k in ("category","phi2","b0_wallet","lp_w","honest","net_a","net_b","has_b","via_wgnk")})
    print("     ", {f"{v}": d["calc"][v]["units"] for v in ("v1","v2","v3")})
