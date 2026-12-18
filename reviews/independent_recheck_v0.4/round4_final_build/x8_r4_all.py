"""R4: every address whose money changed between rc1 and my rc2 while its phi of option 2 changed or it traded after
block 26,475,449 (the old end of window B); total money effect per option (USD; ETH at the price of the valuation)."""
import pickle, pandas as pd
mine = pickle.load(open("/out/my_register.pkl", "rb")); ETH = float(pickle.load(open("/out/my_payout_rc2.pkl", "rb"))["ETH_NOW"])
rc1 = pd.read_csv("<earlier-build-dir>/registers/register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
tot = {v: 0.0 for v in ("v1", "v2", "v3")}
for a, d in mine.items():
    if not d["active"] or a not in rc1.index: continue
    r = rc1.loc[a]
    if abs(float(r["phi_option2"]) - float(d["phi2"])) < 1e-12 and a not in ("0x1e215ecf2a1237796cf0bf04ac7382d088ad0275",): continue
    ch = {}
    for v in tot:
        old = sum(float(r[f"{v}_{c}"]) for c in ("usdt", "usdc", "dai")) + float(r[f"{v}_eth"]) * ETH; new = float(d["calc"][v]["money"])
        ch[v] = new - old; tot[v] += new - old
    print(a, "phi2 rc1", r["phi_option2"], "mine", float(d["phi2"]), {v: round(x, 6) for v, x in ch.items()})
print("total money change, USD:", {v: round(x, 6) for v, x in tot.items()})
