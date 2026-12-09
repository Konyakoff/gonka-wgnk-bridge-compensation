import pandas as pd, math
from decimal import Decimal
d = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv", dtype=str); s = pd.read_csv("/v/02_work_v0.2/registers/register.csv", dtype=str).set_index("payee_eth_address")
bad = 0; up = 0
for _, r in d.iterrows():
    for v in ("v1", "v2", "v3"):
        for col, ucol, dec, keep in ((f"{v}_eth", f"{v}_eth_wei", 18, 9), (f"{v}_dai", f"{v}_dai_wei", 18, 9), (f"{v}_usdc", f"{v}_usdc_units", 6, 6), (f"{v}_usdt", f"{v}_usdt_units", 6, 6), (f"{v}_gnk", f"{v}_gnk_ngonka", 9, 9)):
            x = Decimal(r[col]); u = int(r[ucol]); fl = int(x * (10 ** keep)) * 10 ** (dec - keep)
            if u != fl and abs(u - fl) > 10 ** (dec - keep): bad += 1; print("unit mismatch", r.payee_eth_address, col, r[col], u, fl)
            elif u != fl: up += 1
    a = r.payee_eth_address
    if a in s.index:
        for n, v in ((1, "v1"), (2, "v2"), (3, "v3")):
            for k, dd in (("gnk", 6), ("usdt", 6), ("usdc", 6), ("dai", 6), ("eth", 9)):
                x = Decimal(r[f"{v}_{k}"]); y = Decimal(s.loc[a, f"option{n}_{k}"])
                if y > x + Decimal("1e-12"): up += 0
print("unit mismatches >1 unit:", bad, "| off-by-one-unit (float floor):", up)
a = "0x3ee18b2214aff97000d974cf647e7c347e8fa585"
print(d[d.payee_eth_address == a][["v1_eth","v1_eth_wei","v2_eth","v2_eth_wei","v3_eth","v3_eth_wei","v2_usdt","v2_usdt_units"]].T)
print(s.loc[a, ["option1_eth","option2_eth","option3_eth"]])
# how many register.csv cells are rounded UP above the exact amount
cnt = 0; tot = 0
dd_ = d.set_index("payee_eth_address")
for a, r in s.iterrows():
    for n, v in ((1, "v1"), (2, "v2"), (3, "v3")):
        for k in ("gnk", "usdt", "usdc", "dai", "eth"):
            x = Decimal(dd_.loc[a, f"{v}_{k}"]); y = Decimal(r[f"option{n}_{k}"]); tot += 1
            if y > x: cnt += 1
print("register.csv cells rounded up above exact value:", cnt, "of", tot)
