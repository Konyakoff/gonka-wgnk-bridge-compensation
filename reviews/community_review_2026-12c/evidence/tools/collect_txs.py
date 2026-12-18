#!/usr/bin/env python3
"""Шаг 3 сбора (сеть: Alchemy): кто и каким вызовом выводил WGNK из каждого контракта.

Для транзакций с исходящими переводами WGNK (все до снимка, но не больше LIMIT самых поздних, плюс до 5 после снимка)
и нескольких входящих: отправитель транзакции, адресат, селектор; по трассировке (debug_traceTransaction, callTracer) —
цепочка вызовов до контракта: кто вызвал контракт и каким селектором, и кто вызвал перевод токена.
Результат: 01_raw/eth/txs/<адрес>.json (сжатая сводка; сырые трассировки не хранятся — они воспроизводятся тем же вызовом).
"""
from __future__ import annotations

import csv
import sys
import time
from collections import Counter

sys.dont_write_bytecode = True
from lib import ROOT, SNAP, WGNK, load, rpc, save                                 # noqa: E402

LIMIT = 14


def frames_to(node: dict, target: str, path=None, out=None):
    """Все вызовы, адресованные target, с путём от корня."""
    path = (path or []) + [{"from": node.get("from"), "to": node.get("to"), "sel": (node.get("input") or "0x")[:10], "type": node.get("type")}]
    out = [] if out is None else out
    if (node.get("to") or "").lower() == target:
        out.append(path)
    for c in node.get("calls") or []:
        frames_to(c, target, path, out)
    return out


def wgnk_moves(node: dict, holder: str, out=None):
    """Вызовы transfer/transferFrom токена WGNK, которые уменьшают остаток holder: кто их вызвал."""
    out = [] if out is None else out
    if (node.get("to") or "").lower() == WGNK:
        inp = node.get("input") or ""
        if inp.startswith("0xa9059cbb") and (node.get("from") or "").lower() == holder:
            out.append({"call": "transfer", "caller": node.get("from"), "to": "0x" + inp[34:74]})
        elif inp.startswith("0x23b872dd") and inp[34:74] == holder[2:]:
            out.append({"call": "transferFrom", "caller": node.get("from"), "to": "0x" + inp[98:138]})
    for c in node.get("calls") or []:
        wgnk_moves(c, holder, out)
    return out


def one(tx: str, a: str) -> dict:
    t = rpc("eth", "eth_getTransactionByHash", [tx])
    tr = rpc("eth", "debug_traceTransaction", [tx, {"tracer": "callTracer"}], soft=True)
    rec = {"tx": tx, "block": int(t["blockNumber"], 16), "from": t["from"].lower(), "to": (t.get("to") or "").lower(), "selector": t["input"][:10]}
    if isinstance(tr, dict) and "error" in tr and "calls" not in tr:
        rec["trace_error"] = tr["error"]
        return rec
    fr = frames_to(tr, a)
    rec["calls_into_contract"] = [{"caller": p[-1]["from"], "selector": p[-1]["sel"], "type": p[-1]["type"], "depth": len(p) - 1} for p in fr][:12]
    rec["path_to_first_call"] = fr[0] if fr else None
    rec["wgnk_out_calls"] = wgnk_moves(tr, a)[:8]
    return rec


def main() -> int:
    only = [x.lower() for x in sys.argv[1:] if x.startswith("0x")]
    notes = list(csv.DictReader(open(ROOT / "00_inputs" / "v0.3_c9a0b34" / "contract_payee_notes.csv")))
    for r in notes:
        a = r["payee_eth_address"].lower()
        if only and a not in only:
            continue
        if load(f"eth/txs/{a}.json") and "--force" not in sys.argv:
            continue
        tr = load(f"eth/transfers/{a}.json")
        outs = tr["out_transfers"]
        before = sorted({(x["block"], x["tx"]) for x in outs if x["before_snapshot"]})[-LIMIT:]
        after = sorted({(x["block"], x["tx"]) for x in outs if not x["before_snapshot"]})[:5]
        ins = sorted({(x["block"], x["tx"]) for x in tr["in_transfers"] if x["before_snapshot"]})
        ins = [x for x in ins if x not in before][-5:]
        recs = {"out_before_snapshot": [one(h, a) for _, h in before], "out_after_snapshot": [one(h, a) for _, h in after], "in_before_snapshot": [one(h, a) for _, h in ins]}
        allr = recs["out_before_snapshot"] + recs["out_after_snapshot"]
        recs["summary"] = {"out_txs_read": len(allr), "out_txs_before_snapshot_total": len({x["tx"] for x in outs if x["before_snapshot"]}),
                           "tx_senders": Counter(x["from"] for x in allr).most_common(12),
                           "callers_of_contract": Counter(c["caller"] for x in allr for c in x.get("calls_into_contract", [])).most_common(12),
                           "selectors_on_contract": Counter(c["selector"] for x in allr for c in x.get("calls_into_contract", [])).most_common(12),
                           "wgnk_out_call_kinds": Counter(c["call"] + " by " + ("contract itself" if c["caller"].lower() == a else c["caller"]) for x in allr for c in x.get("wgnk_out_calls", [])).most_common(8)}
        save(f"eth/txs/{a}.json", recs)
        s = recs["summary"]
        print(a, "out txs", s["out_txs_read"], "| senders", len(s["tx_senders"]), s["tx_senders"][:3], "| callers", s["callers_of_contract"][:3], "| sel", s["selectors_on_contract"][:4],
              "|", s["wgnk_out_call_kinds"][:3], flush=True)
        time.sleep(0.2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
