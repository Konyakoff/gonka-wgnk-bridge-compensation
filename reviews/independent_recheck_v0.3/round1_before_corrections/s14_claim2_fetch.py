"""Сеть: три пропущенные транзакции (чек, транзакция, блок) — в формате сырых данных модели."""
import json
from lib_rpc import receipt, tx, block, h2i
from lib_dump import dump
TXS = ["0xbc4ac79f5078977119bf260e03abaabcd04fad2b7007c19534ce51841a001b1d", "0xabfee62711e1529dc37a53b2125d1070f686715b48153c3bc6631ff511cbd997",
       "0x3f28c4a799e8d6ff86b0821f83d587250e6af3b90252e81b36d7d0fabfa1f868"]
out = {"txs": {}, "rcs": {}, "block_ts": {}, "block_miner": {}}
for h in TXS:
    r, t, _ = dump(h)
    b = block(h2i(r["blockNumber"]))
    out["txs"][h] = {k: t.get(k) for k in ("from", "to", "value", "blockNumber", "transactionIndex", "input", "nonce")}
    out["txs"][h]["input"] = (out["txs"][h]["input"] or "")[:10]
    out["rcs"][h] = {"status": r.get("status"), "from": r.get("from"), "to": r.get("to"), "gasUsed": r.get("gasUsed"), "effectiveGasPrice": r.get("effectiveGasPrice"),
                     "logs": [{"address": lg["address"].lower(), "topics": lg["topics"], "data": lg["data"], "logIndex": lg["logIndex"]} for lg in r["logs"]]}
    out["block_ts"][str(h2i(r["blockNumber"]))] = h2i(b["timestamp"])
    out["block_miner"][str(h2i(r["blockNumber"]))] = b["miner"].lower()
json.dump(out, open("s14_claim2_missing_txs.json", "w"), indent=1)
