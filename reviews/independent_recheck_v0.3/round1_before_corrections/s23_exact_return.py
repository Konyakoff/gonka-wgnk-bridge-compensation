"""Класс претензии 1, узкий признак: платёж Y→X после перевода WGNK X→Y, равный выручке Y от продажи (точное совпадение суммы),
и зеркальный: платёж Y→X ДО покупки X с последующей передачей купленных WGNK Y (покупка на чужие деньги)."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
import pandas as pd
R = "/v3/01_external_review/independent_review"; W = R + "/work_base"
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 90)
p = pd.read_csv(R + "/s21_pairs_money.csv")
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
pt = pd.read_parquet(f"{W}/model/parquet/payees.parquet").set_index("entity")
out = []
for r in p.itertuples():
    x, y = r._1, r.to
    ysell = dl[(dl.address == y) & (dl.d_usd > 0.01) & (dl.block >= r.first_block)]
    xbuy = dl[(dl.address == x) & (dl.d_usd < -0.01) & (dl.block <= r.first_block)]
    for tx, blk, tok, amt in json.loads(r.counter_after):
        for s in ysell.itertuples():
            t = json.loads(s.tokens)
            for k, v in t.items():
                if v > 0 and abs(v - amt) <= 0.005 * amt and s.block <= blk:
                    out.append({"kind": "return_of_proceeds", "X": x, "Y": y, "pay_tx": tx, "pay_block": blk, "token": tok, "amount": amt, "match_tx": s.tx_hash, "match_amount": v, "wgnk_X_to_Y": r.wgnk})
        cum = ysell[ysell.block <= blk].d_usd.sum()
        if tok in ("USDT", "USDC", "DAI") and cum > 0 and abs(cum - amt) <= 0.005 * amt and len(ysell[ysell.block <= blk]) > 1:
            out.append({"kind": "return_of_total_proceeds", "X": x, "Y": y, "pay_tx": tx, "pay_block": blk, "token": tok, "amount": amt, "match_tx": "sum", "match_amount": cum, "wgnk_X_to_Y": r.wgnk})
o = pd.DataFrame(out)
print(o.to_string() if len(o) else "none")
o.to_csv(R + "/s23_exact_return.csv", index=False)
# зеркальный случай: X получил деньги от Y до покупки, купил, передал WGNK Y
pp = pd.read_csv(R + "/s21_pairs_money.csv")
m = pp[(pp.counter_before_usd >= 1) & (pp.from_netA + pp.from_netB > 1)]
print("\nprefunded purchase candidates (Y paid X before; X bought; X sent WGNK to Y; X has net spend):")
print(m[["from", "to", "wgnk", "first_block", "from_netA", "from_netB", "from_v1", "from_v3", "to_v1", "to_v3", "counter_before_usd", "along_usd"]].to_string())
