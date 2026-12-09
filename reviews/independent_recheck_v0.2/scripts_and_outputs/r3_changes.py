import pandas as pd, json
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 80); pd.set_option("display.max_colwidth", 70)
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address"); n = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
r2 = pd.read_csv("/out/r3_round2_register.csv").set_index("payee_eth_address"); g = pd.read_csv("/out/r3_grouped_register.csv").set_index("payee_eth_address")
mine = pd.read_csv("/out/r3_my_register.csv").set_index("address")
ch = pd.read_csv("/v/02_work_v0.2/registers/changes_vs_v0.1.csv"); why = pd.read_csv("/v/02_work_v0.2/registers/change_reasons.csv").set_index("address")
PAY = ("gnk", "usdt", "usdc", "dai", "eth")
cells = [(a, int(v[1]), k.upper(), float(b.at[a, f"{v}_{k}"]), float(mine.at[a, f"{v}_{k}"])) for a in n.index for v in ("v1", "v2", "v3") for k in PAY if abs(float(b.at[a, f"{v}_{k}"]) - float(mine.at[a, f"{v}_{k}"])) > 1e-9]
m = pd.DataFrame(cells, columns=["payee_eth_address", "option", "currency", "was", "my_now"])
j = m.merge(ch, on=["payee_eth_address", "option", "currency"], how="outer", indicator=True)
print("cells where MY recompute differs from published v0.1:", len(m), "payees:", m.payee_eth_address.nunique(), "| changes_vs_v0.1.csv:", len(ch), ch.payee_eth_address.nunique(), "| not in both:", int((j._merge != "both").sum()),
      "| v0.1 value mismatch:", int(((j.was - j["v0.1"]).abs() > 1e-9).sum()), "| new value differs from mine > 1e-6:", int(((j.my_now - j["v0.2"]).abs() > 1e-6).sum()), "| change column wrong:", int(((j["v0.2"] - j["v0.1"] - j.change).abs() > 1e-9).sum()))
print("payees without reason:", sorted(set(m.payee_eth_address) - set(why.index)), "| reasons for unchanged payees:", sorted(set(why.index) - set(m.payee_eth_address)), "| empty reason/thesis:", int(ch.reason.isna().sum() + ch.thesis.isna().sum()))
print("address sets identical v0.1/v0.2:", set(b.index) == set(n.index))
# round-2 register vs grouped tag vs new (payout columns)
def diff(x, y):
    return {(a, v, k) for a in x.index for v in ("v1", "v2", "v3") for k in PAY if abs(float(x.at[a, f"{v}_{k}"]) - float(y.at[a, f"{v}_{k}"])) > 1e-9}
d1 = diff(r2, g); d2 = diff(g, n); d0 = diff(b, r2)
print("round-2 register (0c20716) vs v0.1:", len(d0), "cells,", len({a for a, _, _ in d0}), "payees | round-2 vs grouped tag:", len(d1), sorted({a for a, _, _ in d1}), "| grouped tag vs final:", len(d2), "cells,", len({a for a, _, _ in d2}), "payees")
print("B-1 payees overlap with the 55 of round 2:", sorted({a for a, _, _ in d2} & {a for a, _, _ in d0}))
# theses vs my classification of the cause
cause = {}
for a in set(m.payee_eth_address):
    c = []
    if any(x[0] == a for x in d0): c.append("accounting(round1-2)")
    if any(x[0] == a for x in d2): c.append("ungrouping")
    cause[a] = "+".join(c)
t = pd.DataFrame({"thesis": why.thesis, "cause": pd.Series(cause)})
print(pd.crosstab(t.thesis, t.cause))
