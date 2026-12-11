"""Механическая часть: по каждой помеченной транзакции — строки журнала против собственных денег адреса по чеку."""
import csv, json
from flib import *
d = load()
fl = list(csv.DictReader(open("f01_flags.csv")))
out = []
for i, r in enumerate(fl):
    h = r["tx"]; L = ledger(d, h); px = L["px"]
    weth_evt = any("WETH withdraw" in x or "WETH deposit" in x for x in L["lines"])
    jaddr = set()
    for j in d["jr"].get(h, []):
        a = j["address"]; jaddr.add(a)
        own = L["tok"].get(a, {}); own_usd = usd(own, px); j_usd = float(j["d_usd"])
        jt = json.loads(j["tokens"] or "{}")
        tok_match = all(abs(jt.get(k, 0) - own.get(k, 0)) < 1e-6 for k in set(jt) | set(own))
        out.append({"n": i + 1, "tx": h, "block": L["block"], "win": "A" if L["block"] <= T1 else "B", "flag": r["flag"], "tx_diff": round(float(r["diff"]), 2),
                    "address": a, "paid": paid(d, a), "is_tx_from": a == L["from"], "d_wgnk": round(float(j["d_wgnk"]), 4), "jr_usd": round(j_usd, 4), "own_usd": round(own_usd, 4),
                    "delta": round(j_usd - own_usd, 4), "tok_match": tok_match, "via": j["via_third_party"], "how": j["valued_how"],
                    "own_other_tok": ";".join(f"{k[:10]}:{v}" for k, v in L["other"].get(a, {}).items()), "ints_collected": L["ints_collected"], "weth_evt": weth_evt,
                    "jr_tokens": j["tokens"], "own_tokens": json.dumps({k: round(v, 9) for k, v in own.items()})})
    # движения WGNK >= 1 у адресов вне журнала (кроме пулов/инфраструктуры)
    for a, v in L["dw"].items():
        if abs(v) >= 1 and a not in jaddr and a not in LABEL:
            out.append({"n": i + 1, "tx": h, "block": L["block"], "win": "A" if L["block"] <= T1 else "B", "flag": r["flag"], "tx_diff": round(float(r["diff"]), 2), "address": a, "paid": paid(d, a),
                        "d_wgnk": round(v, 4), "jr_usd": "NOT IN JOURNAL", "own_usd": round(usd(L["tok"].get(a, {}), px), 4)})
keys = ["n", "tx", "block", "win", "flag", "tx_diff", "address", "paid", "is_tx_from", "d_wgnk", "jr_usd", "own_usd", "delta", "tok_match", "via", "how", "own_other_tok", "ints_collected", "weth_evt", "jr_tokens", "own_tokens"]
w = csv.DictWriter(open("f03_rows.csv", "w", newline=""), fieldnames=keys); w.writeheader(); w.writerows(out)
for o in out:
    print(f"{o['n']:>3} {o['tx'][:10]} {o['win']} {o['flag']:<9} {o['tx_diff']:>8} | {o['address']} paid[{o['paid']}] dW {o['d_wgnk']:>14} jr {o['jr_usd']:>10} own {o['own_usd']:>10} Δ {o.get('delta','')!s:>9} m={o.get('tok_match','')!s:<5} via={(o.get('via') or '')[:10]} how={o.get('how') or ''} oth={'Y' if o.get('own_other_tok') else ''} ints={o.get('ints_collected')} weth={o.get('weth_evt')}")
