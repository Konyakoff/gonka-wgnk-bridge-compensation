from lib import rpc, SNAP, WGNK
import json, time, os
T = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
START = 25_088_104
END = int(rpc("eth", "eth_blockNumber", [], source="public_hist"), 16) - 20
out = []
b = START
step = 10_000
fails = 0
while b <= END:
    e = min(b + step - 1, END)
    r = rpc("eth", "eth_getLogs", [{"address": WGNK, "fromBlock": hex(b), "toBlock": hex(e), "topics": [T]}], source="public_hist", soft=True)
    if not isinstance(r, list):
        fails += 1
        print("fail", b, e, str(r)[:150], flush=True)
        if fails > 30:
            raise SystemExit("too many fails")
        if step > 1000:
            step //= 2
        time.sleep(2)
        continue
    for l in r:
        out.append({"b": int(l["blockNumber"], 16), "tx": l["transactionHash"], "i": int(l["logIndex"], 16),
                    "f": "0x" + l["topics"][1][-40:], "t": "0x" + l["topics"][2][-40:], "v": int(l["data"], 16) if l["data"] != "0x" else 0})
    b = e + 1
    time.sleep(0.15)
json.dump({"start": START, "end": END, "logs": out}, open("wgnk_logs.json", "w"))
print("total logs", len(out), "first block", out[0]["b"] if out else None, "end", END, "fails", fails)
print("up to snap", sum(1 for l in out if l["b"] <= SNAP))
