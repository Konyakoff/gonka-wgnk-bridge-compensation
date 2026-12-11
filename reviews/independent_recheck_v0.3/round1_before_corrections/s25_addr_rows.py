"""Офлайн: все строки модели по адресу + кто отправитель транзакций.  usage: s25_addr_rows.py 0x.. [0x..]"""
import sys, json
import pandas as pd
W = "/v3/01_external_review/independent_review/work_base"
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 120)
dl = pd.read_parquet(f"{W}/model/parquet/tx_deltas_windows.parquet")
for a in sys.argv[1:]:
    g = dl[dl.address.str.startswith(a)]
    print("\n##", a, "rows", len(g), "tx_from:", g.tx_from.value_counts().to_dict(), "tx_to:", g.tx_to.value_counts().head(4).to_dict())
    print(g.sort_values("block")[["tx_hash", "block", "win", "d_wgnk", "d_usd", "tokens", "is_lp_tx", "via_third_party", "valued_how", "tx_from"]].head(40).to_string())
