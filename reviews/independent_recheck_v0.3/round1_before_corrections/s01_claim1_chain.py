"""Претензия 1: пять транзакций рецензента — чеки из сети, все движения WGNK/USDT/USDC/DAI/WETH."""
import json
from lib_rpc import receipt, tx, block, h2i, addr
TT = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
TOK = {"0x972a7a92d92796a98801a8818bcf91f1648f2f68": ("WGNK", 9), "0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6),
       "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6), "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": ("WETH", 18),
       "0x6b175474e89094c44da98b954eedeac495271d0f": ("DAI", 18)}
TXS = ["0x7bbe773af19db7cbd28aff95ca8fc70f1c4816f46f818b96989ac635a4e5fb95", "0x6fd976de81572d06f1f72f162c79bc3f473f4b5b03024fe01ce984df5ff5f7b8",
       "0x6058c002ec6e06bfacfedbfb7f25a79ab6844c1734943c5b2e72c31237eb78a4", "0x1e987acbbe605044a2d0b96303d17ed1bf6b2162969d437fa8c8f87fa78e3ac2",
       "0xfa1babbd8ec7d8360dcdd1a74627014c9f64c384f2ce89567c51ec20629bb929"]
out = []
for h in TXS:
    rc, t = receipt(h), tx(h)
    b = block(h2i(rc["blockNumber"]))
    import datetime
    ts = datetime.datetime.utcfromtimestamp(h2i(b["timestamp"])).isoformat()
    print(f"\n{h}\n block {h2i(rc['blockNumber'])} {ts}Z status {rc['status']} from {t['from']} to {t['to']} value {h2i(t['value'])/1e18} gasUsed {h2i(rc['gasUsed'])} gasPrice {h2i(rc['effectiveGasPrice'])/1e9:.4f} gwei")
    for lg in rc["logs"]:
        a = lg["address"].lower()
        if lg["topics"] and lg["topics"][0] == TT and a in TOK and len(lg["topics"]) == 3:
            s, d = TOK[a]
            v = h2i(lg["data"]) / 10 ** d
            print(f"   log {h2i(lg['logIndex']):>4} {s:<5}{v:>20.9f} {addr(lg['topics'][1])} -> {addr(lg['topics'][2])}")
            out.append({"tx": h, "block": h2i(rc["blockNumber"]), "time": ts, "token": s, "amount": v, "from": addr(lg["topics"][1]), "to": addr(lg["topics"][2])})
        elif lg["topics"] and lg["topics"][0] == TT:
            print(f"   log {h2i(lg['logIndex']):>4} other-token {a} {addr(lg['topics'][1])} -> {addr(lg['topics'][2])}")
json.dump(out, open("s01_claim1_chain.json", "w"), indent=1)
