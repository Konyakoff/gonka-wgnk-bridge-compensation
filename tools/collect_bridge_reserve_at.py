#!/usr/bin/env python3
"""Read what the bridge contract held at one Ethereum block and record it in data/raw/eth/forensics.json.gz (`reserves`).

    ETH_RPC=<archive node> python tools/collect_bridge_reserve_at.py 26443609

Writes reserves["<block>"] = {"usdt", "usdc", "wgnk_supply"}: the USDT and USDC balances of the bridge contract and the
total supply of WGNK at the end of the block — the same three readings the first collection made for seven blocks.
Added for v0.4: block 26,443,609 is the last block before the reserve was withdrawn (the snapshot moment of the bridge
reserve; the USDT left in block 26,443,610, the USDC in block 26,443,612). Read-only; needs a node that serves historic
state. The node address may carry a key: it is never printed or stored.
"""
from __future__ import annotations

import gzip
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "eth" / "forensics.json.gz"
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
USDT, USDC = "0xdac17f958d2ee523a2206206994597c13d831ec7", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
RPC = os.environ.get("ETH_RPC", "https://rpc.mevblocker.io")


def call(to: str, data: str, block: int) -> int:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "eth_call", "params": [{"to": to, "data": data}, hex(block)]}).encode()
    for attempt in range(6):
        try:
            r = json.loads(urllib.request.urlopen(urllib.request.Request(RPC, data=body, headers={"Content-Type": "application/json", "User-Agent": "research-client"}), timeout=60).read())
            if r.get("result") not in (None, "0x"):
                return int(r["result"], 16)
        except Exception:  # noqa: BLE001 — the address of the node may carry a key: nothing of the error is printed
            pass
        time.sleep(2 + 2 * attempt)
    raise SystemExit("RPC failed: eth_call")


def main() -> int:
    blocks = [int(a) for a in sys.argv[1:]]
    if not blocks:
        raise SystemExit(__doc__)
    fz = json.loads(gzip.decompress(PATH.read_bytes()))
    holder = "0x70a08231" + WGNK[2:].rjust(64, "0")
    for b in blocks:
        fz["reserves"][str(b)] = {"usdt": call(USDT, holder, b) / 1e6, "usdc": call(USDC, holder, b) / 1e6, "wgnk_supply": call(WGNK, "0x18160ddd", b) / 1e9}
        print(b, fz["reserves"][str(b)])
    fz["reserves"] = {k: fz["reserves"][k] for k in sorted(fz["reserves"], key=int)}
    with open(PATH, "wb") as f:
        with gzip.GzipFile(filename="forensics.json", fileobj=f, mode="wb", mtime=0) as g:
            g.write(json.dumps(fz, ensure_ascii=False, indent=1).encode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
