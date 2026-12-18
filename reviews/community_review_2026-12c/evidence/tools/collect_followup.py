#!/usr/bin/env python3
"""Шаг 9 (сеть): проверки по замечаниям независимой перепроверки. Результат: 01_raw/eth/extra/followup.json.
 a) AugustusFeeVault: кто такой 0x9cd6abd6…, через который шли выводы; счета 0x45a6e007… и 0x9cd6abd6… в учёте хранилища по времени;
 b) GonkaMarketV2: заявки offers(1), offers(2) на блоке снимка;
 c) 0x4ff1d40f…: кто вызывает контракт и выводил ли он другие токены;
 d) 0xad2eae16… (плательщик USDT в покупках 0x0faeb60e…): код, owner(), переводы USDT;
 e) пул Ammalgam: остатки токена долей и токена долга у каждого держателя на блоке снимка;
 f) отправители транзакций с выводом WGNK у контрактов, которым выплата шла уже в v0.3 → 01_raw/eth/senders_paid/."""
import csv, sys
from collections import Counter
sys.dont_write_bytecode = True
from lib import ROOT, SNAP, WGNK, addr_of, call, etherscan, load, pad, rpc, save, sel   # noqa: E402
from collect_basics import source                                                      # noqa: E402

VAULT = "0x00700052c0608f670705380a4900e0a8080010cc"
out = {}
u = lambda to, d, b=SNAP: (lambda w: int(w, 16) if w and w != "0x" and len(w) <= 66 else w)(call("eth", to, d, b))   # noqa: E731


def kind(a):
    c = rpc("eth", "eth_getCode", [a, "latest"])
    return "адрес с ключом" if c == "0x" else ("адрес с ключом и делегированием EIP-7702" if c.startswith("0xef0100") else f"контракт ({(len(c) - 2) // 2} байт)")


# a) Augustus
a = {"selectors": {s: sel(s) for s in ("withdrawAllERC20(address,address)", "withdrawSomeERC20(address,uint256,address)", "batchWithdrawAllERC20(address[],address)", "batchWithdrawSomeERC20(address[],uint256[],address)")}}
for acc in ("0x45a6e007c874ffc6321d6fb90eac272dd6864bfa", "0x9cd6abd67960ee65157eccc39dcfcdbf7b6beef8"):
    s = source(acc)
    rec = {"kind": kind(acc), "source_name": s["name"], "published": s["published"], "fees_wgnk": {}}
    for lab, blk in (("26300000", 26_300_000), ("26382000", 26_382_000), ("snapshot", SNAP), ("now", "latest")):
        rec["fees_wgnk"][lab] = str(u(VAULT, sel("getBalance(address,address)") + pad(WGNK) + pad(acc), blk))
    for fn in ("smartVault()", "owner()", "authorizer()", "recipient()", "implementation()"):
        w = call("eth", acc, sel(fn), "latest")
        if w and w != "0x" and len(w) == 66:
            rec[fn] = addr_of(w) or str(int(w, 16))
    code = rpc("eth", "eth_getCode", [acc, "latest"])
    if code.startswith("0x363d3d373d3d3d363d73") and len(code) == 92:
        impl = "0x" + code[22:62]
        rec["clone_of"] = {"address": impl, "name": source(impl)["name"]}
    a[acc] = rec
tr = load(f"eth/transfers/{VAULT}.json")
h = tr["out_transfers"][-1]["tx"]
t = rpc("eth", "debug_traceTransaction", [h, {"tracer": "callTracer"}])
path = []
def walk(n, p):
    p = p + [{"from": n.get("from"), "to": n.get("to"), "sel": (n.get("input") or "")[:10], "type": n.get("type")}]
    if (n.get("to") or "").lower() == VAULT and not path:
        path.extend(p)
    for c in n.get("calls") or []:
        walk(c, p)
walk(t, [])
a["last_withdrawal"] = {"tx": h, "wgnk_to": tr["out_transfers"][-1]["to"], "call_path_to_vault": path}
out["augustus"] = a
print("augustus", {k: (v if k != "last_withdrawal" else v["call_path_to_vault"]) for k, v in a.items()}, flush=True)

# b) GonkaMarketV2
M = "0xa1e16bc461142117207382f02f365407722bfca7"
g = {"count_at_snapshot": u(M, sel("count()")), "offers": {}}
for i in range(1, (g["count_at_snapshot"] or 0) + 1):
    w = call("eth", M, sel("offers(uint256)") + f"{i:064x}", SNAP)
    f = [w[2 + 64 * k:66 + 64 * k] for k in range(11)]
    g["offers"][i] = {"maker": "0x" + f[0][24:], "quote": "0x" + f[1][24:], "sells": bool(int(f[2], 16)), "status": int(f[4], 16), "remaining": str(int(f[6], 16)), "escrow": str(int(f[8], 16)), "proceeds": str(int(f[9], 16))}
g["wgnk_balance_at_snapshot"] = str(u(WGNK, sel("balanceOf(address)") + pad(M)))
out["gonka_market"] = g
print("market", g, flush=True)

# c) 0x4ff1d40f
C = "0x4ff1d40fb7b56665bf95d8d8e3a5320de46709a1"
tl = etherscan(1, module="account", action="txlist", address=C, startblock=0, endblock=99999999, page=1, offset=1000, sort="asc").get("result") or []
tt = etherscan(1, module="account", action="tokentx", address=C, startblock=0, endblock=99999999, page=1, offset=1000, sort="asc").get("result") or []
tl, tt = (tl if isinstance(tl, list) else []), (tt if isinstance(tt, list) else [])
out["0x4ff1d40f"] = {"normal_transactions": len(tl), "callers": Counter(x["from"].lower() for x in tl).most_common(6), "last_block": max([int(x["blockNumber"]) for x in tl] or [0]),
                     "calls_before_snapshot": sum(int(x["blockNumber"]) <= SNAP for x in tl),
                     "erc20_transfers_read": len(tt), "erc20_out": sum(x["from"].lower() == C for x in tt), "erc20_out_before_snapshot": sum(x["from"].lower() == C and int(x["blockNumber"]) <= SNAP for x in tt),
                     "erc20_out_tokens": Counter(x["tokenSymbol"] for x in tt if x["from"].lower() == C).most_common(6)}
print("0x4ff1", out["0x4ff1d40f"], flush=True)

# d) плательщик 0xad2eae16
P = "0xad2eae16157002a97e11b4201d111e6cd4c977ca"
USDT = "0xdac17f958d2ee523a2206206994597c13d831ec7"
s = source(P)
pt = etherscan(1, module="account", action="tokentx", address=P, contractaddress=USDT, startblock=0, endblock=99999999, page=1, offset=1000, sort="asc").get("result") or []
pt = pt if isinstance(pt, list) else []
out["payer_0xad2eae16"] = {"kind": kind(P), "published": s["published"], "name": s["name"],
                           "views": {fn: (lambda w: (addr_of(w) or str(int(w, 16))) if w and w != "0x" and len(w) == 66 else None)(call("eth", P, sel(fn), "latest")) for fn in ("owner()", "operator()", "vault()")},
                           "usdt_transfers_read": len(pt), "usdt_out": sum(x["from"].lower() == P for x in pt), "usdt_in": sum(x["to"].lower() == P for x in pt),
                           "usdt_out_recipients": Counter(x["to"].lower() for x in pt if x["from"].lower() == P).most_common(5),
                           "usdt_in_senders": Counter(x["from"].lower() for x in pt if x["to"].lower() == P).most_common(5),
                           "usdt_balance_now": str(u(USDT, sel("balanceOf(address)") + pad(P), "latest")), "in_register_note": "см. candidates"}
print("payer", out["payer_0xad2eae16"], flush=True)

# e) пул Ammalgam
tok = load("eth/extra/ammalgam_tokens.json")["tokens"]
hold = ["0x57fb054732068abc075e72b26b8ace60c1d28dcf", "0x74eb970cb623634168904a92ca4c54d2d25a6e64", "0x1a411b0f1a3ae4b9e7d47e5b3ea7bd2a0dbda4c9"]
ev = {}
import gzip, json
pk = json.loads(gzip.decompress((ROOT.parent / "v0.3_corrections/02_work_v0.3/data/raw/eth/contract_evidence.json.gz").read_bytes())) if (ROOT.parent / "v0.3_corrections/02_work_v0.3/data/raw/eth/contract_evidence.json.gz").exists() else None
out["ammalgam"] = {"holders_read_from_chain": {}}
names = list((pk or {}).get("share_tokens", {}).get("0xd0162a989355b507f696feec3b835f073fe092d3", {}).get("holders_at_snapshot", {}).keys()) or hold
for hd in names:
    out["ammalgam"]["holders_read_from_chain"][hd] = {n: str(u(tok[n]["address"], sel("balanceOf(address)") + pad(hd))) for n in ("DEPOSIT_L", "BORROW_L")} | {"kind": kind(hd)}
out["ammalgam"]["totals"] = {n: tok[n]["total_supply_at_snapshot"] for n in tok}
print("ammalgam", out["ammalgam"], flush=True)
save("eth/extra/followup.json", out)

# f) отправители для контрактов, оплачиваемых в v0.3
for r in csv.DictReader(open(ROOT / "00_inputs" / "v0.3_c9a0b34" / "contract_payee_notes.csv")):
    a_ = r["payee_eth_address"].lower()
    if r["decision"] == "not_paid" or load(f"eth/senders_paid/{a_}.json"):
        continue
    trf = load(f"eth/transfers/{a_}.json")
    seen = {}
    for x in trf["out_transfers"]:
        if x["tx"] not in seen:
            tx = rpc("eth", "eth_getTransactionByHash", [x["tx"]])
            seen[x["tx"]] = {"tx": x["tx"], "before_snapshot": x["before_snapshot"], "from": tx["from"].lower(), "direct_call_to_contract": (tx.get("to") or "").lower() == a_}
    b = [x for x in seen.values() if x["before_snapshot"]]
    save(f"eth/senders_paid/{a_}.json", {"address": a_, "out_transactions": len(seen), "out_transactions_before_snapshot": len(b),
                                           "senders_before_snapshot": Counter(x["from"] for x in b).most_common(), "direct_calls_before_snapshot": sum(x["direct_call_to_contract"] for x in b)})
    if seen:
        print(a_[:12], "tx до снимка", len(b), "ключей", len({x["from"] for x in b}), "прямых", sum(x["direct_call_to_contract"] for x in b), flush=True)
