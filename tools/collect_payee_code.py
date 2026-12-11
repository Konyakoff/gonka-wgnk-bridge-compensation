#!/usr/bin/env python3
"""What kind of address every payee is today: a plain key address, a key address with an EIP-7702 delegation, or a contract.

    python tools/collect_payee_code.py [--out data/raw/eth/payee_code.json.gz]

v0.2 pays the GNK part as WGNK v2 to the payee's Ethereum address, so the address itself must be able to hold and move
a token. For every address paid in any option the script reads the code at the latest block from public nodes (no keys)
and, for contracts, a few read-only probes that tell a wallet from a protocol contract. The raw answers are stored; the
kind is derived from them offline (tools/build_outputs.py, function payee_kind). Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import gzip
import json
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RPCS = ("https://ethereum-rpc.publicnode.com", "https://gateway.tenderly.co/public/mainnet", "https://rpc.mevblocker.io")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) research-read-only", "Content-Type": "application/json"}
# read-only probes for contracts: selector → name
PROBES = {"getOwners": "0xa0e67e2b", "getThreshold": "0xe75235b8", "token0": "0x0dfe1681", "token1": "0xd21220a7",
          "entryPoint": "0xb0d691fe", "owner": "0x8da5cb5b"}
IMPL_SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"      # EIP-1967 implementation


def batch(calls: list[dict]) -> list:
    """One JSON-RPC batch; an answer per call in the same order (None where the node returned an error)."""
    body = json.dumps([{"jsonrpc": "2.0", "id": i, **c} for i, c in enumerate(calls)]).encode()
    last = None
    for attempt in range(6):
        for url in RPCS:
            try:
                r = json.load(urllib.request.urlopen(urllib.request.Request(url, data=body, headers=UA), timeout=40))
                if isinstance(r, list) and len(r) == len(calls):
                    by = {x["id"]: x for x in r}
                    return [by[i].get("result") for i in range(len(calls))]
                last = r
            except Exception as e:  # noqa: BLE001
                last = e
        time.sleep(2 + 2 * attempt)
    raise RuntimeError(f"all nodes failed: {last}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(REPO / "data" / "raw" / "eth" / "payee_code.json.gz"))
    args = ap.parse_args()
    with open(REPO / "registers" / "register_detailed.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    addrs = {r["payee_eth_address"] for r in rows if "True" in (r["v1_paid"], r["v2_paid"], r["v3_paid"])}
    # v0.3 (C-21): also every contract that has a decision (paid or not) and every beneficiary of a contract
    for name, col in (("contract_payee_notes.csv", "payee_eth_address"), ("contract_beneficiaries.csv", "beneficiary_eth_address")):
        p_ = REPO / "registers" / name
        if p_.exists():
            with open(p_, newline="") as f:
                addrs |= {r[col] for r in csv.DictReader(f)}
    addrs = sorted(addrs)
    blk = batch([{"method": "eth_getBlockByNumber", "params": ["latest", False]}])[0]
    tag = blk["number"]
    out = {}
    for i in range(0, len(addrs), 40):
        part = addrs[i:i + 40]
        codes = batch([{"method": "eth_getCode", "params": [a, tag]} for a in part])
        for a, c in zip(part, codes):
            if not isinstance(c, str) or not c.startswith("0x"):
                raise RuntimeError(f"no answer for the code of {a}: a failed request must not be read as an address without code")
            out[a] = {"code_bytes": (len(c) - 2) // 2, "code_head": c[:48]}
        print(f"code: {min(i + 40, len(addrs))}/{len(addrs)}", flush=True)
    contracts = [a for a, v in out.items() if v["code_bytes"] and not v["code_head"].startswith("0xef0100")]
    for a in contracts:
        calls = [{"method": "eth_call", "params": [{"to": a, "data": sel}, tag]} for sel in PROBES.values()]
        calls.append({"method": "eth_getStorageAt", "params": [a, IMPL_SLOT, tag]})
        res = batch(calls)
        out[a]["probes"] = {name: r for name, r in zip(list(PROBES) + ["impl_slot"], res)}
    doc = {"read_at_block": int(tag, 16),
           "block_time_utc": datetime.datetime.fromtimestamp(int(blk["timestamp"], 16), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
           "method": "eth_getCode at the block for every payee paid in any option, every contract with a decision and every beneficiary of a contract; for contracts — eth_call of getOwners, getThreshold, token0, "
                     "token1, entryPoint, owner and the EIP-1967 implementation slot. Public nodes, no keys.",
           "addresses": out}
    Path(args.out).write_bytes(gzip.compress(json.dumps(doc, indent=1).encode(), mtime=0))
    print(f"{len(out)} addresses at block {doc['read_at_block']} ({doc['block_time_utc']} UTC): {len(contracts)} contracts, "
          f"{sum(1 for v in out.values() if v['code_head'].startswith('0xef0100'))} with a 7702 delegation → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
