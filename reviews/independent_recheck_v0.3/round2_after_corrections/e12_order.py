import pandas as pd
W = "/data/v0.3_corrections/02_work_v0.3/"
n = pd.read_csv(W + "registers/register_detailed.csv")
print("register_detailed sorted by v3_value_usd descending:", bool((n.v3_value_usd.diff().dropna() <= 1e-12).all()), "| duplicate addresses:", int(n.payee_eth_address.duplicated().sum()))
for v in "123":
    o = pd.read_csv(W + f"registers/option_{v}_payouts.csv")
    print(f"option {v}: rank is 1..N: {list(o['rank']) == list(range(1, len(o) + 1))} | sorted by value_usd descending: {bool((o.value_usd.diff().dropna() <= 1e-12).all())} | duplicates: {int(o.payee_eth_address.duplicated().sum())} | rows with all units zero: {int(((o.wgnk_v2_units.astype(float) == 0) & (o.usdt_units == 0) & (o.usdc_units == 0) & (o.eth_wei.astype(float) == 0) & (o.gnk_native_ngonka == 0)).sum())}")
