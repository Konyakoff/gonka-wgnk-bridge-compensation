#!/usr/bin/env python3
"""Шаг 1 сбора: что такое каждый контракт и какие адреса он сам называет (сеть: Alchemy, Etherscan, открытый узел).

Для каждого контракта из таблицы решений v0.3:
  - размер кода на блоке снимка и сейчас (два источника для «сейчас»), реализация за прокси (EIP-1967, beacon, EIP-1167);
  - опубликованный исходный код и ABI (Etherscan) — для адреса и для реализации; исходники сохраняются в 01_raw/eth/sources/;
  - ответы всех функций чтения без аргументов (по ABI; без ABI — по списку обычных имён) на блоке снимка и сейчас;
  - остаток WGNK на блоке снимка (два источника) и сейчас.
Результат: 01_raw/eth/basics/<адрес>.json. Повторный запуск пропускает уже собранное (--force — пересобрать).
"""
from __future__ import annotations

import csv
import json
import sys
import time

sys.dont_write_bytecode = True
from lib import ROOT, SNAP, WGNK, RAW, addr_of, call, etherscan, load, pad, rpc, save, sel   # noqa: E402

SLOTS = {"implementation": "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc",
         "beacon": "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50",
         "admin": "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"}
COMMON = ["owner()", "admin()", "getOwner()", "treasury()", "feeRecipient()", "feeReceiver()", "feeCollector()", "beneficiary()", "recipient()", "operator()",
          "manager()", "governance()", "governor()", "vault()", "smartVault()", "collector()", "feeTo()", "pendingOwner()", "authority()", "releaser()",
          "guardian()", "executor()", "keeper()", "wallet()", "receiver()", "implementation()", "getOwners()", "getThreshold()", "name()", "version()", "VERSION()", "NAMESPACE()", "NAME()"]


def source(a: str) -> dict:
    r = etherscan(1, module="contract", action="getsourcecode", address=a)
    x = (r.get("result") or [{}])[0] if isinstance(r.get("result"), list) else {}
    abi = None
    try:
        abi = json.loads(x.get("ABI") or "")
    except Exception:                                                            # noqa: BLE001
        pass
    published = bool(x.get("SourceCode"))
    if published:
        save(f"eth/sources/{a}__{x.get('ContractName')}.json", {"address": a, "ContractName": x.get("ContractName"), "CompilerVersion": x.get("CompilerVersion"),
                                                                 "Proxy": x.get("Proxy"), "Implementation": x.get("Implementation"), "SourceCode": x.get("SourceCode"), "ABI": abi})
    return {"published": published, "name": x.get("ContractName") or None, "proxy_flag": x.get("Proxy"), "etherscan_implementation": (x.get("Implementation") or "").lower() or None, "abi": abi}


def decode(out_types: list[str], word: str | None):
    if word is None:
        return None
    if word == "0x":
        return "0x"
    if out_types == ["address"]:
        return addr_of(word[:66]) or ("0x" + word[26:66] if len(word) >= 66 else word)
    if out_types == ["address[]"] and len(word) >= 130:
        n = int(word[66:130], 16)
        return ["0x" + word[130 + 64 * i + 24:130 + 64 * (i + 1)] for i in range(min(n, 50))]
    if len(out_types) == 1 and out_types[0].startswith(("uint", "int")) and len(word) == 66:
        return str(int(word, 16))
    if out_types == ["bool"] and len(word) == 66:
        return bool(int(word, 16))
    if out_types == ["string"] and len(word) >= 130:
        try:
            n = int(word[66:130], 16)
            return bytes.fromhex(word[130:130 + 2 * n]).decode("utf-8", "replace")
        except Exception:                                                        # noqa: BLE001
            return word[:200]
    return word[:330]


def views(a: str, abi: list | None, now: int) -> dict:
    """Функции чтения без аргументов → ответы на снимке и сейчас."""
    fns = []
    if abi:
        for f in abi:
            if f.get("type") == "function" and not f.get("inputs") and f.get("stateMutability") in ("view", "pure"):
                fns.append((f["name"] + "()", [o["type"] for o in f.get("outputs", [])]))
    else:
        fns = [(s, None) for s in COMMON]
    out = {}
    for sig, types in fns:
        res = {}
        for label, blk in (("snapshot", SNAP), ("now", now)):
            w = call("eth", a, sel(sig), blk)
            if types is None:                                                    # без ABI: угадываем форму ответа
                if w is None or w == "0x":
                    res[label] = None
                elif len(w) == 66:
                    res[label] = addr_of(w) or str(int(w, 16))
                else:
                    res[label] = decode(["address[]"], w) if sig in ("getOwners()",) else decode(["string"], w)
            else:
                res[label] = decode(types, w)
        if res["snapshot"] is not None or res["now"] is not None:
            out[sig] = res
        time.sleep(0.05)
    return out


def main() -> int:
    force = "--force" in sys.argv
    notes = list(csv.DictReader(open(ROOT / "00_inputs" / "v0.3_c9a0b34" / "contract_payee_notes.csv")))
    now = int(rpc("eth", "eth_blockNumber", []), 16) - 12
    for r in notes:
        a = r["payee_eth_address"].lower()
        if load(f"eth/basics/{a}.json") and not force:
            continue
        code_snap = rpc("eth", "eth_getCode", [a, hex(SNAP)])
        code_now = rpc("eth", "eth_getCode", [a, hex(now)])
        code_now2 = rpc("eth", "eth_getCode", [a, hex(now)], source="public")
        slots = {lab: {k: addr_of(rpc("eth", "eth_getStorageAt", [a, s, hex(b)])) for k, s in SLOTS.items()} for lab, b in (("snapshot", SNAP), ("now", now))}
        impl = slots["now"]["implementation"]
        if not impl and slots["now"]["beacon"]:
            impl = addr_of(call("eth", slots["now"]["beacon"], sel("implementation()"), now))
        if not impl and code_now.startswith("0x363d3d373d3d3d363d73") and len(code_now) == 92:
            impl = "0x" + code_now[22:62]
        src = source(a)
        impl = impl or (src["etherscan_implementation"] if src["etherscan_implementation"] and src["etherscan_implementation"] != a else None)
        isrc = source(impl) if impl else None
        abi = (isrc or {}).get("abi") or src.get("abi")
        if src.get("abi") and isrc and isrc.get("abi"):
            abi = src["abi"] + isrc["abi"]
        bal = lambda blk, s="alchemy": int(call("eth", WGNK, sel("balanceOf(address)") + pad(a), blk, source=s) or "0x0", 16)   # noqa: E731
        rec = {"address": a, "read_at_block": now, "snapshot_block": SNAP,
               "code_bytes": {"snapshot": (len(code_snap) - 2) // 2, "now": (len(code_now) - 2) // 2, "now_second_source": (len(code_now2) - 2) // 2,
                              "same_code_two_sources": code_now == code_now2, "same_code_snapshot_and_now": code_snap == code_now},
               "eip1967": slots, "implementation": impl,
               "source": {k: v for k, v in src.items() if k != "abi"}, "implementation_source": ({k: v for k, v in isrc.items() if k != "abi"} if isrc else None),
               "has_abi": bool(abi), "views": views(a, abi, now),
               "wgnk_balance_units": {"snapshot": str(bal(SNAP)), "snapshot_second_source": str(bal(SNAP, "public_hist")), "now": str(bal(now))},
               "v0.3": {k: r[k] for k in ("what_it_is", "published_code", "decision", "reason")}}
        save(f"eth/basics/{a}.json", rec)
        named = {k: v["now"] for k, v in rec["views"].items() if isinstance(v["now"], str) and v["now"].startswith("0x") and len(v["now"]) == 42}
        print(a, rec["code_bytes"]["snapshot"], "|", rec["source"]["name"], "->", (rec["implementation_source"] or {}).get("name"), "| views", len(rec["views"]),
              "| bal", int(rec["wgnk_balance_units"]["snapshot"]) / 1e9, "| named:", json.dumps(named)[:300], flush=True)
    print("done; read_at_block", now)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
