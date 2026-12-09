import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 50); pd.set_option("display.max_rows", 500)
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
n = o[~o.is_lp]
a = n[((n.d_wgnk <= -1) & (n.model_usd < -0.5)) | ((n.d_wgnk >= 1) & (n.model_usd > 0.5))].copy()
a["h"] = a.tx.str[:16]; a["v3"] = a.address.map(reg.v3_value_usd); a["cat"] = a.address.map(reg.category)
print(a[["h","block","win","address","d_wgnk","model_usd","model_tok","via","n_legs","n_movers","tx_from","v3","cat"]].round(3).to_string())
BOTS = ["0xf7c99bdbdbde5a179d78b0fb9c72932348ccfb68", "0x115d27453a4f8283ac18100aed0ca694fada1717", "0xeba0c31afa192c7921320598c8cc4506c0cfe6d1"]
for b in BOTS:
    g = o[o.address == b]
    print("\n", b, "rows", len(g), "tx_from set:", g.tx_from.value_counts().to_dict(), "tx_to:", g.tx_to.value_counts().head(3).to_dict())
    print(" net model usd A/B:", g[g.win == "A"].model_usd.sum(), g[g.win == "B"].model_usd.sum(), "wgnk net", g.d_wgnk.sum(), "register:", reg.loc[b, ["category","honest_wgnk","net_a_usd","net_b_usd","v3_value_usd","owner_group","group_size"]].to_dict())
    # all transfers of tracked money / WGNK between bot and EOAs (non-pool) across ALL txs in receipts (even those without model rows)
    cp = collections.defaultdict(lambda: collections.defaultdict(float))
    for h in D.txs:
        for kind, tok, f, to, amt, li in D.ledger(h):
            if kind == "erc20" and tok in ("USDT","USDC","DAI","WETH","WGNK") or tok == "ETH":
                if f == b: cp[to][tok] -= amt
                if to == b: cp[f][tok] += amt
    for c_, d_ in sorted(cp.items(), key=lambda kv: -sum(abs(x) for x in kv[1].values()))[:8]:
        print("   counterparty", c_, {k: round(v, 3) for k, v in d_.items()})
