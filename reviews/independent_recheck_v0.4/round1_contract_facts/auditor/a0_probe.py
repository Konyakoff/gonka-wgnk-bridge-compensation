from lib import rpc, call, sel, pad, addr_of, etherscan, SNAP, WGNK
import json
for src in ("public", "public_hist"):
    try:
        print(src, "blockNumber", int(rpc("eth", "eth_blockNumber", [], source=src), 16))
    except Exception as e:
        print(src, "ERR", e)
# balanceOf at snapshot on hist node
t = "0x3ee18b2214aff97000d974cf647e7c347e8fa585"
for src in ("public_hist", "public", "alchemy"):
    try:
        r = call("eth", WGNK, sel("balanceOf(address)") + pad(t), SNAP, source=src)
        print(src, "balanceOf@SNAP", None if r is None else int(r, 16))
    except Exception as e:
        print(src, "ERR", e)
print("decimals", int(call("eth", WGNK, sel("decimals()"), SNAP, source="public_hist"), 16))
# logs probe
for src in ("public_hist", "public"):
    try:
        r = rpc("eth", "eth_getLogs", [{"address": WGNK, "fromBlock": hex(SNAP - 9999), "toBlock": hex(SNAP),
              "topics": ["0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"]}], source=src, soft=True)
        print(src, "logs", len(r) if isinstance(r, list) else r)
    except Exception as e:
        print(src, "ERR", e)
r = etherscan(1, module="contract", action="getcontractcreation", contractaddresses=WGNK)
print("creation", r.get("status"), [(x.get("blockNumber"), x.get("txHash")) for x in r.get("result", [])] if isinstance(r.get("result"), list) else r.get("result"))
