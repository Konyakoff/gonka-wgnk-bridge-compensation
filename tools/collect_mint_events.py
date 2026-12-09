#!/usr/bin/env python3
"""Fetch every WGNK mint event of the bridge contract from Etherscan (complete list, from the contract's deployment).

    ETHERSCAN_API_KEY=... python tools/collect_mint_events.py

Writes data/raw/eth/wgnk_mint_events.json.gz. Why: the mint events in data/raw/db/bridge_events.parquet come from the
author's database, whose sync started after the first two mints (28 May 2026); matching bridge requests to mints by request
id needs the complete list. Read-only; needs network and a (free) Etherscan API key.
"""
from __future__ import annotations

import gzip
import json
import os
import time
import urllib.parse
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
TOPIC_MINT = "0x6442a4f70e05dd24cec271c3b349fc9f1004f398824c44660ddf01298068f82b"    # topics: [event, epoch id, request id, recipient…]
FROM_BLOCK, TO_BLOCK = 25_080_000, 26_475_449


def main() -> int:
    key = os.environ["ETHERSCAN_API_KEY"]
    logs, frm = [], FROM_BLOCK
    while True:
        q = urllib.parse.urlencode({"chainid": 1, "module": "logs", "action": "getLogs", "address": WGNK, "fromBlock": frm, "toBlock": TO_BLOCK,
                                    "topic0": TOPIC_MINT, "apikey": key})
        r = json.loads(urllib.request.urlopen(f"https://api.etherscan.io/v2/api?{q}", timeout=60).read()).get("result")
        if not isinstance(r, list) or not r:
            break
        logs += r
        if len(r) < 1000:
            break
        frm = int(r[-1]["blockNumber"], 16)
        time.sleep(0.3)
    uniq = {(x["transactionHash"], x["logIndex"]): x for x in logs}
    rows = sorted(({"block": int(x["blockNumber"], 16), "ts": int(x["timeStamp"], 16), "tx_hash": x["transactionHash"],
                    "log_index": int(x["logIndex"], 16) if x["logIndex"] not in ("0x", "") else 0, "topics": x["topics"], "data": x["data"]} for x in uniq.values()),
                  key=lambda x: (x["block"], x["log_index"]))
    out = {"source": "Etherscan logs.getLogs, address WGNK, topic0 = mint event, blocks 25,080,000–26,475,449", "topic0": TOPIC_MINT, "logs": rows}
    with open(REPO / "data" / "raw" / "eth" / "wgnk_mint_events.json.gz", "wb") as f:
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g:
            g.write(json.dumps(out, separators=(",", ":")).encode())
    print("mint events:", len(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
