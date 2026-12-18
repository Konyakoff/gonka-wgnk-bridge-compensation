#!/usr/bin/env python3
"""Шаг 10 (сеть): все переводы обёрнутого WGNK в Arbitrum до момента снимка — кто получил токены от моста и кто отправил их в
общий контракт пулов (для оценки, насколько надёжно устанавливается владелец позиции). Результат: 01_raw/bridges/arbitrum_flow.json."""
import sys
sys.dont_write_bytecode = True
from lib import TRANSFER, etherscan, load, rpc, save                               # noqa: E402

a = load("bridges/arbitrum.json")
tok, blk = a["wrapped_token"], a["block_at_snapshot_time"]
r = etherscan(42161, module="logs", action="getLogs", address=tok, fromBlock=0, toBlock=blk, topic0=TRANSFER, page=1, offset=1000)
rows = []
for lg in r["result"]:
    tx = rpc("arb", "eth_getTransactionByHash", [lg["transactionHash"]])
    rows.append({"block": int(lg["blockNumber"], 16), "tx": lg["transactionHash"], "tx_sender": tx["from"].lower(), "tx_to": (tx.get("to") or "").lower(), "selector": tx["input"][:10],
                 "from": "0x" + lg["topics"][1][-40:], "to": "0x" + lg["topics"][2][-40:], "amount": int(lg["data"], 16) / 1e9})
save("bridges/arbitrum_flow.json", {"wrapped_token": tok, "to_block": blk, "transfers": rows})
for x in rows:
    print(x["block"], x["tx_sender"][:12], "->", x["tx_to"][:12], x["selector"], "|", x["from"][:12], "=>", x["to"][:12], round(x["amount"], 9))
