import pandas as pd
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv", dtype=str).set_index("payee_eth_address"); c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv", dtype=str).set_index("payee_eth_address")
ev = set(pd.read_csv("/v/01_external_review/evidence/tz1_to_tz6_diff.csv").address)
print("columns equal:", list(b.columns) == list(c.columns))
diffcols = {}
for a in b.index:
    if a in ev: continue
    for col in b.columns:
        x, y = b.loc[a, col], c.loc[a, col]
        if str(x) != str(y):
            try:
                if abs(float(x) - float(y)) < 1e-9: continue
            except Exception: pass
            diffcols.setdefault(col, []).append((a, x, y))
print("differences in rows of UNCHANGED payees (beyond 1e-9 float noise):")
for k, v in diffcols.items(): print(k, len(v), v[:3])
sb = pd.read_csv("/v/00_baseline_v0.1/registers/register.csv", dtype=str).set_index("payee_eth_address"); sc = pd.read_csv("/v/02_work_v0.2/registers/register.csv", dtype=str).set_index("payee_eth_address")
print("simple register rows", len(sb), len(sc), "only in base", set(sb.index) - set(sc.index), "only in cand", set(sc.index) - set(sb.index))
n = 0
for a in sb.index.intersection(sc.index):
    if a in ev: continue
    for col in sb.columns:
        if str(sb.loc[a, col]) != str(sc.loc[a, col]):
            try:
                if abs(float(sb.loc[a, col]) - float(sc.loc[a, col])) < 1e-9: continue
            except Exception: pass
            n += 1; print(a, col, sb.loc[a, col], sc.loc[a, col]) if n < 10 else None
print("simple register diffs for unchanged payees:", n)
