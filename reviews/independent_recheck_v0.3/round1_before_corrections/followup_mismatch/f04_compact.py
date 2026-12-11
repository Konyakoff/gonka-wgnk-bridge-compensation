"""Сжатый просмотр: строки чека с участием адресов журнала + куда ушла разница + проверка полноты внутренних переводов ETH."""
import csv, json, sys
from flib import *
d = load()
fl = list(csv.DictReader(open("f01_flags.csv")))
sel = [int(x) for x in sys.argv[1:]] or range(1, len(fl) + 1)
BUILD = {"0x4838b106fce9647bdf1e7877bf73ce8b0bad5f97", "0x95222290dd7278aa3ddd389cc1e1d165cc4bafe5", "0xdafea492d9c6733ae3d56b7ed1adb60692c98bc5",
         "0x1f9090aae28b8a3dceadf281b0f12828e676c326", "0x388c818ca8b9251b393131c08a736a67ccb19297", "0xdf1fb1568b77207524d6f0cffff7a269d0aa9cc1"}
for n in sel:
    r = fl[n - 1]; h = r["tx"]; L = ledger(d, h); px = L["px"]
    js = d["jr"].get(h, []); ja = {j["address"] for j in js}
    print(f"\n=== #{n} {h} blk {L['block']} {'A' if L['block'] <= T1 else 'B'} from {lab(L['from'])} to {lab(L['to'])} sel {L['sel']} miner {lab(L['miner'] or '')} | {r['flag']} poolB {float(r['pool_buy_usd']):.2f} poolS {float(r['pool_sell_usd']):.2f} attrB {float(r['attr_buy_usd']):.2f} attrS {float(r['attr_sell_usd']):.2f}")
    short = {lab(a) for a in ja}
    for ln in L["lines"]:
        if any(s in ln for s in short) or "v3.Swap v3pool" in ln or "[WGNK" in ln:
            print(ln[:200])
    # проверка WETH: внутренние переводы контракта WETH согласованы с событиями
    wd = sum(float(x.split()[3]) * (1 if "withdraw" in x else -1) for x in L["lines"] if "WETH withdraw" in x or "WETH deposit" in x)
    weth_eth = -L["tok"].get(WETH, {}).get("ETH", 0.0)
    ok = abs(wd - weth_eth) < 2e-6
    print(f"  WETH-check: events net withdraw {wd:.6f} vs internal ETH out of WETH {weth_eth:.6f} {'OK' if ok else '!!! MISMATCH'}; ints_collected={L['ints_collected']}")
    oth = []
    for a in sorted(set(L["tok"]) | set(L["dw"])):
        if a in ja or a in V3 or a == WETH: continue
        t = L["tok"].get(a, {}); u = usd(t, px); w = L["dw"].get(a, 0)
        if abs(u) < 0.05 and abs(w) < 1: continue
        role = "builder/miner" if (a in BUILD or a == L["miner"]) else "tx.from" if a == L["from"] else "tx.to" if a == L["to"] else LABEL.get(a, "")
        two = len([v for v in t.values() if abs(v) > 1e-9]) > 1
        oth.append(f"{lab(a)}[{role}{'/2leg' if two else ''}{'/paid' + paid(d, a) if a in d['reg'] else ''}] usd {u:+.2f}{f' dW {w:+.1f}' if abs(w) >= 1 else ''} {json.dumps({k: round(v, 4) for k, v in t.items()})}")
    print("  others: " + "\n          ".join(oth))
    for j in js:
        a = j["address"]; own = L["tok"].get(a, {})
        print(f"  J {a} paid[{paid(d, a)}] dW {float(j['d_wgnk']):.4f} d_usd {float(j['d_usd']):.4f} tok {j['tokens']} own {json.dumps({k: round(v, 6) for k, v in own.items()})} via {j['via_third_party']} how {j['valued_how']} {('oth:' + str(L['other'].get(a))) if L['other'].get(a) else ''}{' TXFROM' if a == L['from'] else ''}")
        if j["via_detail"]: print("     detail", j["via_detail"][:400])
