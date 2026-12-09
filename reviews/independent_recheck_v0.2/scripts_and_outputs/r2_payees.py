import pandas as pd, json
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 900)
w = pd.read_csv("/v/02_work_v0.2/diff/was_now.csv")
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address"); c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
o = pd.read_csv("/out/r2_scan_rows.csv")
# independent recomputation of the diff: all cells that differ between v0.1 and new register
cells = []
for a in sorted(set(b.index) | set(c.index)):
    for v in ("v1", "v2", "v3"):
        for k in ("gnk", "usdt", "usdc", "dai", "eth"):
            x = float(b.loc[a, f"{v}_{k}"]) if a in b.index else 0.0; y = float(c.loc[a, f"{v}_{k}"]) if a in c.index else 0.0
            if abs(x - y) > 1e-9: cells.append((a, v, k, x, y))
m = pd.DataFrame(cells, columns=["address", "option", "currency", "was", "now"])
print("cells differing v0.1 vs new register:", len(m), "payees:", m.address.nunique(), "| was_now.csv:", len(w), w.address.nunique())
j = m.merge(w, on=["address", "option", "currency"], how="outer", suffixes=("", "_f"), indicator=True)
print("cells not in both:", (j._merge != "both").sum(), "| value mismatch:", ((j.now - j.now_f).abs() > 1e-9).sum())
print("addresses in register:", len(b), len(c), "only base:", set(b.index) - set(c.index), "only new:", set(c.index) - set(b.index))
for v in ("v1", "v2", "v3"):
    print(v, "paid", int(b[f"{v}_paid"].sum()), "->", int(c[f"{v}_paid"].sum()), {k: (round(b[f"{v}_{k}"].sum(), 6), round(c[f"{v}_{k}"].sum(), 6)) for k in ("gnk", "usdt", "usdc", "dai", "eth")})
tag = w.groupby("address").tz.agg(lambda s: "+".join(sorted(set(s))))
piv = m.pivot_table(index="address", columns=["option", "currency"], values=["was", "now"], aggfunc="first")
out = []
for a, g in m.groupby("address"):
    d = {"a": a, "tz": tag.get(a), "grp": c.loc[a, "owner_group"][:10] if c.loc[a, "group_size"] > 1 else "", "cat": c.loc[a, "category"]}
    for v in ("v1", "v2", "v3"):
        s = "; ".join(f"{r.currency} {r.was:.9g}->{r.now:.9g}" for r in g[g.option == v].itertuples())
        d[v] = s
    out.append(d)
x = pd.DataFrame(out)
with open("/out/r2_payees.txt", "w") as f:
    for r in x.sort_values("tz").itertuples():
        f.write(f"{r.a} [{r.tz}] {r.cat} {('grp ' + r.grp) if r.grp else ''}\n   v1: {r.v1}\n   v2: {r.v2}\n   v3: {r.v3}\n")
print(x.tz.value_counts().to_string())
