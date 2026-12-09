import pandas as pd
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv"); c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv")
print(len(b), len(c), set(b.payee_eth_address) ^ set(c.payee_eth_address))
m = b.merge(c, on="payee_eth_address", suffixes=("_b", "_c"))
print("group changed:", (m.owner_group_b != m.owner_group_c).sum(), "all_addresses changed:", (m.all_addresses_b != m.all_addresses_c).sum())
print("honest changed:", ((m.honest_wgnk_b - m.honest_wgnk_c).abs() > 1e-9).sum(), "category changed:", (m.category_b != m.category_c).sum())
print(m[m.category_b != m.category_c][["payee_eth_address", "category_b", "category_c", "v3_value_usd_b", "v3_value_usd_c"]].to_string())
cols = [f"{v}_{k}" for v in ("v1","v2","v3") for k in ("gnk","usdt","usdc","dai","eth")]
diff = []
for _, r in m.iterrows():
    for k in cols:
        if abs(r[f"{k}_b"] - r[f"{k}_c"]) > 1e-9: diff.append((r.payee_eth_address, k, r[f"{k}_b"], r[f"{k}_c"]))
d = pd.DataFrame(diff, columns=["a","k","was","now"]); print(len(d), d.a.nunique())
ev = pd.read_csv("/v/01_external_review/evidence/tz1_to_tz6_diff.csv"); print("evidence rows", len(ev), ev.address.nunique(), set(d.a) ^ set(ev.address))
# paid flags
for v in ("v1","v2","v3"):
    print(v, "paid base", m[f"{v}_paid_b"].sum(), "cand", m[f"{v}_paid_c"].sum(), "newly paid", list(m[(~m[f"{v}_paid_b"]) & m[f"{v}_paid_c"]].payee_eth_address), "no longer", list(m[(m[f"{v}_paid_b"]) & ~m[f"{v}_paid_c"]].payee_eth_address))
tot = {k: (m[f"{k}_b"].sum(), m[f"{k}_c"].sum()) for k in cols}
for k, (x, y) in tot.items(): print(k, round(x, 6), round(y, 6), round(y - x, 6))
