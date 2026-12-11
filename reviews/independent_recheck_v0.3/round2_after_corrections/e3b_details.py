import pandas as pd, math, json
W = "/data/v0.3_corrections/02_work_v0.3/"; B = "/data/v0.3_corrections/00_baseline_v0.2/"
b = pd.read_csv(B + "registers/register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address"); n = pd.read_csv(W + "registers/register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
ch = pd.read_csv(W + "registers/changes_vs_v0.2.csv"); listed = set(ch.payee_eth_address)
a = "0x5ec2ea4ecfa01e864c3c115c96613e93d99adaa7"
for c in n.columns:
    if c in b.columns and b.at[a, c] != n.at[a, c]: print(a[:10], c, b.at[a, c], "->", n.at[a, c])
# string-level comparison of all common columns, for addresses not among the 19
cols = [c for c in n.columns if c in b.columns]
pay = [f"{v}_{k}" for v in ("v1", "v2", "v3") for k in ("gnk", "usdt", "usdc", "dai", "eth")]; units = [c for c in cols if c.endswith(("_ngonka", "_units", "_wei"))]
out = {}
for c in cols:
    d = [x for x in n.index if b.at[x, c] != n.at[x, c]]
    if d: out[c] = (len(d), len([x for x in d if x not in listed]))
print("columns differing as text: column -> (rows, rows outside the 19 addresses):", out)
print("payout columns: rows outside the 19 that differ as text:", {c: [x for x in n.index if x not in listed and b.at[x, c] != n.at[x, c]] for c in pay if any(x not in listed and b.at[x, c] != n.at[x, c] for x in n.index)})
print("unit columns: rows outside the 19 that differ:", {c: [x for x in n.index if x not in listed and b.at[x, c] != n.at[x, c]] for c in units if any(x not in listed and b.at[x, c] != n.at[x, c] for x in n.index)})
for c in ("payee_address_kind", "payee_is_contract", "category", "gonka_address", "gonka_address_status", "gonka_key_already_signed", "traded_after_warning", "owner_group", "group_size", "all_addresses", "gnk_native_gonka_address", "payee_eth_address_checksum"):
    d = [(x, b.at[x, c], n.at[x, c]) for x in n.index if b.at[x, c] != n.at[x, c]]
    if d: print(c, d)
# value_usd = gnk*p0 + money
p0 = json.load(open("/out/my_params_v03.json"))["p0"]; eth = json.load(open(W + "data/raw/return.json"))["eth_usd_now"]
mx = 0
for x in n.index:
    for v in ("v1", "v2", "v3"):
        val = float(n.at[x, f"{v}_gnk"]) * p0 + float(n.at[x, f"{v}_usdt"]) + float(n.at[x, f"{v}_usdc"]) + float(n.at[x, f"{v}_dai"]) + float(n.at[x, f"{v}_eth"]) * eth
        mx = max(mx, abs(val - float(n.at[x, f"{v}_value_usd"])))
print("max |value_usd - (gnk*p0 + money)|:", mx)
for v in ("v1", "v2", "v3"):
    print(v, {k: (math.fsum(float(x) for x in b.loc[b[f"{v}_paid"] == "True", f"{v}_{k}"]) == math.fsum(float(x) for x in n.loc[n[f"{v}_paid"] == "True", f"{v}_{k}"])) for k in ("usdc", "eth", "dai")}, "exact sums equal (order-independent)")
