#!/usr/bin/env python3
"""Шаг 8 (без сети): кто платил деньги в сделках двух контрактов, у которых на снимке не было WGNK (их сумма — USDT / ETH).
По квитанциям пакета (data/raw/eth/post_receipts.json.gz): в каждой транзакции, где контракт получил WGNK, — переводы USDT, USDC и WETH
(от кого и кому) и отправитель транзакции. Результат: 01_raw/eth/extra/money_payers.json."""
import gzip, json, sys
from collections import Counter
sys.dont_write_bytecode = True
from lib import REPO, TRANSFER, load, save                                        # noqa: E402

TOK = {"0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6), "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6), "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": ("WETH", 18)}
rc = json.loads(gzip.decompress((REPO / "data/raw/eth/post_receipts.json.gz").read_bytes()))
txs = json.loads(gzip.decompress((REPO / "data/raw/eth/post_txs.json.gz").read_bytes()))
out = {}
for a in ("0x0faeb60e1b406c2f84454f169a2512a5792e1aa8", "0xead01808c8b8271f0a150cafee9a9e65dc79d4f1"):
    tr = load(f"eth/transfers/{a}.json")
    hs = list(dict.fromkeys([x["tx"] for x in tr["in_transfers"]] + [x["tx"] for x in tr["out_transfers"]]))
    rows, payers, senders, missing = [], Counter(), Counter(), 0
    for h in hs:
        r = rc.get(h)
        if not r:
            missing += 1
            continue
        t = txs.get(h) or {}
        snd = (t.get("from") or r.get("from") or "").lower()
        senders[snd] += 1
        moves = []
        for lg in r.get("logs", []):
            tk = TOK.get(lg["address"].lower())
            if tk and lg["topics"][0] == TRANSFER and len(lg["topics"]) == 3:
                f, to, v = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:], int(lg["data"], 16)
                moves.append({"token": tk[0], "from": f, "to": to, "amount": v / 10 ** tk[1]})
        first = next((m for m in moves if m["token"] in ("USDT", "USDC", "WETH")), None)
        if first:
            payers[(first["token"], first["from"])] += 1
        rows.append({"tx": h, "sender": snd, "money_transfers": moves[:8]})
    out[a] = {"transactions": len(hs), "receipts_missing": missing, "tx_senders": senders.most_common(), "first_money_transfer_from": [[k[0], k[1], n] for k, n in payers.most_common()], "rows": rows}
    print(a, "tx", len(hs), "нет квитанций", missing, "| отправители", [(s[:10], n) for s, n in senders.most_common(9)], "| первый денежный перевод от", [(k[0], k[1][:12], n) for k, n in payers.most_common(4)])
save("eth/extra/money_payers.json", out)
r = out["0xead01808c8b8271f0a150cafee9a9e65dc79d4f1"]["rows"]
for x in r:
    print(x["tx"][:12], x["sender"][:12], [(m["token"], m["from"][:10], "->", m["to"][:10], round(m["amount"], 9)) for m in x["money_transfers"]])
