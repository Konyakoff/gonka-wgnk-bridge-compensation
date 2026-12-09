import pandas as pd
from decimal import Decimal
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv", dtype=str).set_index("payee_eth_address"); c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv", dtype=str).set_index("payee_eth_address")
changed = set(pd.read_csv("/v/02_work_v0.2/diff/was_now.csv").address)
UC = [(f"{v}_{k}", f"{v}_{u}", dec, keep) for v in ("v1", "v2", "v3") for k, u, dec, keep in (("eth", "eth_wei", 18, 9), ("dai", "dai_wei", 18, 9), ("usdc", "usdc_units", 6, 6), ("usdt", "usdt_units", 6, 6), ("gnk", "gnk_ngonka", 9, 9))]
n = 0
for a in c.index:
    if a in changed or c.loc[a, "group_size"] == "1": continue
    for col, ucol, dec, keep in UC:
        if c.loc[a, ucol] != b.loc[a, ucol]:
            x = Decimal(c.loc[a, col]); fr = (x * 10 ** keep) % 1; n += 1
            print(a[:12], ucol, c.loc[a, col], "old", b.loc[a, ucol], "new", c.loc[a, ucol], "frac of unit", float(fr), "same float as v0.1:", b.loc[a, col] == c.loc[a, col])
print(n)
# changed payees: any new cell where rounding-up window matters (frac > 0.995)
m = 0
for a in c.index:
    for col, ucol, dec, keep in UC:
        x = Decimal(c.loc[a, col]); fr = float((x * 10 ** keep) % 1)
        if x > 0 and 0.995 <= fr < 0.9999999: m += 1; print("window", a[:12], ucol, c.loc[a, col], c.loc[a, ucol], fr, "changed" if a in changed else "")
print("cells whose float value sits 0.5%..~0 below a unit boundary (rounded UP by the new rule):", m)
