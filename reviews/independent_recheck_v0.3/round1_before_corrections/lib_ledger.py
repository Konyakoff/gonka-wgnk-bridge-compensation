"""Собственная книга движений по сырым данным модели (не код модели): по каждой транзакции — чистое изменение WGNK и денег у каждого адреса."""
import json
from collections import defaultdict
WG = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
USDT, USDC = "0xdac17f958d2ee523a2206206994597c13d831ec7", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
WETH, DAI = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2", "0x6b175474e89094c44da98b954eedeac495271d0f"
MONEY = {USDT: ("USDT", 6), USDC: ("USDC", 6), WETH: ("WETH", 18), DAI: ("DAI", 18)}
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
NPM, POSM = "0xc36442b4a4522e871399cd717abdd847ab11fe88", "0xbd216513d74c8cf14cf4747e6aaa6420ff64ee9e"
V3 = {"0x203ee836d417cf944133bbdd2c62b4bc7388c55d", "0xdbc0edbced03c87a7f287f9949e01c012511f117"}
TT = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
DEP, WDR = "0xe1fffcc4923d04b559f4d29a8bfc6cda04eb5b0d3c460751c2402c5c5cc9109c", "0x7fcf532c15f0a6db0bd6d0e038bea71d30d808c7d98cb3bf7268a95bf5081b65"
V4SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
V4MOD = "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec"
h2i = lambda x: 0 if x in (None, "0x", "") else (int(x, 16) if isinstance(x, str) else int(x))
s256 = lambda x: (int(x, 16) - (1 << 256)) if int(x, 16) >> 255 else int(x, 16)
ad = lambda t: "0x" + t[-40:].lower()


def load(raw):
    j = lambda p: json.load(open(f"{raw}/{p}"))
    return {"txs": j("eth/post_txs.json"), "rcs": j("eth/post_receipts.json"), "ints": j("eth/post_internal.json"),
            "px": {int(k): v for k, v in j("eth/eth_usd.json").items()}, "v4x": j("eth/v4_extra.json"), "miner": j("eth/block_miner.json"), "bts": j("eth/block_ts.json")}


def price(d, block):
    b = block // 25 * 25
    return d["px"][b] if b in d["px"] else d["px"][min(d["px"], key=lambda k: abs(k - b))]


def ledger(d, h, rc=None, tx=None, ints=None):
    """→ dict: dw[addr] (WGNK), tok[addr][sym] (кол-во, ETH и WETH раздельно), nft[(contract,id)] = [(from,to)], other[addr] = set(token), events."""
    rc = rc or d["rcs"][h]; tx = tx or d["txs"].get(h) or {}
    ints = ints if ints is not None else (d["ints"].get(h) or [])
    dw, tok, other, nft, v4s, v4m = defaultdict(int), defaultdict(lambda: defaultdict(float)), defaultdict(set), [], [], []
    for lg in rc["logs"]:
        a = lg["address"].lower(); tp = lg["topics"]; t0 = tp[0] if tp else None
        if t0 == TT and len(tp) == 3:
            f, to = ad(tp[1]), ad(tp[2]); v = h2i(lg["data"])
            if a == WG:
                dw[f] -= v; dw[to] += v
            elif a in MONEY:
                s, dec = MONEY[a]; tok[f][s] -= v / 10 ** dec; tok[to][s] += v / 10 ** dec
            else:
                other[f].add(a); other[to].add(a)
        elif t0 == TT and len(tp) == 4:
            nft.append((a, h2i(tp[3]), ad(tp[1]), ad(tp[2])))
        elif a == WETH and t0 in (DEP, WDR) and len(tp) == 2:
            tok[ad(tp[1])]["WETH"] += (1 if t0 == DEP else -1) * h2i(lg["data"]) / 1e18
        elif a == PM and t0 == V4SWAP:
            dd = lg["data"][2:]; v4s.append((tp[1].lower(), ad(tp[2]), s256(dd[0:64]), s256(dd[64:128])))
        elif a == PM and t0 == V4MOD:
            dd = lg["data"][2:]; v4m.append((tp[1].lower(), ad(tp[2]), s256(dd[128:192]), int(dd[192:256], 16)))
    val = h2i(tx.get("value")) / 1e18
    if val:
        tok[(tx.get("from") or "").lower()]["ETH"] -= val; tok[(tx.get("to") or "").lower()]["ETH"] += val
    for it in ints:
        if it.get("isError") not in (None, "0"):
            continue
        v = int(it["value"]) / 1e18
        if v:
            tok[it["from"]]["ETH"] -= v; tok[it["to"]]["ETH"] += v
    return {"dw": {a: v / 1e9 for a, v in dw.items() if v}, "tok": {a: {k: v for k, v in t.items() if abs(v) > 1e-12} for a, t in tok.items()},
            "other": other, "nft": nft, "v4swap": v4s, "v4mod": v4m, "block": h2i(tx.get("blockNumber")), "from": (tx.get("from") or "").lower(), "to": (tx.get("to") or "").lower()}


def usd(t, px):
    return sum(v * (px if k in ("ETH", "WETH") else 1.0) for k, v in t.items())
