"""Dump the rows of the package's transfer log that touch the C-27 contract (all blocks) as CSV to stdout. Run in the pandas container."""
import sys
import pandas as pd
C = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"
df = pd.read_parquet("/v4/02_work_v0.4/data/raw/eth/wgnk_transfers.parquet")
d = df[(df.from_addr.str.lower() == C) | (df.to_addr.str.lower() == C)].sort_values(["block_number", "log_index"])
d[["block_number", "time", "tx_hash", "log_index", "from_addr", "to_addr", "value_raw"]].to_csv(sys.stdout, index=False)
