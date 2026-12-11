#!/usr/bin/env python3
"""Fetch the Uniswap v4 swaps of every pool with WGNK during the 24 hours before the attack, with the ETH price of each block.

    python tools/collect_p0_v4_swaps.py [--rpc-logs URL]        # public Ethereum RPC, no API key

Why (v0.3): the pre-hack price p0 is the volume-weighted price of the WGNK trades of the 24 hours before the attack. v0.1 and
v0.2 took those trades from the author's database, which tracked four WGNK/USDT pools (two v3, two v4). The Uniswap v4
WGNK/ETH pool, created five days before the attack, was not tracked: 67 swaps, about 36% of the day's volume.

Writes data/raw/eth/v4_swaps_before_attack.json.gz: every `Swap` event of the 25 pools with a block time in
[T0 - 86,400 s, T0), the block time, and for pools paired with ETH the Chainlink ETH/USD answer
(`latestAnswer()` of 0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419) read at the block of the swap. The model computes p0 from
this file and the v3 swaps of data/raw/db/swaps.parquet (`exploit_model.p0_vwap`). Read-only; needs network.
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
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
ETH_LIKE = ("0x0000000000000000000000000000000000000000", "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2")
POOL_MANAGER = "0x000000000004444c5dc75cb358380d2e3de08a90"
CHAINLINK_ETH_USD = "0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419"
TOPIC_SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
KEY_BLOCK, KEY_TS = 26_443_607, 1_795_024_859
RPC_ANY = ("https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://rpc.mevblocker.io")


def call(url: str, method: str, params: list) -> dict:
    req = urllib.request.Request(url, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "research-client"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def rpc(method: str, params: list, urls=RPC_ANY):
    last = None
    for attempt in range(10):
        for u in urls:
            try:
                r = call(u, method, params)
                if r.get("result") not in (None, "0x"):
                    return r["result"]
                last = r.get("error") or r.get("result")
            except Exception as e:  # noqa: BLE001
                last = repr(e)[:100]
        time.sleep(3 + attempt)
    raise SystemExit(f"RPC failed: {method}: {last}")


def s256(x: str) -> int:
    v = int(x, 16)
    return v - (1 << 256) if v >> 255 else v


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc-logs", default="https://rpc.mevblocker.io")
    args = ap.parse_args()
    pools = {p["pool_id"]: p for p in json.loads(gzip.decompress((RAW / "v4_extra.json.gz").read_bytes()))["pools"]}
    lo, hi = KEY_BLOCK - 7_400, KEY_BLOCK - 1                      # a little more than 24 hours of blocks; the exact cut is by block time
    logs = rpc("eth_getLogs", [{"address": POOL_MANAGER, "fromBlock": hex(lo), "toBlock": hex(hi), "topics": [TOPIC_SWAP, sorted(pools)]}], urls=(args.rpc_logs,))
    ts: dict[int, int] = {}
    rows = []
    for l in sorted(logs, key=lambda l: (int(l["blockNumber"], 16), int(l["logIndex"], 16))):
        b = int(l["blockNumber"], 16)
        if b not in ts:
            ts[b] = int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
        if not (KEY_TS - 86_400 <= ts[b] < KEY_TS):
            continue
        p = pools[l["topics"][1]]
        other = p["currency1"] if p["currency0"] == WGNK else p["currency0"]
        px = int(rpc("eth_call", [{"to": CHAINLINK_ETH_USD, "data": "0x50d25bcd"}, hex(b)]), 16) / 1e8 if other in ETH_LIKE else None
        rows.append({"block": b, "ts": ts[b], "tx_hash": l["transactionHash"], "log_index": int(l["logIndex"], 16), "pool_id": l["topics"][1],
                     "amount0": str(s256(l["data"][2:66])), "amount1": str(s256(l["data"][66:130])), "eth_usd": px})
        print(len(rows), b, l["transactionHash"][:12], px, flush=True)
    out = {"source": f"public Ethereum RPC eth_getLogs ({args.rpc_logs}), PoolManager {POOL_MANAGER}, Swap events of the {len(pools)} pools with WGNK",
           "window_ts": [KEY_TS - 86_400, KEY_TS], "blocks_scanned": [lo, hi], "pools_queried": len(pools),
           "eth_usd_source": f"Chainlink ETH/USD {CHAINLINK_ETH_USD}, latestAnswer() at the block of the swap", "swaps": rows}
    with open(RAW / "v4_swaps_before_attack.json.gz", "wb") as f:
        with gzip.GzipFile(filename="v4_swaps_before_attack.json", fileobj=f, mode="wb", mtime=0) as g:
            g.write(json.dumps(out, separators=(",", ":")).encode())
    print("swaps:", len(rows), "in pools:", len({r["pool_id"] for r in rows}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
