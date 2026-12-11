#!/usr/bin/env python3
"""k2k: (1) DeBridgeGate 0x43de2d77…: is the WGNK it held at the snapshot booked as collected protocol fees?
(2) Ammalgam pair: do skim/sync exist in the implementation in force at the snapshot? (3) the fee receiver of the pair's factory."""
import sys, time
sys.dont_write_bytecode = True
from klib import *  # noqa
N = TENDERLY
G = "0x43de2d77bf8027e25dbd179b491e8d64f38398aa"
u = lambda x: int(x, 16) if x and x != "0x" else None
did = call(N, G, "getDebridgeId(uint256,address)", f"{1:064x}" + "0" * 24 + WGNK[2:], block=SNAP)
print("getDebridgeId(1, WGNK) =", did)
if did:
    for lab, b in (("snapshot", SNAP), ("latest", "latest")):
        r = call(N, G, "getDebridge(bytes32)", did[2:], block=b)
        f = call(N, G, "getDebridgeFeeInfo(bytes32)", did[2:], block=b)
        w = u(call(N, WGNK, "balanceOf(address)", "0" * 24 + G[2:], block=b))
        rw = [int(r[2 + 64 * i:66 + 64 * i], 16) for i in range(len(r[2:]) // 64)] if r else None
        fw = [int(f[2 + 64 * i:66 + 64 * i], 16) for i in range(len(f[2:]) // 64)] if f else None
        print(f"{lab}: WGNK balance of the gate {w}; getDebridge -> {rw}; getDebridgeFeeInfo (collectedFees, withdrawnFees, …) -> {fw}")
        time.sleep(0.3)
for impl, lab in (("0x6f16b065a2a004f3e614564d22c77cd91c0a43e3", "implementation slot at the snapshot"), ("0x5c0d819609eee2cdcf326f0e898a8447e06a45be", "implementation slot now")):
    c = rpc(N, "eth_getCode", [impl, "latest"])[2:]
    print(f"Ammalgam pair, {lab} {impl}: {len(c) // 2} bytes; skim(address) {'63' + sel('skim(address)')[2:] in c}; sync() {'63' + sel('sync()')[2:] in c}; code at the snapshot block: {(len(rpc(N, 'eth_getCode', [impl, hex(SNAP)])) - 2) // 2} bytes")
P = "0xd0162a989355b507f696feec3b835f073fe092d3"
B = "0xf6ef8febba67e70640d5f293c8fe3ea35906990a"
print("beacon.implementation() at the snapshot:", addr_of(call(N, B, "implementation()", block=SNAP)), "| now:", addr_of(call(N, B, "implementation()", block="latest")))
F = "0x1a411b0fd1f368d2f413a8cbb6aad425c923015b"
print("AmmalgamFactory.feeTo() at the snapshot:", addr_of(call(N, F, "feeTo()", block=SNAP)), "| getPair(WGNK, USDT):", addr_of(call(N, F, "getPair(address,address)", "0" * 24 + WGNK[2:] + "0" * 24 + "dac17f958d2ee523a2206206994597c13d831ec7", block=SNAP)))
