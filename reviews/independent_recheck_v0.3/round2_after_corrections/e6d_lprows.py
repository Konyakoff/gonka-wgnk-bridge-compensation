import sys, json, gzip, collections; sys.path.insert(0, "/out")
import pandas as pd
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 80)
W = "/data/v0.3_corrections/02_work_v0.3/"
U = pd.read_csv(W + "model/critique/unattributed_money.csv", keep_default_na=False); J = pd.read_csv(W + "model/tx_deltas_windows.csv", keep_default_na=False)
x = U[U.is_lp_tx.astype(str) == "True"].copy()
x["journal_parties"] = [";".join(a[:8] + ":" + str(round(d, 2)) for a, d in J[J.tx_hash == h][["address", "d_usd"]].itertuples(index=False)) for h in x.tx_hash]
print(x[["tx_hash", "block", "address", "kind", "d_usd", "tokens", "journal_parties"]].to_string())
print("sum by kind:", x.groupby("kind").d_usd.agg(["size", "sum"]).round(4).to_dict("index"))
pre = json.load(gzip.open(W + "data/raw/eth/v4_swaps_before_attack.json.gz")); sw = pd.read_parquet(W + "data/raw/db/swaps.parquet")
t3 = set(sw[(sw.block_number < 26443607) & (sw.block_number >= 26436207) & (sw.pool_version == "v3")].tx_hash.str.lower())
u_arb = sum(abs(int(s["amount0"])) / 1e18 * s["eth_usd"] for s in pre["swaps"] if s["tx_hash"] in t3); u_all = sum(abs(int(s["amount0"])) / 1e18 * s["eth_usd"] for s in pre["swaps"])
print("v4 pre-attack swaps: USD volume", round(u_all, 2), "| in transactions that also swap in a v3 WGNK pool:", round(u_arb, 2), f"({u_arb / u_all:.1%})")
