#!/usr/bin/env python3
"""C-27 re-check, step 3: state of Ethereum mainnet at the snapshot block, read through public nodes without keys.
One request at a time. Selectors are computed with the own keccak of rpc.py."""
import json, sys
from rpc import rpc, call, sel, pad, keccak256, NODES

SNAP = 26443612
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
C = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"
V3A = "0x203ee836d417cf944133bbdd2c62b4bc7388c55d"
V3B = "0xdbc0edbced03c87a7f287f9949e01c012511f117"
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
U = 10 ** 9
fmt = lambda n: f"{n // U}.{n % U:09d}"
word = lambda h, i: int(h[2 + 64 * i: 66 + 64 * i], 16)
res = {}


def show(name, value, expect=None):
    ok = "" if expect is None else ("  -> PASS" if value == expect else f"  -> FAIL (expected {expect})")
    print(f"{name}: {value}{ok}")
    res[name] = value
    return expect is None or value == expect


extra = [n for n in sys.argv[1:]]
ok = True
head, node = rpc("eth_blockNumber", [])
print("node:", node, "| head block:", int(head, 16))
chain, _ = rpc("eth_chainId", [], node)
ok &= show("chainId", int(chain, 16), 1)
blk, _ = rpc("eth_getBlockByNumber", [hex(SNAP), False], node)
import datetime as dt
show("snapshot block hash", blk["hash"])
show("snapshot block time (UTC)", dt.datetime.fromtimestamp(int(blk["timestamp"], 16), dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))

# token
r, _ = call(WGNK, sel("decimals()"), SNAP, node)
ok &= show("WGNK decimals()", int(r, 16), 9)
r, _ = call(WGNK, sel("symbol()"), SNAP, node)
show("WGNK symbol()", bytes.fromhex(r[2:])[64:64 + word(r, 1)].decode())
r, _ = call(WGNK, sel("totalSupply()"), SNAP, node)
ok &= show("WGNK totalSupply() at snapshot", fmt(int(r, 16)), "13090977.714566352")

# the contract of C-27
code, _ = rpc("eth_getCode", [C, hex(SNAP)], node)
code_now, _ = rpc("eth_getCode", [C, "latest"], node)
cb = bytes.fromhex(code[2:])
ok &= show("code of the contract at the snapshot: bytes", len(cb)) and len(cb) > 0
show("keccak256 of the runtime code at the snapshot", "0x" + keccak256(cb).hex())
ok &= show("code at the snapshot == code now", code == code_now, True)
open("gpv2_runtime_code_at_snapshot.hex", "w").write(code)
r, _ = call(WGNK, sel("balanceOf(address)") + pad(C), SNAP, node)
ok &= show("balanceOf(contract) at snapshot", fmt(int(r, 16)), "706.899066161")
r, _ = call(WGNK, sel("balanceOf(address)") + pad(C), SNAP - 1, node)
show("balanceOf(contract) one block earlier", fmt(int(r, 16)))
r, _ = call(WGNK, sel("balanceOf(address)") + pad(C), "latest", node)
show("balanceOf(contract) now (latest)", fmt(int(r, 16)))

# token contract's own address
r, _ = call(WGNK, sel("balanceOf(address)") + pad(WGNK), SNAP, node)
ok &= show("balanceOf(token contract itself) at snapshot", fmt(int(r, 16)), "259.500000000")

# protocol fees of Uniswap
for pool, exp in ((V3A, "892.889501174"), (V3B, "4.200729171")):
    t0, _ = call(pool, sel("token0()"), SNAP, node)
    ok &= show(f"v3 pool {pool} token0()", "0x" + t0[-40:], WGNK)
    r, _ = call(pool, sel("protocolFees()"), SNAP, node)
    ok &= show(f"v3 pool {pool} protocolFees().token0 at snapshot", fmt(word(r, 0)), exp)
    show(f"v3 pool {pool} protocolFees().token1 (raw units of the other token)", word(r, 1))
    r, _ = call(WGNK, sel("balanceOf(address)") + pad(pool), SNAP, node)
    show(f"v3 pool {pool} WGNK balance at snapshot", fmt(int(r, 16)))
r, _ = call(PM, sel("protocolFeesAccrued(address)") + pad(WGNK), SNAP, node)
ok &= show("v4 PoolManager protocolFeesAccrued(WGNK) at snapshot", fmt(int(r, 16)), "228.331555280")
r, _ = call(WGNK, sel("balanceOf(address)") + pad(PM), SNAP, node)
show("v4 PoolManager WGNK balance at snapshot", fmt(int(r, 16)))
tot = int(892.889501174 * U + 0.5) + 4200729171 + 228331555280
show("sum of the three protocol-fee readings (claimed values)", fmt(892889501174 + 4200729171 + 228331555280))

# who can move a token out of the settlement contract: the solver gate
r, _ = call(C, sel("authenticator()"), SNAP, node)
AUTH = "0x" + r[-40:]
show("GPv2Settlement.authenticator()", AUTH)
r, _ = call(C, sel("vaultRelayer()"), SNAP, node)
show("GPv2Settlement.vaultRelayer()", "0x" + r[-40:])
r, _ = call(C, sel("vault()"), SNAP, node)
show("GPv2Settlement.vault()", "0x" + r[-40:])
r, _ = call(AUTH, sel("manager()"), SNAP, node)
show("authenticator.manager() at snapshot", "0x" + r[-40:])
r, _ = call(AUTH, sel("manager()"), "latest", node)
show("authenticator.manager() now", "0x" + r[-40:])
slot_admin = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"
slot_impl = "0x360894a13ba1a32155d6d05933a3ca3bc54382bbc7a2920a2ca505bbadc5c5b5"
r, _ = rpc("eth_getStorageAt", [AUTH, slot_admin, hex(SNAP)], node)
show("authenticator proxy admin (EIP-1967 slot) at snapshot", "0x" + r[-40:])
r, _ = rpc("eth_getStorageAt", [AUTH, slot_impl, hex(SNAP)], node)
show("authenticator implementation (EIP-1967 slot) at snapshot", "0x" + r[-40:])
r, _ = call(C, sel("owner()"), SNAP, node) if False else (None, None)

# a second node, if it serves the past state
for alt in extra:
    try:
        r, _ = call(WGNK, sel("balanceOf(address)") + pad(C), SNAP, alt)
        show(f"second node {alt}: balanceOf(contract) at snapshot", fmt(int(r, 16)), "706.899066161")
        r, _ = call(WGNK, sel("balanceOf(address)") + pad(WGNK), SNAP, alt)
        show(f"second node {alt}: balanceOf(token contract) at snapshot", fmt(int(r, 16)), "259.500000000")
        r, _ = call(PM, sel("protocolFeesAccrued(address)") + pad(WGNK), SNAP, alt)
        show(f"second node {alt}: v4 protocolFeesAccrued(WGNK)", fmt(int(r, 16)), "228.331555280")
        r, _ = call(V3A, sel("protocolFees()"), SNAP, alt)
        show(f"second node {alt}: v3 {V3A[:10]} protocolFees().token0", fmt(word(r, 0)), "892.889501174")
        b2, _ = rpc("eth_getBlockByNumber", [hex(SNAP), False], alt)
        show(f"second node {alt}: snapshot block hash equal", b2["hash"] == blk["hash"], True)
    except Exception as e:
        print(f"second node {alt}: could not read the past state: {e}")

json.dump(res, open("out3_chain.json", "w"), indent=1)
print("\nOVERALL STEP 3:", "PASS" if ok else "FAIL")
