"""Загрузка сырых данных базовой версии v0.2 (только чтение) и книга движений по транзакции. Без pandas."""
import csv, gzip, json, sys
from collections import defaultdict
B = "<work-root>/00_baseline_v0.2"
WG = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
USDT, USDC = "0xdac17f958d2ee523a2206206994597c13d831ec7", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
WETH, DAI = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2", "0x6b175474e89094c44da98b954eedeac495271d0f"
MONEY = {USDT: ("USDT", 6), USDC: ("USDC", 6), WETH: ("WETH", 18), DAI: ("DAI", 18)}
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
V3 = {"0x203ee836d417cf944133bbdd2c62b4bc7388c55d": "v3pool-203e", "0xdbc0edbced03c87a7f287f9949e01c012511f117": "v3pool-dbc0"}
TT = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
DEP, WDR = "0xe1fffcc4923d04b559f4d29a8bfc6cda04eb5b0d3c460751c2402c5c5cc9109c", "0x7fcf532c15f0a6db0bd6d0e038bea71d30d808c7d98cb3bf7268a95bf5081b65"
V4SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
V3SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
LABEL = {WG: "WGNK", WETH: "WETH-c", PM: "v4PM", **V3,
    "0x0000000000000000000000000000000000000000": "ZERO",
    "0x000000000022d473030f116ddee9f6b43ac78ba3": "Permit2", "0x66a9893cc07d91d95644aedd05d03f95e1dba8af": "UniUR-v4",
    "0x3fc91a3afd70395cd496c647d5a6cc9d4b2b7fad": "UniUR", "0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45": "SwapRouter02",
    "0xe592427a0aece92de3edee1f18e0157c05861564": "SwapRouter", "0x111111125421ca6dc452d289314280a0f8842a65": "1inch-v6",
    "0x9008d19f58aabd9ed0d60971565aa8510560ab41": "CoW", "0x881d40237659c251811cec9c364ef91dc08d300c": "MetaMask",
    "0xdef1c0ded9bec7f1a1670819833240f027b25eff": "0x", "0x6131b5fae19ea4f9d964eac0408e4408b66337b5": "Kyber",
    "0x00000011f84b9aa48e5f8aa8b9897600006289be": "UniswapX", "0x0000000071727de22e5e9d8baf0edac6f37da032": "EP0.7",
    "0x4337084d9e255ff0702461cf8895ce9e3b5ff108": "EP0.8", "0xf6e72db5454dd049d0788e411b06cfaf16853042": "PSM", "0x37305b1cd40574e4c5ce33f8e8306be057fd7341": "PSMpocket"}
h2i = lambda x: 0 if x in (None, "0x", "") else (int(x, 16) if isinstance(x, str) else int(x))
s256 = lambda x: (int(x, 16) - (1 << 256)) if int(x, 16) >> 255 else int(x, 16)
ad = lambda t: "0x" + t[-40:].lower()
T1 = 26445519


def load():
    j = lambda p: json.load(gzip.open(f"{B}/data/raw/eth/{p}.json.gz"))
    d = {"txs": j("post_txs"), "rcs": j("post_receipts"), "ints": j("post_internal"), "px": {int(k): v for k, v in j("eth_usd").items()},
         "v4x": j("v4_extra"), "miner": j("block_miner")}
    d["v4p"] = {p["pool_id"].lower(): p for p in d["v4x"]["pools"]}
    d["jr"] = defaultdict(list)
    for r in csv.DictReader(open(f"{B}/model/tx_deltas_windows.csv")):
        d["jr"][r["tx_hash"]].append(r)
    d["reg"] = {r["payee_eth_address"]: r for r in csv.DictReader(open(f"{B}/registers/register_detailed.csv"))}
    return d


def price(d, block):
    b = block // 25 * 25
    return d["px"][b] if b in d["px"] else d["px"][min(d["px"], key=lambda k: abs(k - b))]


def lab(a):
    return LABEL.get(a) or (a[:8] + "…" + a[-4:])


def ledger(d, h):
    rc = d["rcs"][h]; tx = d["txs"].get(h) or {}; ints = d["ints"].get(h)
    dw, tok, other = defaultdict(int), defaultdict(lambda: defaultdict(float)), defaultdict(lambda: defaultdict(int))
    lines = []
    for lg in rc["logs"]:
        a = lg["address"].lower(); tp = lg["topics"]; t0 = tp[0] if tp else None; li = h2i(lg.get("logIndex"))
        if t0 == TT and len(tp) == 3:
            f, to = ad(tp[1]), ad(tp[2]); v = h2i(lg["data"])
            if a == WG:
                dw[f] -= v; dw[to] += v; lines.append(f"  {li:>4} WGNK {v/1e9:>20.6f} {lab(f)} -> {lab(to)}")
            elif a in MONEY:
                s, dec = MONEY[a]; tok[f][s] -= v / 10 ** dec; tok[to][s] += v / 10 ** dec
                lines.append(f"  {li:>4} {s:<4} {v/10**dec:>20.6f} {lab(f)} -> {lab(to)}")
            else:
                other[f][a] -= v; other[to][a] += v; lines.append(f"  {li:>4} tok {a[:10]} raw {v} {lab(f)} -> {lab(to)}")
        elif a == WETH and t0 in (DEP, WDR) and len(tp) == 2:
            tok[ad(tp[1])]["WETH"] += (1 if t0 == DEP else -1) * h2i(lg["data"]) / 1e18
            lines.append(f"  {li:>4} WETH {'deposit' if t0 == DEP else 'withdraw'} {h2i(lg['data'])/1e18:.6f} by {lab(ad(tp[1]))}")
        elif a == PM and t0 == V4SWAP:
            dd = lg["data"][2:]; p = d["v4p"].get(tp[1].lower())
            pd_ = f"{lab(p['currency0'])}/{lab(p['currency1'])}" if p else "NOT-WGNK-pool"
            lines.append(f"  {li:>4} v4.Swap {tp[1][:10]} [{pd_}] sender {lab(ad(tp[2]))} a0 {s256(dd[0:64])} a1 {s256(dd[64:128])}")
        elif a in V3 and t0 == V3SWAP:
            dd = lg["data"][2:]
            lines.append(f"  {li:>4} v3.Swap {V3[a]} sender {lab(ad(tp[1]))} rcpt {lab(ad(tp[2]))} WGNK {s256(dd[0:64])/1e9:.6f} USDT {s256(dd[64:128])/1e6:.6f}")
        elif t0 == V3SWAP:
            dd = lg["data"][2:]
            lines.append(f"  {li:>4} v3.Swap OTHER pool {a[:10]} sender {lab(ad(tp[1]))} rcpt {lab(ad(tp[2]))} a0 {s256(dd[0:64])} a1 {s256(dd[64:128])}")
    val = h2i(tx.get("value")) / 1e18
    fr, to_ = (tx.get("from") or "").lower(), (tx.get("to") or "").lower()
    if val:
        tok[fr]["ETH"] -= val; tok[to_]["ETH"] += val; lines.append(f"  tx.value ETH {val:.6f} {lab(fr)} -> {lab(to_)}")
    if ints is None:
        lines.append("  internal: NOT COLLECTED")
    for it in ints or []:
        if it.get("isError") not in (None, "0"):
            continue
        v = int(it["value"]) / 1e18
        if v:
            tok[it["from"]]["ETH"] -= v; tok[it["to"]]["ETH"] += v; lines.append(f"  int ETH {v:.6f} {lab(it['from'])} -> {lab(it['to'])}")
    blk = h2i(tx.get("blockNumber"))
    return {"dw": {a: v / 1e9 for a, v in dw.items() if v}, "tok": {a: {k: v for k, v in t.items() if abs(v) > 1e-12} for a, t in tok.items()},
            "other": {a: {k: v for k, v in t.items() if v} for a, t in other.items()}, "lines": lines, "block": blk, "from": fr, "to": to_,
            "px": price(d, blk), "ints_collected": ints is not None, "sel": (tx.get("input") or "")[:10], "miner": d["miner"].get(str(blk))}


def usd(t, px):
    return sum(v * (px if k in ("ETH", "WETH") else 1.0) for k, v in t.items())


def paid(d, a):
    r = d["reg"].get(a)
    if not r: return "нет в реестре"
    return "".join(str(i) for i in (1, 2, 3) if r[f"v{i}_paid"] == "True") or "0"
