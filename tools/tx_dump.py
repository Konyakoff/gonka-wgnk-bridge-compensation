#!/usr/bin/env python3
"""Print every tracked-token movement of one transaction (raw truth for evidence tables).

    python tools/tx_dump.py --work DIR 0x<hash> [0x<hash> ...]      # DIR = a work dir produced by tools/run_model.py

Shows WGNK / USDT / USDC / DAI / WETH Transfer logs, WETH deposit/withdrawal, the transaction's ETH value and internal
ETH transfers, then the net change per address.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "code"))
from gonka_research.exploit_const import MONEY, TOPIC_TRANSFER, TOPIC_WETH_DEPOSIT, TOPIC_WETH_WITHDRAWAL, WETH, WGNK, _hex  # noqa: E402

LABEL = {WGNK: "WGNK-contract", WETH: "WETH-contract", "0x000000000004444c5dc75cb358380d2e3de08a90": "UniV4-PoolManager",
         "0xf6e72db5454dd049d0788e411b06cfaf16853042": "Maker-LitePSM-USDC", "0x37305b1cd40574e4c5ce33f8e8306be057fd7341": "Maker-PSM-pocket",
         "0x3ee18b2214aff97000d974cf647e7c347e8fa585": "Wormhole-TokenBridge", "0x0000000000000000000000000000000000000000": "ZERO"}


def dump(work: Path, h: str) -> None:
    raw = work / "raw" / "eth"
    rc = json.loads((raw / "post_receipts.json").read_text())[h]
    tx = json.loads((raw / "post_txs.json").read_text())[h]
    ints = json.loads((raw / "post_internal.json").read_text()).get(h)
    lab = lambda a: f"{a[:10]}…{a[-4:]}" + (f"[{LABEL[a]}]" if a in LABEL else "")
    net = defaultdict(lambda: defaultdict(float))
    print(f"\n=== {h}\n block {_hex(tx['blockNumber'])}  from {lab(tx['from'].lower())}  to {lab((tx.get('to') or '').lower())}  value {_hex(tx.get('value')) / 1e18} ETH  status {rc['status']}")
    for lg in rc["logs"]:
        a, t0 = lg["address"], lg["topics"][0] if lg["topics"] else None
        if t0 == TOPIC_TRANSFER and len(lg["topics"]) == 3 and (a == WGNK or a in MONEY):
            f, to = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:]
            sym, dec = ("WGNK", 9) if a == WGNK else MONEY[a]
            v = (_hex(lg["data"]) if lg["data"] not in ("0x", "") else 0) / 10 ** dec
            net[f][sym] -= v
            net[to][sym] += v
            print(f"  log {int(lg['logIndex'], 16):>4}  {sym:<5} {v:>22.9f}  {lab(f)} → {lab(to)}")
        elif a == WETH and t0 in (TOPIC_WETH_DEPOSIT, TOPIC_WETH_WITHDRAWAL) and len(lg["topics"]) == 2:
            who = "0x" + lg["topics"][1][-40:]
            v = _hex(lg["data"]) / 1e18
            sgn = 1 if t0 == TOPIC_WETH_DEPOSIT else -1
            net[who]["WETH"] += sgn * v
            print(f"  log {int(lg['logIndex'], 16):>4}  WETH  {v:>22.9f}  {'deposit' if sgn > 0 else 'withdrawal'} by {lab(who)}")
    val = _hex(tx.get("value")) / 1e18
    if val:
        net[tx["from"].lower()]["ETH"] -= val
        net[(tx.get("to") or "").lower()]["ETH"] += val
    if ints is None:
        print("  internal ETH transfers: NOT COLLECTED for this transaction")
    for it in ints or []:
        v = int(it["value"]) / 1e18
        if v and it.get("isError") in (None, "0"):
            net[it["from"]]["ETH"] -= v
            net[it["to"]]["ETH"] += v
            print(f"  internal    ETH   {v:>22.9f}  {lab(it['from'])} → {lab(it['to'])}")
    print("  net per address:")
    for a, d in sorted(net.items()):
        s = {k: round(v, 9) for k, v in d.items() if abs(v) > 1e-12}
        if s:
            print(f"    {lab(a):<44} {s}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("hashes", nargs="+")
    args = ap.parse_args()
    for h in args.hashes:
        dump(Path(args.work), h.lower())
    return 0


if __name__ == "__main__":
    sys.exit(main())
