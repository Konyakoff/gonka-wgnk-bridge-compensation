"""Итоговая таблица вердиктов по всем помеченным транзакциям (шаблон назначен вручную после просмотра f02/f04)."""
import csv, json
from flib import *
P = {"P1": ("лимитная заявка через делитель 0xc0dfdb… (комиссия 0x90cbe4…), исполнена роботом; разница — чаевые сборщику блока и доход робота", [2,3,4,8,11,13,19,21,25,28,37,40,41,42,57,62]),
     "P2": ("торговый контракт 0xd0162a… торгует по своей цене; робот замыкает сделку на пулах; разница — чаевые сборщику и доход робота", [7,15,16,17,20,22,24,27,30,31,32,34,39,43,46,51,53,54]),
     "P2+P3": ("в одной транзакции заявки 0xd0162a… и 0xa27a15…; разница — сборщик блока, комиссия 0x4f82e7…", [45]),
     "P3": ("заявки 0xa27a15… (комиссия 0x4f82e7…) исполнены роботом; разница — сборщик блока и робот", [12,35,44,60]),
     "P4": ("заявки 0x1b9a2e…/0x7f6d9a… исполнены роботом; разница — сборщик блока, робот оставил себе WGNK", [1,14]),
     "P5": ("частные пулы 0xf7c99b…/0xeba0c3… (владельцы 0xb2423d…/0xcc2ba2…): арбитраж роботов между частным пулом и пулами Uniswap; разница — робот и сборщик блока", [18,26,29,36,38,47,48,50,52,55,61]),
     "P6": ("заявки 0x024860… исполнены роботом/внешним адресом; разница — исполнитель и сборщик блока", [23,33,49]),
     "P7": ("робот 0x1f2f10… сам сторона сделки: арбитраж через токены вне списка валют, денежные ноги — его собственные", [5,6,9,10]),
     "P8": ("обмен через MetaMask Swaps: разница — комиссия сервиса на 0xe3478b…; покупателю записан весь его платёж, продавцу — полученный ETH", [56,58,59]),
     "P9": ("робот 0x00000f…: выручка ушла оператору (tx.from) и сборщику блока; модель отнесла роботу долю оператора (via_third_party); выплаты нет и не появится", [63])}
pat = {n: (k, v[0]) for k, v in P.items() for n in v[1]}
d = load(); fl = list(csv.DictReader(open("f01_flags.csv"))); out = []
assert sorted(pat) == list(range(1, len(fl) + 1))
for i, r in enumerate(fl, 1):
    h = r["tx"]; L = ledger(d, h); parts = []
    for j in d["jr"][h]:
        a = j["address"]; own = L["tok"].get(a, {}); reg = d["reg"].get(a) or {}; og = d["reg"].get(reg.get("owner_group")) or {}
        p = "".join(str(k) for k in (1, 2, 3) if reg.get(f"v{k}_paid") == "True" or og.get(f"v{k}_paid") == "True") or "нет"
        parts.append(f"{a} dWGNK {float(j['d_wgnk']):.3f} журнал {float(j['d_usd']):.4f} USD {j['tokens']} | по чеку {usd(own, L['px']):.4f} USD | выплата в вариантах: {p}")
    out.append({"n": i, "tx": h, "block": L["block"], "window": "A" if L["block"] <= T1 else "B", "flag": r["flag"], "pool_buy_usd": r["pool_buy_usd"], "pool_sell_usd": r["pool_sell_usd"],
                "attr_buy_usd": r["attr_buy_usd"], "attr_sell_usd": r["attr_sell_usd"], "diff_usd": round(float(r["diff"]), 2), "verdict": "a (в порядке)", "pattern": pat[i][0], "where_difference_went": pat[i][1], "journal_rows": " || ".join(parts)})
w = csv.DictWriter(open("f06_verdicts.csv", "w", newline=""), fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
from collections import Counter
c = Counter(o["pattern"] for o in out); s = {k: round(sum(abs(o["diff_usd"]) for o in out if o["pattern"] == k), 2) for k in c}
print(len(out), dict(c), s)
