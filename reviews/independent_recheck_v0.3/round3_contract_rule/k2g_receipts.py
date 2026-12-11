#!/usr/bin/env python3
"""k2g: token flows (Transfer logs of the receipts) in the transactions behind two disputed rows: the 23 purchases
delivered to 0x0faeb60e (USDT paid by 0xad2eae16) and the two transactions of the robot 0xead01808 (WETH of its owner)."""
import csv, json, os, sys, time, collections
sys.dont_write_bytecode = True
from klib import *  # noqa
N = TENDERLY
PKG = "<work-root>/02_work_v0.3"
SYM = {WGNK: ("WGNK", 9), "0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6), "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6), "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": ("WETH", 18)}
rows = list(csv.DictReader(open(f"{PKG}/model/tx_deltas_windows.csv")))
tot = collections.defaultdict(float)
for ent, lim in (("0x0faeb60e1b406c2f84454f169a2512a5792e1aa8", 23), ("0xead01808c8b8271f0a150cafee9a9e65dc79d4f1", 2)):
    print("\n==", ent)
    hs = [r["tx_hash"] for r in rows if r["entity"] == ent][:lim]
    for n, h in enumerate(hs):
        rc = rpc(N, "eth_getTransactionReceipt", [h])
        t = rpc(N, "eth_getTransactionByHash", [h])
        fl = []
        for lg in rc["logs"]:
            if lg["topics"][0] == TRANSFER and len(lg["topics"]) == 3 and lg["address"].lower() in SYM:
                s_, d_ = SYM[lg["address"].lower()]
                f, to, v = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:], int(lg["data"], 16) / 10 ** d_
                fl.append(f"{s_} {f[:10]}->{to[:10]} {v:.6f}")
                tot[(ent, s_, f, to)] += v
        if n < 3 or ent.startswith("0xead"):
            print(f"  block {int(rc['blockNumber'], 16)} {h[:14]}… from {t['from'][:10]} to {t['to'][:10]} sel {t['input'][:10]} value {int(t['value'], 16)}: " + "; ".join(fl))
        time.sleep(0.1)
    print("  totals over", len(hs), "transactions:")
    for (e, s_, f, to), v in sorted(tot.items(), key=lambda x: -x[1]):
        if e == ent:
            print(f"     {s_} {f} -> {to}: {v:.6f}")
now = int(rpc(N, "eth_blockNumber", []), 16) - 20
u = lambda x: int(x, 16) if x and x != "0x" else 0
for a in ("0xad2eae16157002a97e11b4201d111e6cd4c977ca", "0x0faeb60e1b406c2f84454f169a2512a5792e1aa8", "0xffc41198cac84a5dc43aa5b641f9105ee98bf56c"):
    print(a, "now: USDT", u(call(N, "0xdac17f958d2ee523a2206206994597c13d831ec7", "balanceOf(address)", "0" * 24 + a[2:], block=now)) / 1e6,
          "USDC", u(call(N, "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "balanceOf(address)", "0" * 24 + a[2:], block=now)) / 1e6,
          "WGNK", u(call(N, WGNK, "balanceOf(address)", "0" * 24 + a[2:], block=now)) / 1e9, "ETH", int(rpc(N, "eth_getBalance", [a, hex(now)]), 16) / 1e18,
          "| code hash", keccak256(bytes.fromhex(rpc(N, "eth_getCode", [a, hex(now)])[2:])).hex()[:16], "| owner at the block of the purchases", addr_of(call(N, a, "owner()", block=26448853)))
F = "0x1a411b0fd1f368d2f413a8cbb6aad425c923015b"
for sig in ("feeTo()", "feeToSetter()", "owner()", "feeToAddress()", "protocolFeeRecipient()"):
    print("AmmalgamFactory", sig, call(N, F, sig, block=SNAP))
