#!/usr/bin/env python3
"""Fetch the fee recipient (`miner` field) of every block that contains a post-attack transaction of the data set.

    python tools/collect_block_miners.py [--rpc URL]        # default: a public Ethereum RPC, no API key

Writes data/raw/eth/block_miner.json.gz: {"<block number>": "0x<fee recipient>"}. Read-only; needs network.
Why: a payment to the block's fee recipient (a builder tip) is a transaction cost, not the price of WGNK — the model
must not treat the builder as a counterparty.
"""
from __future__ import annotations

import argparse
import gzip
import json
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "raw" / "eth"


def rpc_batch(url: str, calls: list) -> list:
    body = json.dumps([{"jsonrpc": "2.0", "id": i, "method": m, "params": p} for i, (m, p) in enumerate(calls)]).encode()
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "User-Agent": "research-client"})
            res = json.loads(urllib.request.urlopen(req, timeout=60).read())
            if isinstance(res, list) and all("result" in r and r["result"] for r in res):
                return [r["result"] for r in sorted(res, key=lambda r: r["id"])]
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1.5 + attempt)
    raise SystemExit("RPC failed")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc", default="https://ethereum-rpc.publicnode.com")
    args = ap.parse_args()
    txs = json.loads(gzip.decompress((RAW / "post_txs.json.gz").read_bytes()))
    blocks = sorted({int(t["blockNumber"], 16) if isinstance(t["blockNumber"], str) else int(t["blockNumber"]) for t in txs.values()})
    out_p = RAW / "block_miner.json.gz"
    out = json.loads(gzip.decompress(out_p.read_bytes())) if out_p.exists() else {}
    todo = [b for b in blocks if str(b) not in out]
    for i in range(0, len(todo), 40):
        part = todo[i:i + 40]
        for b, r in zip(part, rpc_batch(args.rpc, [("eth_getBlockByNumber", [hex(b), False]) for b in part])):
            out[str(b)] = r["miner"].lower()
        print(f"{min(i + 40, len(todo))}/{len(todo)}", flush=True)
    raw = json.dumps({k: out[k] for k in sorted(out, key=int)}, separators=(",", ":")).encode()
    with open(out_p, "wb") as f:
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g:
            g.write(raw)
    print("blocks:", len(out), "distinct fee recipients:", len(set(out.values())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
