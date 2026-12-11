"""Получатели выплат, похожие на сервис/посредника: (а) адресу отнесены деньги третьего лица (via_third_party), (б) транзакции с его участием
отправляли несколько разных адресов, (в) адрес — контракт. Плюс: 6909-событие и строка модели."""
import sys, json
import pandas as pd
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 60)
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet").set_index("entity")
reg = pd.read_csv("/v3/00_baseline_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
p0, EX = 0.1428805236181846, 1729.1468
g = dl.groupby("address").agg(rows=("tx_hash", "size"), senders=("tx_from", "nunique"), self_sent=("tx_from", lambda s: 0), via_rows=("via_third_party", lambda s: int(s.notna().sum())),
                              via_usd=("d_usd", "sum")).reset_index()
own = dl[dl.address == dl.tx_from].groupby("address").size()
g["self_sent"] = g.address.map(own).fillna(0).astype(int)
via = dl[dl.via_third_party.notna()].groupby("address").agg(via_spent=("d_usd", lambda s: float(-s[s < 0].sum())), via_recv=("d_usd", lambda s: float(s[s > 0].sum())), payers=("via_third_party", lambda s: ";".join(sorted(set(";".join(s).split(";")))[:3])))
g = g.set_index("address").join(via)
for v in ("v1", "v3"):
    g[f"{v}_money"] = [float(pt.at[a, f"{v}_money_usd"]) if a in pt.index else 0.0 for a in g.index]
    g[f"{v}_gnk"] = [float(pt.at[a, f"{v}_pay_gnk"]) if a in pt.index else 0.0 for a in g.index]
g["kind"] = [reg.at[a, "payee_address_kind"] if a in reg.index else None for a in g.index]
x = g[(g.v3_money > 0.01) & (g.via_spent > 0.01)].sort_values("v3_money", ascending=False)
print("payees with a money payout where the payer in the transaction was a third party:", len(x), "| v1 money", round(x.v1_money.sum(), 2), "v3 money", round(x.v3_money.sum(), 2), "| via_spent total", round(x.via_spent.sum(), 2))
print(x[["rows", "senders", "self_sent", "via_rows", "via_spent", "payers", "v1_money", "v3_money", "kind"]].head(25).round(2).to_string())
x.to_csv(R + "/s34_via_payees.csv")
y = g[((g.v3_money > 0.01) | (g.v3_gnk > 0.5)) & (g.senders >= 3) & (g.self_sent == 0)].sort_values("v3_money", ascending=False)
print("\npaid addresses that never sent their own transactions in the data set and were used by ≥3 different senders:", len(y))
print(y[["rows", "senders", "via_rows", "via_spent", "v1_money", "v3_money", "v1_gnk", "kind"]].round(3).to_string())
print("\n6909 fee tx in model:"); print(dl[dl.tx_hash == "0x40a825d2e91796da41295120becf4c218b178a5895531f81405cd73dbb7ee2da"][["address", "d_wgnk", "d_usd", "tokens", "valued_how"]].to_string())
