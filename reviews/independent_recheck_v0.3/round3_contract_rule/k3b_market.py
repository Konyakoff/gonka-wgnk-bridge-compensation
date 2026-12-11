#!/usr/bin/env python3
"""k3b: GonkaMarketV2 0xa1e16bc4… — every offer at the snapshot block (state), every event of the contract from its
deployment to the present (logs), the four transactions that moved WGNK (receipts). Tenderly public gateway."""
import csv, json, os, sys, time
sys.dont_write_bytecode = True
from klib import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))
N = TENDERLY
M = "0xa1e16bc461142117207382f02f365407722bfca7"
DEPLOY = 26_285_915
now = int(rpc(N, "eth_blockNumber", []), 16) - 20
u = lambda x: int(x, 16) if x and x != "0x" else None
EV = {topic(s): s.split("(")[0] for s in ("Created(uint256,address,address,bool,uint256,uint256,bool)", "Filled(uint256,address,uint256,uint256,uint256)", "Resized(uint256,uint256,uint256)",
                                          "Reopened(uint256,uint256,uint256)", "Cancelled(uint256,uint256)", "Claimed(uint256,uint256)")}
tx = rpc(N, "eth_getTransactionByHash", ["0xa6b23eb80739bc0b8564610e4cd22db94bc45818cc44ce1bd78f2d932aefd105"])
rc = rpc(N, "eth_getTransactionReceipt", ["0xa6b23eb80739bc0b8564610e4cd22db94bc45818cc44ce1bd78f2d932aefd105"])
print("deployment tx: from", tx["from"], "block", int(tx["blockNumber"], 16), "contract created", rc.get("contractAddress"))
print("code before deployment block:", rpc(N, "eth_getCode", [M, hex(DEPLOY - 1)]), "| wgnk()", addr_of(call(N, M, "wgnk()", block=SNAP)), "usdc()", addr_of(call(N, M, "usdc()", block=SNAP)), "usdt()", addr_of(call(N, M, "usdt()", block=SNAP)))
for lab, b in (("snapshot", SNAP), ("freeze", FREEZE), ("now", now)):
    c = u(call(N, M, "count()", block=b))
    print(f"\n{lab} (block {b}): count() = {c}; WGNK balance of the contract {u(call(N, WGNK, 'balanceOf(address)', '0' * 24 + M[2:], block=b)) / 1e9}")
    tot = {}
    for i in range(1, (c or 0) + 1):
        r = call(N, M, "offers(uint256)", f"{i:064x}", block=b)
        w = [r[2 + 64 * k:66 + 64 * k] for k in range(11)]
        maker, quote, sells, part, status = "0x" + w[0][24:], "0x" + w[1][24:], int(w[2], 16), int(w[3], 16), int(w[4], 16)
        price, rem, filled, escrow, proceeds, rev = (int(x, 16) for x in w[5:11])
        wg = (escrow if sells else proceeds)
        tot[maker] = tot.get(maker, 0) + wg
        print(f"   offer {i}: maker {maker} quote {quote[:8]} sells={sells} partial={part} status={status} price={price / 1e6} remaining={rem / 1e9} filled={filled / 1e9} escrow={escrow} proceeds={proceeds} revision={rev} -> WGNK held for the maker {wg / 1e9}")
    print("   WGNK held by maker:", {k: v / 1e9 for k, v in tot.items()})
logs = []
b = DEPLOY
while b <= now:
    e = min(b + 99_999, now)
    logs += rpc(N, "eth_getLogs", [{"address": M, "fromBlock": hex(b), "toBlock": hex(e)}])
    b = e + 1
    time.sleep(0.2)
print(f"\nevents of the contract, blocks {DEPLOY}..{now}: {len(logs)}")
for lg in logs:
    nm = EV.get(lg["topics"][0], lg["topics"][0][:10])
    d = lg["data"][2:]
    words = [int(d[64 * k:64 * k + 64], 16) for k in range(len(d) // 64)]
    extra = ""
    if nm == "Created":
        extra = f"maker 0x{lg['topics'][2][-40:]} quote 0x{lg['topics'][3][-40:][:8]}… sells={words[0]} price={words[1] / 1e6} quantity={words[2] / 1e9} allowPartial={words[3]}"
    elif nm == "Filled":
        extra = f"taker 0x{lg['topics'][2][-40:]} quantity={words[0] / 1e9} payment={words[1] / 1e6} revision={words[2]}"
    else:
        extra = str(words)
    print(f"   block {int(lg['blockNumber'], 16)} tx {lg['transactionHash']} {nm} id={int(lg['topics'][1], 16)} {extra}")
print("\ntransactions with a WGNK transfer of the contract (package data), receipts from the node:")
for r in csv.DictReader(open(f"{HERE}/k2_transfers.csv")):
    if M not in (r["from_addr"], r["to_addr"]):
        continue
    t = rpc(N, "eth_getTransactionByHash", [r["tx_hash"]]); rc = rpc(N, "eth_getTransactionReceipt", [r["tx_hash"]])
    ev = [(EV.get(lg["topics"][0], "Transfer" if lg["topics"][0] == TRANSFER else lg["topics"][0][:10]), lg["address"][:10]) for lg in rc["logs"]]
    print(f"   block {r['block_number']} {r['tx_hash']} {r['from_addr'][:10]} -> {r['to_addr'][:10]} {float(r['value_wgnk'])} WGNK | tx.from {t['from']} tx.to {t['to']} selector {t['input'][:10]} status {rc['status']} | logs {ev}")
print("selectors: create", sel("create(bool,address,uint256,uint256,bool)"), "cancel", sel("cancel(uint256,uint256)"), "fill", sel("fill(uint256,uint256,uint256,uint256)"), "claim", sel("claim(uint256)"), "resize", sel("resize(uint256,uint256,uint256)"))
# all WGNK transfer logs of the contract straight from the node (not from the package): in and out, whole life
tl = []
pad = "0x" + "0" * 24 + M[2:]
for tp in ([TRANSFER, None, pad], [TRANSFER, pad]):
    tl += rpc(N, "eth_getLogs", [{"address": WGNK, "fromBlock": hex(DEPLOY - 1000), "toBlock": hex(now), "topics": tp}])
print(f"\nWGNK Transfer logs with the contract as sender or receiver, blocks {DEPLOY - 1000}..{now}, from the node: {len(tl)}")
for lg in sorted(tl, key=lambda x: int(x["blockNumber"], 16)):
    print(f"   block {int(lg['blockNumber'], 16)} 0x{lg['topics'][1][-40:]} -> 0x{lg['topics'][2][-40:]} {int(lg['data'], 16) / 1e9}")
