#!/usr/bin/env python3
"""Fetch the internal ETH transfers of the transactions of the data set that do not have them yet.

    ETHERSCAN_API_KEY=... python tools/collect_internal.py [0x<hash> ...]

Default: every transaction of data/raw/eth/post_receipts.json.gz without a record in post_internal.json.gz. Source: Etherscan,
`account.txlistinternal` by transaction hash — the same source and the same fields (`from`, `to`, `value` in wei, `isError`)
as the records collected for v0.1 and v0.2. A transaction without internal transfers gets an empty list: the checks require
a record for every transaction. Read-only; needs network and a (free) Etherscan API key.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "eth"


def main() -> int:
    key = os.environ["ETHERSCAN_API_KEY"]
    rcs = json.loads(gzip.decompress((RAW / "post_receipts.json.gz").read_bytes()))
    ints = json.loads(gzip.decompress((RAW / "post_internal.json.gz").read_bytes()))
    todo = [h.lower() for h in sys.argv[1:]] or [h for h in rcs if h not in ints]
    for h in todo:
        q = urllib.parse.urlencode({"chainid": 1, "module": "account", "action": "txlistinternal", "txhash": h, "apikey": key})
        for attempt in range(6):
            r = json.loads(urllib.request.urlopen(f"https://api.etherscan.io/v2/api?{q}", timeout=60).read())
            res = r.get("result")
            if isinstance(res, list):
                break
            time.sleep(1.5 + attempt)                      # rate limit: the answer is a text message instead of a list
        else:
            raise SystemExit(f"Etherscan did not answer for {h}: {str(r.get('message'))[:60]}")
        ints[h] = [{"from": x["from"].lower(), "to": x["to"].lower(), "value": x["value"], "isError": x.get("isError", "0")} for x in res]
        print(h, "internal transfers:", len(ints[h]), flush=True)
        time.sleep(0.3)
    with open(RAW / "post_internal.json.gz", "wb") as f:
        with gzip.GzipFile(filename="post_internal.json", fileobj=f, mode="wb", mtime=0) as g:
            g.write(json.dumps(ints, separators=(",", ":")).encode())
    print("records:", len(ints), "of", len(rcs), "transactions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
