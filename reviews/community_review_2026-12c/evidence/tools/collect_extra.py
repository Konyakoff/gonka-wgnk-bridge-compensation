#!/usr/bin/env python3
"""Шаг 5 сбора (сеть): точечные факты для лестницы.

- AugustusFeeVault: учёт по счетам на блоке снимка — allocatedFees(WGNK), getUnallocatedFees(WGNK), fees по каждому счёту,
  которому когда-либо регистрировались комиссии в WGNK (счета берутся из вызовов registerFees в трассировках).
- DeBridgeGate: учёт по токену на блоке снимка — getDebridge(id), getDebridgeFeeInfo(id).
- Адреса-кандидаты (названные контрактами, проверяющим, операторы из истории): вид адреса на снимке и сейчас в Ethereum,
  число отправленных транзакций, есть ли строка в реестре v0.3.
Результат: 01_raw/eth/extra/*.json.
"""
import csv, json, sys, glob
sys.dont_write_bytecode = True
from lib import RAW, REPO, ROOT, SNAP, WGNK, addr_of, call, load, pad, rpc, save, sel   # noqa: E402
from collect_basics import source                                                      # noqa: E402

VAULT = "0x00700052c0608f670705380a4900e0a8080010cc"
GATE = "0x43de2d77bf8027e25dbd179b491e8d64f38398aa"


def u(to, data, blk=SNAP):
    w = call("eth", to, data, blk)
    return int(w, 16) if w and w != "0x" and len(w) <= 66 else (w if w else None)


def walk(node, fn):
    fn(node)
    for c in node.get("calls") or []:
        walk(c, fn)


def augustus():
    tr = load(f"eth/transfers/{VAULT}.json")
    accounts, reg = set(), sel("registerFees((address[],address,uint256[]))")
    for h in dict.fromkeys(x["tx"] for x in tr["in_transfers"]):
        t = rpc("eth", "debug_traceTransaction", [h, {"tracer": "callTracer"}], soft=True)
        def f(n):
            if (n.get("to") or "").lower() == VAULT and (n.get("input") or "").startswith(reg):
                d = n["input"][10:]
                words = [d[i:i + 64] for i in range(0, len(d), 64)]
                # struct (address[] addresses, address token, uint256[] fees): ищем слова, похожие на адреса (кроме токена)
                for w in words:
                    if w[:24] == "0" * 24 and int(w, 16) >> 96 and "0x" + w[24:] != WGNK:
                        accounts.add("0x" + w[24:])
        if isinstance(t, dict) and t.get("to"):
            walk(t, f)
    out = {"snapshot_block": SNAP, "register_selector": reg, "wgnk_balance": str(u(WGNK, sel("balanceOf(address)") + pad(VAULT))),
           "allocatedFees": str(u(VAULT, sel("allocatedFees(address)") + pad(WGNK))), "getUnallocatedFees": str(u(VAULT, sel("getUnallocatedFees(address)") + pad(WGNK))),
           "accounts": {}}
    for a in sorted(accounts):
        s, n = u(VAULT, sel("getBalance(address,address)") + pad(WGNK) + pad(a)), u(VAULT, sel("getBalance(address,address)") + pad(WGNK) + pad(a), "latest")
        out["accounts"][a] = {"fees_at_snapshot": str(s), "fees_now": str(n)}
    out["sum_of_accounts_at_snapshot"] = str(sum(int(v["fees_at_snapshot"]) for v in out["accounts"].values()))
    save("eth/extra/augustus_fee_vault.json", out)
    print("augustus", {k: v for k, v in out.items() if k != "accounts"}, {k: v for k, v in out["accounts"].items() if v["fees_at_snapshot"] != "0"})
    return [a for a, v in out["accounts"].items() if v["fees_at_snapshot"] != "0"]


def debridge():
    did = call("eth", GATE, sel("getDebridgeId(uint256,address)") + f"{1:064x}" + pad(WGNK), SNAP)
    out = {"debridge_id": did, "wgnk_balance_at_snapshot": str(u(WGNK, sel("balanceOf(address)") + pad(GATE)))}
    for name in ("getDebridge(bytes32)", "getDebridgeFeeInfo(bytes32)"):
        w = call("eth", GATE, sel(name) + did[2:], SNAP)
        out[name] = [str(int(w[2 + 64 * i:66 + 64 * i], 16)) if int(w[2 + 64 * i:66 + 64 * i], 16) >> 160 == 0 and not (int(w[2 + 64 * i:66 + 64 * i], 16) >> 96) else "0x" + w[26 + 64 * i:66 + 64 * i]
                     for i in range((len(w) - 2) // 64)] if w else None
    save("eth/extra/debridge_gate.json", out)
    print("debridge", out)


def kinds(extra):
    reg = {r["payee_eth_address"].lower(): r for r in csv.DictReader(open(REPO / "registers" / "register_detailed.csv"))}
    cand = {}
    for r in csv.reader(open(ROOT / "00_inputs" / "проверяющий" / "sheet_2.csv")):
        if len(r) > 2 and r[2].startswith("0x"):
            cand.setdefault(r[2].lower(), set()).add("предложен проверяющим для " + r[1][:10])
    for f in glob.glob(str(RAW / "eth" / "basics" / "*.json")):
        b = json.load(open(f))
        for k, v in b["views"].items():
            for lab in ("snapshot", "now"):
                x = v.get(lab)
                if isinstance(x, str) and x.startswith("0x") and len(x) == 42 and int(x, 16) > 0xffff and k not in ("WETH()", "weth()", "implementation()", "tokenImplementation()", "entryPoint()", "wormhole()"):
                    cand.setdefault(x.lower(), set()).add(f"{k} контракта {b['address'][:10]} ({'снимок' if lab == 'snapshot' else 'сейчас'})")
    for f in glob.glob(str(RAW / "eth" / "txs" / "*.json")):
        t = json.load(open(f)); a = f.split("/")[-1][:-5]
        for s, n in t["summary"]["tx_senders"]:
            cand.setdefault(s, set()).add(f"отправитель {n} транзакций с выводом WGNK из {a[:10]}")
    for a in extra:
        cand.setdefault(a, set()).add("счёт в учёте AugustusFeeVault")
    out = {}
    for a in sorted(cand):
        cs, cn = rpc("eth", "eth_getCode", [a, hex(SNAP)]), rpc("eth", "eth_getCode", [a, "latest"])
        kind = "адрес с ключом" if cn == "0x" else ("адрес с ключом и делегированием EIP-7702" if cn.startswith("0xef0100") else "контракт")
        rec = {"roles": sorted(cand[a]), "kind_now": kind, "code_bytes_snapshot": (len(cs) - 2) // 2, "code_bytes_now": (len(cn) - 2) // 2,
               "transactions_sent": int(rpc("eth", "eth_getTransactionCount", [a, "latest"]), 16),
               "in_register_v0.3": a in reg, "register_category": reg.get(a, {}).get("category"), "register_v1_gnk": reg.get(a, {}).get("v1_gnk"),
               "register_paid_v1": reg.get(a, {}).get("v1_paid")}
        if kind == "контракт":
            s = source(a)
            rec["source_name"] = s["name"]; rec["published"] = s["published"]
            for fn in ("getOwners()", "getThreshold()", "owner()"):
                w = call("eth", a, sel(fn), "latest")
                if w and w != "0x":
                    rec[fn] = (int(w[66:130], 16) if fn == "getOwners()" and len(w) > 130 else (addr_of(w) or str(int(w, 16)) if len(w) == 66 else w[:80]))
        out[a] = rec
    save("eth/extra/candidates.json", out)
    for a, r in out.items():
        print(a, "|", r["kind_now"], r.get("source_name") or "", "| nonce", r["transactions_sent"], "| в реестре:", r["in_register_v0.3"], r["register_category"] or "", "|", "; ".join(r["roles"])[:200])


if __name__ == "__main__":
    acc = augustus()
    debridge()
    kinds(acc)
