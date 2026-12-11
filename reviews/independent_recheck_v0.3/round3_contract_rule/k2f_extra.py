#!/usr/bin/env python3
"""k2f: extra reads for the disputed rows: the payer contract behind 0x0faeb60e, the senders behind the single-source
contracts, the robot 0xead01808 (ETH flow, plain-ETH acceptance on two nodes), the fee receiver of the Ammalgam pair."""
import csv, json, os, sys, time, urllib.request
sys.dont_write_bytecode = True
from klib import *  # noqa
N = TENDERLY
now = int(rpc(N, "eth_blockNumber", []), 16) - 20
u = lambda x: int(x, 16) if x and x != "0x" else None
def sourcify(a):
    url = f"https://sourcify.dev/server/v2/contract/1/{a}?fields=compilation.name"
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=30))
        return f"{r.get('match')} {(r.get('compilation') or {}).get('name')}"
    except urllib.error.HTTPError as e:
        return f"not on Sourcify (HTTP {e.code})"
def show(a, what):
    c = rpc(N, "eth_getCode", [a, hex(now)])
    k = kind(c)
    line = f"{a} [{what}]: {k} {(len(c) - 2) // 2} bytes, nonce {int(rpc(N, 'eth_getTransactionCount', [a, hex(now)]), 16)}"
    if k == "contract":
        impl = addr_of(rpc(N, "eth_getStorageAt", [a, SLOT_IMPL, hex(now)]))
        if not impl and c.startswith("0x363d3d373d3d3d363d73") and len(c) == 92:
            impl = "0x" + c[22:62]
        own = addr_of(call(N, a, "owner()", block=now))
        line += f" | Sourcify: {sourcify(a)} | impl {impl} {sourcify(impl) if impl else ''} | owner() {own}"
        if own:
            oc = rpc(N, "eth_getCode", [own, hex(now)])
            line += f" ({kind(oc)}, {(len(oc) - 2) // 2} bytes, nonce {int(rpc(N, 'eth_getTransactionCount', [own, hex(now)]), 16)})"
        go = call(N, a, "getOwners()", block=now)
        if go and len(go) > 130:
            line += f" | Safe: {int(go[66:130], 16)} owners, threshold {u(call(N, a, 'getThreshold()', block=now))}"
    elif k == "key7702":
        line += f" | delegate {c}"
    print(line, flush=True); time.sleep(0.4)
for a, w in (("0xad2eae16157002a97e11b4201d111e6cd4c977ca", "contract that paid USDT for the WGNK delivered to 0x0faeb60e"),
             ("0xffc41198cac84a5dc43aa5b641f9105ee98bf56c", "owner() of 0x0faeb60e"),
             ("0x8feab81d36e7576107d5de0758c1b839be31b4f6", "only sender of WGNK to the Mimic clone 0x6378…"),
             ("0x9cd6abd67960ee65157eccc39dcfcdbf7b6beef8", "only sender of WGNK to the Mimic clone 0xcd65…"),
             ("0xa9298e4ab79e68d69069039cb149c2c2ff3d6f0a", "receiver of the one transfer out of 0xcd65…"),
             ("0x39974015f391a9f1bf4e9921a8834f9bc8f2678e"[:42], "placeholder"),
             ("0x4c82d1fbfe28c977cbb58d8c7ff8fcf9f70a2cca", "only sender of WGNK to the TokenJar"),
             ("0x88a81ef7971ed987a5cf9a288393ca8c3d24fdfd", "sender of 4 transfers into the Ammalgam pair (WGNK of 0x57fb…)"),
             ("0x1a411b0fd1f368d2f413a8cbb6aad425c923015b", "third holder of the Ammalgam share token (1000 units)"),
             ("0x9a47f3289794e9bbc6a3c571f6d96ad4e7baed16", "only sender of WGNK to the Safe 0xe6b7…"),
             ("0x0bb949d1ecce6c40ec378863159aae200033d10f", "router that sent WGNK bought by 0xa01f9b15 to the bridge"),
             ("0x006d0e0d006109f0020f3050000a713780b7b000", "receiver of the 3 transfers out of 0x8f0382db…"),
             ("0x2786ed4ce17214579e359064827715ad2acb1477", "tx.to of solver 0xa87eb9… when 0x28bf… and 0xb365… moved WGNK"),
             ("0xac4c6e212a361c968f1725b4d055b47e63f80b75", "tx.to of users whose WGNK passed through 0xb365…"),
             ("0x61230b10cf353774ba086c126064efa813b5fd6f", "tx.to of 0xb0391f93… when 0x28bf… received WGNK"),
             ("0x1231deb6f5749ef6ce6943a275a1d3e7486f4eae", "receiver of 13 / 11 transfers out of 0x28bf… / 0xb365…"),
             ("0x09cda477fb291779bdae5b59703ab89a5e5439bf", "key counterparty shared by 0xa243…, 0xad3b…, 0xbf7a…"),
             ("0x456cdf7c03c3c27fc1fef7edba16b75a58fc0ded", "key counterparty shared by 0x0d07…, 0xad3b…"),
             ("0x9f8102b1bb05785bad2874f2c7b1aaea4c6d976a", "owner of the ProxyAdmin of 0xad3b…")):
    if w == "placeholder":
        continue
    show(a, w)
show("0x399740157391a9f1bf4e9921a8834f9bc8f2678e", "router that forwards WGNK from the wallets to the FeeCollector 0x90cbe…")
# Ammalgam pair: factory and fee receiver
P = "0xd0162a989355b507f696feec3b835f073fe092d3"
for sig in ("factory()", "feeTo()"):
    print("pair", sig, call(N, P, sig, block=SNAP))
fac = addr_of(call(N, P, "factory()", block=SNAP))
if fac:
    for sig in ("feeTo()", "feeToSetter()", "owner()"):
        print("factory", fac, sig, call(N, fac, sig, block=SNAP))
# robot 0xead01808: ETH flow of its two transactions, plain ETH acceptance on two nodes
R, O = "0xead01808c8b8271f0a150cafee9a9e65dc79d4f1", "0xa45a2e929c6d07419ac2b52fa656528f132fe613"
for r in csv.DictReader(open("<work-root>/02_work_v0.3/model/tx_deltas_windows.csv")):
    if r["entity"] == R:
        t = rpc(N, "eth_getTransactionByHash", [r["tx_hash"]]); rc = rpc(N, "eth_getTransactionReceipt", [r["tx_hash"]])
        b = int(t["blockNumber"], 16)
        bal = [int(rpc(N, "eth_getBalance", [x, hex(bb)]), 16) for x in (O, R) for bb in (b - 1, b)]
        fee = int(rc["gasUsed"], 16) * int(rc["effectiveGasPrice"], 16)
        print(f"robot tx {r['tx_hash']} block {b}: from {t['from']} to {t['to']} value {int(t['value'], 16) / 1e18} ETH selector {t['input'][:10]} | owner balance {bal[0] / 1e18:.9f} -> {bal[1] / 1e18:.9f} (change {(bal[1] - bal[0]) / 1e18:+.9f}, gas fee {fee / 1e18:.9f}) | robot balance {bal[2] / 1e18:.9f} -> {bal[3] / 1e18:.9f}")
for node in (TENDERLY, BLAST, MEV):
    for frm in ("0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045", O):
        try:
            r1 = rpc(node, "eth_call", [{"from": frm, "to": R, "value": "0x38d7ea4c68000", "data": "0x"}, "latest"], allow_error=True, tries=2)
            g = rpc(node, "eth_estimateGas", [{"from": frm, "to": R, "value": "0x38d7ea4c68000", "data": "0x"}], allow_error=True, tries=2)
            print(f"plain ETH transfer of 0.001 ETH to the robot from {frm[:10]} on {node.split('/')[2]}: eth_call {'reverts ' + str(r1) if isinstance(r1, dict) else 'succeeds, returns ' + r1}; estimateGas {g if isinstance(g, dict) else int(g, 16)}")
        except Exception as e:
            print(node, "error", str(e)[:150])
        time.sleep(0.5)
print("robot ETH balance now:", int(rpc(N, "eth_getBalance", [R, hex(now)]), 16) / 1e18, "| nonce of owner", int(rpc(N, "eth_getTransactionCount", [O, hex(now)]), 16))
# selectors present in the robot's code (PUSH4 scan) for a withdraw-like function
code = rpc(N, "eth_getCode", [R, hex(now)])
known = {sel(s)[2:]: s for s in ("owner()", "withdraw()", "withdraw(uint256)", "withdrawETH()", "withdrawEth()", "withdrawETH(uint256)", "withdraw(address)", "withdraw(address,uint256)", "withdrawToken(address,uint256)", "withdrawTokens(address)", "rescue(address)", "sweep(address)", "recover(address)", "transferOwnership(address)", "renounceOwnership()", "execute(address,uint256,bytes)", "withdrawAll()", "rescueETH()", "rescueTokens(address,uint256)", "emergencyWithdraw()", "withdrawERC20(address,uint256)", "withdrawERC20(address)", "sweepToken(address)", "claimTokens(address)", "recoverERC20(address,uint256)")}
for a in (R, "0x4ff1d40fb7b56665bf95d8d8e3a5320de46709a1", "0x0faeb60e1b406c2f84454f169a2512a5792e1aa8", "0x28bf6006d87de7f44445905aa4f5cb8c0d8cba02", "0xb36599414542f6630d411485d968f25592ca9091", "0xbf7a7b6300efef494cfe81f6c06818673f7e09d0", "0xad2eae16157002a97e11b4201d111e6cd4c977ca"):
    c = rpc(N, "eth_getCode", [a, hex(now)])[2:]
    found = sorted({s for k_, s in known.items() if ("63" + k_) in c})
    print(f"{a}: known selectors found in the bytecode (PUSH4 scan): {found}")
