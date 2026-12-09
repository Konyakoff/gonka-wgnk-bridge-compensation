import pandas as pd, json
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 46)
b = pd.read_csv("/v/00_baseline_v0.1/registers/register_detailed.csv").set_index("payee_eth_address"); c = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
cols = ["owner_group", "group_size", "category", "net_a_usd", "net_b_usd", "phi_option2", "v2_usdt", "v2_usdc", "v2_eth", "v3_usdt", "v3_usdc", "v3_eth", "v3_gnk", "v3_paid"]
for a in ("0xb2423de403f9944cde3799daff8ed2f6d78f8e76", "0xf7c99bdbdbde5a179d78b0fb9c72932348ccfb68", "0x437a7520c38d794cf9d5fbe01ae4ea99d04d55d8", "0x115d27453a4f8283ac18100aed0ca694fada1717", "0x1ad29e2ee41d850929431638b13efe57d79e64f7", "0x024860b646a1221a802df406f8a6acadd2c37622", "0xd0162a989355b507f696feec3b835f073fe092d3"):
    print(a); print(c.loc[a, cols].to_dict())
for v in ("v1", "v2", "v3"):
    print(v, "newly paid:", list(c[(c[f"{v}_paid"]) & (~b[f"{v}_paid"])].index), "\n   no longer paid:", list(c[(~c[f"{v}_paid"]) & (b[f"{v}_paid"])].index))
# group structure changes
print("group changes:", [(a, b.loc[a, "owner_group"][:10], c.loc[a, "owner_group"][:10]) for a in c.index if b.loc[a, "owner_group"] != c.loc[a, "owner_group"]])
print("category changes:", [(a[:12], b.loc[a, "category"], c.loc[a, "category"]) for a in c.index if b.loc[a, "category"] != c.loc[a, "category"]])
# exclusions by reason in c5
d = pd.read_parquet("/work/c5/model/parquet/tx_deltas.parquet")
ex = []
for r in d[d.via_detail.notna()].itertuples():
    det = json.loads(r.via_detail)
    for e in det.get("excluded", []): ex.append((r.tx_hash, r.address, e[0], e[1], e[2], e[3]))
    if det.get("replaced_by"): ex.append((r.tx_hash, r.address, "", det.get("was_usd"), "", "replaced_by:" + det["replaced_by"]))
e = pd.DataFrame(ex, columns=["tx", "address", "who", "usd", "cur", "why"])
print(e.groupby("why").agg(n=("tx", "count"), txs=("tx", "nunique"), usd=("usd", lambda s: round(s.abs().sum(), 2))).to_string())
t = e[e.why.isin(["tip_only", "gas_refund"])]
print(t.to_string())
