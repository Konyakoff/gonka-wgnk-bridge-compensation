import sys, json, collections; sys.path.insert(0, "/out")
import pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 70)
W = "/data/v0.3_corrections/02_work_v0.3/"
U = pd.read_csv(W + "model/critique/unattributed_money.csv", keep_default_na=False); reg = pd.read_csv(W + "registers/register_detailed.csv").set_index("payee_eth_address")
J = pd.read_csv(W + "model/tx_deltas_windows.csv", keep_default_na=False)
U["abs"] = U.d_usd.abs()
for kind in ("other payer", "transaction sender, only paid"):
    x = U[U.kind == kind]; g = x.groupby("address").agg(n=("tx_hash", "size"), usd=("d_usd", "sum"), txs=("tx_hash", "first")).sort_values("usd").head(8)
    g["in_register"] = g.index.isin(reg.index); g["paid_v3"] = [bool(reg.at[a, "v3_paid"]) if a in reg.index else None for a in g.index]
    print(kind, len(x), "rows,", x.address.nunique(), "addresses, total", round(x.d_usd.sum(), 2)); print(g.to_string())
# for each 'only paid' row: who are the journal parties in the same transaction and was the money counted for them
x = U[U.kind.isin(["other payer", "transaction sender, only paid"])]
jt = J.groupby("tx_hash")
n_no_party = 0; unp = []
for r in x.itertuples():
    if r.tx_hash not in jt.groups: n_no_party += 1; unp.append((r.tx_hash, r.address, r.d_usd)); continue
print("rows 'only paid' in transactions with no journal row at all:", n_no_party, "sum usd:", round(sum(u[2] for u in unp), 2)); print(sorted(unp, key=lambda z: z[2])[:8])
# payers that are in the register with a payout: would the unattributed outflow matter for them?
p = x[x.address.isin(reg.index)].groupby("address").agg(n=("tx_hash", "size"), usd=("d_usd", "sum"))
p["v3_value_usd"] = [reg.at[a, "v3_value_usd"] for a in p.index]; p["v3_paid"] = [reg.at[a, "v3_paid"] for a in p.index]; p["category"] = [reg.at[a, "category"] for a in p.index]
print("only-paid addresses that are in the register:", len(p)); print(p.sort_values("usd").to_string())
