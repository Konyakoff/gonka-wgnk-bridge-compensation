#!/usr/bin/env python3
"""Fetch every Swap event of the Uniswap v4 pools that hold WGNK, independently of WGNK transfers, and add the transactions
that the data set does not have yet.

    python tools/collect_v4_swaps.py [--rpc-logs URL] [--skip-initialize]      # public Ethereum RPC, no API key
    ETH_RPC_LOGS=<node> python tools/collect_v4_swaps.py                       # the node for eth_getLogs from the environment

Why (v0.3): the transaction set of v0.1 and v0.2 was built from WGNK `Transfer` logs plus liquidity events. A Uniswap v4
swap that buys WGNK in one pool and sells it in another is settled inside the PoolManager and emits no WGNK transfer, so
such transactions were missing (three of them between the attack and the data freeze). Since v0.4 the scan reaches the end
of window B, block 26,476,573 (up to v0.3: the data freeze, block 26,475,449).

Writes data/raw/eth/v4_swap_events.json.gz — the reference list the checks compare the data set with:
  pools_initialize        every `Initialize` event of the PoolManager with WGNK as one of the currencies (the list of pools);
  swap, donate            every `Swap` / `Donate` event of those pools from the attack to the end of window B;
  modify_liquidity_txs    the transactions with a `ModifyLiquidity` event of those pools in the same blocks (cross-check of
                          data/raw/eth/v4_modify.parquet);
  v3_collect_protocol     for reference only: Uniswap's protocol-fee collections from the two v3 pools (no WGNK moves, the
                          transactions are not part of the data set and change no payout).
Then appends every swap transaction missing from data/raw/eth/post_txs.json.gz / post_receipts.json.gz (same fields as the
existing records, appended at the end — the order of the records is the order of summation in the model) and its block time
to block_ts.json.gz. Afterwards run tools/collect_internal.py (internal ETH transfers of the new transactions) and
tools/collect_block_miners.py (fee recipients of the new blocks). Read-only on chain; needs network.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "raw" / "eth"
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
POOL_MANAGER = "0x000000000004444c5dc75cb358380d2e3de08a90"
V3_POOLS = ("0x203ee836d417cf944133bbdd2c62b4bc7388c55d", "0xdbc0edbced03c87a7f287f9949e01c012511f117")
KEY_BLOCK, END_BLOCK = 26_443_607, 26_476_573      # attack start; end of window B (v0.4, C-31; the data freeze was block 26,475,449)
SCAN_FROM = 24_800_000                    # well before the first pool with WGNK (block 25,248,811)
TOPICS = {"initialize": "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438",
          "swap": "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f",
          "modify_liquidity": "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec",
          "donate": "0x29ef05caaff9404b7cb6d1c0e9bbae9eaa7ab2541feba1a9c4248594c08156cb",
          "v3_collect_protocol": "0x596b573906218d3411850b26a6b437d6c4522fdb43d2d2386263f86d50b8b151"}
RPC_ANY = ("https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://rpc.mevblocker.io")


def call(url: str, method: str, params: list) -> dict:
    req = urllib.request.Request(url, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "research-client"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def rpc(method: str, params: list):
    last = None
    for attempt in range(10):
        for u in RPC_ANY:
            try:
                r = call(u, method, params)
                if r.get("result") is not None:
                    return r["result"]
                last = r.get("error")
            except Exception as e:  # noqa: BLE001
                last = repr(e)[:100]
        time.sleep(3 + attempt)
    raise SystemExit(f"RPC failed: {method}: {last}")


def get_logs(url: str, flt: dict, lo: int, hi: int) -> list:
    """The public node answers at most 10,000 blocks and 10,000 logs per request; the step shrinks when it refuses."""
    out, b, step, fails = [], lo, 10_000, 0
    while b <= hi:
        e = min(b + step - 1, hi)
        try:
            r = call(url, "eth_getLogs", [{**flt, "fromBlock": hex(b), "toBlock": hex(e)}])
        except Exception:  # noqa: BLE001
            r = {"error": {"code": 0}}
        if r.get("result") is not None:
            out += r["result"]
            b, fails = e + 1, 0
        elif step > 50:                                  # the node refuses the range (too many blocks or logs): a smaller step
            step //= 2
        else:
            fails += 1
            if fails > 200:
                raise SystemExit(f"eth_getLogs keeps failing at block {b}: {r.get('error')}")
            time.sleep(6)
    return out


def s256(x: str) -> int:
    v = int(x, 16)
    return v - (1 << 256) if v >> 255 else v


def jz(name: str):
    return json.loads(gzip.decompress((RAW / name).read_bytes()))


def wz(name: str, obj, **kw) -> None:
    with open(RAW / name, "wb") as f:
        with gzip.GzipFile(filename=name[:-3], fileobj=f, mode="wb", mtime=0) as g:
            g.write(json.dumps(obj, **kw).encode())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rpc-logs", default=os.environ.get("ETH_RPC_LOGS", "https://rpc.mevblocker.io"))
    ap.add_argument("--skip-initialize", action="store_true", help="take the list of pools from v4_extra.json.gz instead of scanning Initialize events")
    args = ap.parse_args()
    known = {p["pool_id"]: p for p in jz("v4_extra.json.gz")["pools"]}
    w32 = "0x" + "0" * 24 + WGNK[2:]
    if args.skip_initialize:
        init_rows = [{"pool_id": p["pool_id"], "block": int(p["block"]), "currency0": p["currency0"], "currency1": p["currency1"]} for p in known.values()]
        init_src = "v4_extra.json.gz (no scan)"
    else:
        init = (get_logs(args.rpc_logs, {"address": POOL_MANAGER, "topics": [TOPICS["initialize"], None, w32]}, SCAN_FROM, END_BLOCK)
                + get_logs(args.rpc_logs, {"address": POOL_MANAGER, "topics": [TOPICS["initialize"], None, None, w32]}, SCAN_FROM, END_BLOCK))
        init_rows = sorted(({"pool_id": l["topics"][1], "block": int(l["blockNumber"], 16), "currency0": "0x" + l["topics"][2][-40:],
                             "currency1": "0x" + l["topics"][3][-40:]} for l in init), key=lambda r: (r["block"], r["pool_id"]))
        init_src = f"PoolManager Initialize events with WGNK as currency0 or currency1, blocks {SCAN_FROM:,}-{END_BLOCK:,}"
    ids = sorted({r["pool_id"] for r in init_rows})
    if set(ids) != set(known):
        raise SystemExit(f"pools with WGNK on chain differ from v4_extra.json.gz: on chain only {sorted(set(ids) - set(known))}, in the data only {sorted(set(known) - set(ids))}")
    print("pools with WGNK:", len(ids), flush=True)

    def events(topic: str) -> list:
        ev = get_logs(args.rpc_logs, {"address": POOL_MANAGER, "topics": [TOPICS[topic], ids]}, KEY_BLOCK, END_BLOCK)
        return sorted(ev, key=lambda l: (int(l["blockNumber"], 16), int(l["logIndex"], 16)))

    swap = [{"block": int(l["blockNumber"], 16), "tx_hash": l["transactionHash"], "log_index": int(l["logIndex"], 16), "pool_id": l["topics"][1],
             "sender": "0x" + l["topics"][2][-40:], "amount0": str(s256(l["data"][2:66])), "amount1": str(s256(l["data"][66:130]))} for l in events("swap")]
    donate = [{"block": int(l["blockNumber"], 16), "tx_hash": l["transactionHash"], "log_index": int(l["logIndex"], 16), "pool_id": l["topics"][1]} for l in events("donate")]
    modify_txs = sorted({l["transactionHash"] for l in events("modify_liquidity")})
    cp = []
    for p in V3_POOLS:
        cp += get_logs(args.rpc_logs, {"address": p, "topics": [TOPICS["v3_collect_protocol"]]}, KEY_BLOCK, END_BLOCK)
    cp_rows = sorted(({"block": int(l["blockNumber"], 16), "tx_hash": l["transactionHash"], "log_index": int(l["logIndex"], 16), "pool": l["address"].lower(),
                       "amount0": str(int(l["data"][2:66], 16)), "amount1": str(int(l["data"][66:130], 16))} for l in cp), key=lambda r: (r["block"], r["log_index"]))
    # the address of a node given in the environment may carry a key: it is never written into the data
    node = args.rpc_logs if args.rpc_logs in RPC_ANY else "a node given in the environment, address not recorded"
    out = {"source": f"Ethereum RPC eth_getLogs ({node}), PoolManager {POOL_MANAGER}", "blocks": [KEY_BLOCK, END_BLOCK], "topics": TOPICS,
           "pools_source": init_src, "pools_initialize": init_rows, "swap": swap, "donate": donate, "modify_liquidity_txs": modify_txs,
           "v3_collect_protocol_note": "reference only: Uniswap's protocol-fee collections from the two v3 pools; no WGNK moves; not part of the transaction set",
           "v3_collect_protocol": cp_rows}
    wz("v4_swap_events.json.gz", out, separators=(",", ":"))
    print(f"swap events {len(swap)} in {len({r['tx_hash'] for r in swap})} transactions; donate {len(donate)}; transactions with ModifyLiquidity {len(modify_txs)}; "
          f"v3 CollectProtocol {len(cp_rows)} events in {len({r['tx_hash'] for r in cp_rows})} transactions", flush=True)

    txs, rcs, bts = jz("post_txs.json.gz"), jz("post_receipts.json.gz"), jz("block_ts.json.gz")
    missing = sorted({(r["block"], r["tx_hash"]) for r in swap if r["tx_hash"] not in rcs})
    for b, h in missing:
        t, r = rpc("eth_getTransactionByHash", [h]), rpc("eth_getTransactionReceipt", [h])
        txs[h] = {"from": t["from"].lower(), "to": (t["to"] or "").lower(), "value": t["value"], "blockNumber": t["blockNumber"],
                  "transactionIndex": t["transactionIndex"], "input": (t["input"] or "")[:10], "nonce": t["nonce"]}
        rcs[h] = {"status": r["status"], "from": r["from"].lower(), "to": (r["to"] or "").lower(), "gasUsed": r["gasUsed"], "effectiveGasPrice": r["effectiveGasPrice"],
                  "logs": [{"address": lg["address"].lower(), "topics": lg["topics"], "data": lg["data"], "logIndex": lg["logIndex"]} for lg in r["logs"]]}
        if str(b) not in bts:
            bts[str(b)] = int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
        print("added", b, h, flush=True)
    if missing:
        wz("post_txs.json.gz", txs, indent=1)
        wz("post_receipts.json.gz", rcs, indent=1)
        wz("block_ts.json.gz", bts, indent=1)
    lost = sorted(set(modify_txs) - set(rcs))
    print(f"transactions added: {len(missing)}; data set now {len(rcs)}; ModifyLiquidity transactions missing from the data set: {len(lost)}")
    return 1 if lost else 0


if __name__ == "__main__":
    raise SystemExit(main())
