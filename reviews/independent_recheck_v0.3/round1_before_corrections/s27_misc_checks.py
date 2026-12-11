"""Разные проверки по сырым данным: (1) переводы WGNK в блоках T0…снимок (попадают и в B0, и в сделки?); (2) владельцы позиций ликвидности:
смена владельца между снимком, T1 и T2; позиции у контрактов; (3) расходы на рассылку — пересчёт формулы и чисел рецензента (претензия 4)."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 80)
tr = pd.read_parquet(W + "/raw/eth/wgnk_transfers.parquet")
x = tr[(tr.block_number >= 26443607) & (tr.block_number <= 26443612)]
print("(1) WGNK transfers in blocks 26443607..26443612:", len(x))
print(x[["block_number", "tx_hash", "from_addr", "to_addr", "value_wgnk"]].to_string() if len(x) else "")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
print("   model rows in those blocks:", int(((dl.block >= 26443607) & (dl.block <= 26443612)).sum()))
# (2)
pos = pd.read_parquet(f"{W}/model/parquet/lp_positions.parquet")
pv = pos.pivot_table(index="pos", columns="state", values="owner", aggfunc="first")
pl = pos.pivot_table(index="pos", columns="state", values="liquidity", aggfunc=lambda s: int(s.iloc[0]))
ch = pv[(pv.nunique(axis=1) > 1)]
print("(2) positions:", len(pv), "owner differs between states:", len(ch))
m = ch.join(pl, rsuffix="_liq")
print(m.to_string())
code = json.load(open(W + "/raw/eth/payee_code.json"))["addresses"]
own = pos[(pos.wgnk + pos.money_usd) > 1e-6].groupby(["owner", "state"]).agg(w=("wgnk", "sum"), u=("money_usd", "sum")).reset_index()
own["kind"] = own.owner.map(lambda a: (code.get(a) or {}).get("kind") if isinstance(code.get(a), dict) else code.get(a))
print("   position owners by kind (state=snap):"); print(own[own.state == "snap"].groupby("kind", dropna=False).agg(n=("owner", "nunique"), w=("w", "sum"), u=("u", "sum")).to_string())
print("   owners with empty address:", int((pos.owner == "").sum()))
# (3)
s = json.load(open(W + "/model/comp3.json"))
ret = json.load(open(W + "/raw/return.json"))
gp, px = ret["gas_price_gwei"], s["eth_usd_now"]
print(f"(3) gas price {gp} gwei, ETH {px} USD; fee per Gonka tx in return.json: {[ (v or {}).get('fee_ngonka') for v in ret['gnk_txs'].values()]}")
reg = pd.read_csv("/v3/00_baseline_v0.2/registers/register_detailed.csv")
for v in ("v1", "v2", "v3"):
    y = s["variants"][v]
    n_w2 = int((reg[f"{v}_wgnk_v2_units"].astype(float) > 0).sum()); n_nat = int((reg[f"{v}_gnk_native_ngonka"].astype(float) > 0).sum())
    gas_model = (y["n_eth"] * 21000 + (y["n_token_transfers"] + 2) * 60000 + 3 * 350000)
    add = n_w2 * 60000
    print(f"   {v}: n_eth {y['n_eth']} n_token {y['n_token_transfers']} recipients_gnk {y['recipients_gnk']} | WGNK v2 payees {n_w2}, native payees {n_nat} | gas in model {gas_model} = {gas_model * gp * 1e-9:.10f} ETH = ${gas_model * gp * 1e-9 * px:.4f} (model: {y['gas_eth']:.10f} ETH ${y['gas_usd']:.4f})"
          f" | +WGNK v2 transfers {add} gas = {add * gp * 1e-9:.13f} ETH = ${add * gp * 1e-9 * px:.4f} | total ${(gas_model + add) * gp * 1e-9 * px:.4f} | top-up {y['cost_usd']:.2f} -> {y['cost_usd'] + add * gp * 1e-9 * px:.2f}")
