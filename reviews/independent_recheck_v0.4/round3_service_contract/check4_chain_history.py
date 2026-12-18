#!/usr/bin/env python3
"""C-27 re-check, step 4: history of the contract's WGNK on chain (public node, no keys), compared with the package's log,
and what the 66 pre-snapshot transactions were (who sent them, which function, what the Trade events say).
One request at a time. Results are cached in chain_cache.json so that a re-run does not repeat the requests."""
import csv, json, os, sys
from collections import Counter, defaultdict
from rpc import rpc, call, sel, pad, topic

SNAP = 26443612
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
C = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"
NODE = "https://rpc.mevblocker.io"
U = 10 ** 9
fmt = lambda n: ("-" if n < 0 else "") + f"{abs(n) // U}.{abs(n) % U:09d}"
T_TRANSFER = topic("Transfer(address,address,uint256)")
T_APPROVAL = topic("Approval(address,address,uint256)")
T_TRADE = topic("Trade(address,address,address,uint256,uint256,uint256,bytes)")
T_SETTLEMENT = topic("Settlement(address)")
SEL_SETTLE = sel("settle(address[],uint256[],(uint256,uint256,address,uint256,uint256,uint32,bytes32,uint256,uint256,uint256,bytes)[],(address,uint256,bytes)[][3])")
print("settle selector (own keccak):", SEL_SETTLE, "| Trade topic:", T_TRADE)

CACHE = "chain_cache.json"
cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}


_n = [0]


def save():
    json.dump(cache, open(CACHE + ".tmp", "w"))
    os.replace(CACHE + ".tmp", CACHE)


def cached(key, fn):
    if key not in cache:
        cache[key] = fn()
        _n[0] += 1
        if _n[0] % 15 == 0:
            save()
    return cache[key]


import atexit
atexit.register(save)


def get_logs(name, flt, lo, hi, step=10000):
    """eth_getLogs over [lo, hi] in chunks of `step` blocks (the public node allows 10000 per request); every chunk is cached."""
    out, a = [], lo
    while a <= hi:
        b = min(a + step - 1, hi)
        out += cached(f"logs_{name}_{a}_{b}", lambda: rpc("eth_getLogs", [dict(flt, fromBlock=hex(a), toBlock=hex(b))], NODE, pause=0.45)[0])
        a = b + 1
    return out


# ---- the package's rows
pk = list(csv.DictReader(open("contract_rows_from_package_log.csv")))
pk_pre = [r for r in pk if int(r["block_number"]) <= SNAP]
first_block = min(int(r["block_number"]) for r in pk)
START = 25190000   # below the first block of the package's whole log (25196134)

# ---- 1. Transfer logs of WGNK to / from the contract, straight from the chain
logs_in = get_logs("in", {"address": WGNK, "topics": [T_TRANSFER, None, "0x" + pad(C)]}, START, SNAP)
logs_out = get_logs("out", {"address": WGNK, "topics": [T_TRANSFER, "0x" + pad(C)]}, START, SNAP)
chain = {(l["transactionHash"], int(l["logIndex"], 16)): ("0x" + l["topics"][1][-40:], "0x" + l["topics"][2][-40:], int(l["data"], 16), int(l["blockNumber"], 16))
         for l in logs_in + logs_out}
mine = {(r["tx_hash"], int(r["log_index"])): (r["from_addr"].lower(), r["to_addr"].lower(), int(r["value_raw"]), int(r["block_number"])) for r in pk_pre}
print("\n== Transfer events of WGNK with the contract as sender or receiver, blocks %d..%d" % (START, SNAP))
print("on chain: in", len(logs_in), "out", len(logs_out), "| package log: in", sum(1 for v in mine.values() if v[1] == C), "out", sum(1 for v in mine.values() if v[0] == C))
print("events on chain but not in the package log:", len(set(chain) - set(mine)), "| in the package log but not on chain:", len(set(mine) - set(chain)),
      "| same key, different content:", sum(1 for k in set(chain) & set(mine) if chain[k] != mine[k]))
bal = sum(v[2] for v in chain.values() if v[1] == C) - sum(v[2] for v in chain.values() if v[0] == C)
print("balance from the chain's events:", fmt(bal), "->", "PASS" if bal == 706899066161 and chain == mine else "FAIL")
removed = [l for l in logs_in + logs_out if l.get("removed")]
print("logs flagged removed:", len(removed))

# ---- 2. Approval events with the contract as owner (who else could pull the old WGNK)
appr = get_logs("appr", {"address": WGNK, "topics": [T_APPROVAL, "0x" + pad(C)]}, START, SNAP)
spenders = sorted({"0x" + l["topics"][2][-40:] for l in appr})
print("\n== Approval events of WGNK with the contract as owner up to the snapshot:", len(appr), "| distinct spenders:", len(spenders))
for s in spenders:
    r = cached("allow_" + s, lambda: call(WGNK, sel("allowance(address,address)") + pad(C) + pad(s), SNAP, NODE)[0])
    code = cached("codelen_" + s, lambda: (len(rpc("eth_getCode", [s, hex(SNAP)], NODE)[0]) - 2) // 2)
    a = int(r, 16)
    print("   spender", s, "| allowance at snapshot:", "unlimited (>= 2^255)" if a >= 2 ** 255 else a, "| code bytes:", code)

# ---- 3. the pre-snapshot transactions: sender, target, function; solver gate
r, _ = call(C, sel("authenticator()"), SNAP, NODE)
AUTH = "0x" + r[-40:]
txs = []
seen = set()
for r_ in pk:
    if r_["tx_hash"] not in seen:
        seen.add(r_["tx_hash"]); txs.append((r_["tx_hash"], int(r_["block_number"])))
pre_txs = [t for t in txs if t[1] <= SNAP]
# post-snapshot transactions that drew WGNK from the balance (found in step 2 of the re-check)
net_post = defaultdict(int)
for r_ in pk:
    if int(r_["block_number"]) > SNAP:
        net_post[r_["tx_hash"]] += int(r_["value_raw"]) * (1 if r_["to_addr"].lower() == C else -1)
draw_txs = [(h, b) for h, b in txs if b > SNAP and net_post[h] < 0]
print("\n== transactions: pre-snapshot", len(pre_txs), "| post-snapshot with a net outflow", len(draw_txs))

info = {}
for h, b in pre_txs + draw_txs:
    t = cached("tx_" + h, lambda: {k: rpc("eth_getTransactionByHash", [h], NODE)[0][k] for k in ("from", "to", "input", "blockNumber")})
    info[h] = dict(sender=t["from"].lower(), to=(t["to"] or "").lower(), selector=t["input"][:10], block=int(t["blockNumber"], 16))
pre_info = [info[h] for h, _ in pre_txs]
print("pre-snapshot: tx.to == the contract:", sum(1 for i in pre_info if i["to"] == C), "of", len(pre_info),
      "| selectors:", dict(Counter(i["selector"] for i in pre_info)), "| distinct tx senders:", len({i["sender"] for i in pre_info}))
other_to = Counter(i["to"] for i in pre_info if i["to"] != C)
if other_to:
    print("   other targets:", dict(other_to))
solver_ok = 0
solvers = sorted({(i["sender"]) for i in info.values()})
for s in solvers:
    blocks = sorted(i["block"] for i in info.values() if i["sender"] == s)
    r1 = cached(f"isSolver_{s}_{blocks[0]}", lambda: call(AUTH, sel("isSolver(address)") + pad(s), blocks[0], NODE)[0])
    r2 = cached(f"isSolver_{s}_{SNAP}", lambda: call(AUTH, sel("isSolver(address)") + pad(s), SNAP, NODE)[0])
    r3 = cached(f"isSolver_{s}_latest1", lambda: call(AUTH, sel("isSolver(address)") + pad(s), "latest", NODE)[0])
    n = sum(1 for i in info.values() if i["sender"] == s)
    print(f"   tx sender {s}: {n} tx | isSolver at its first tx (block {blocks[0]}): {bool(int(r1, 16))} | at the snapshot: {bool(int(r2, 16))} | now: {bool(int(r3, 16))}")
    solver_ok += bool(int(r1, 16))
print("all transaction senders were allow-listed solvers at the time of their first transaction:", solver_ok == len(solvers))
r = cached("isSolver_random", lambda: call(AUTH, sel("isSolver(address)") + pad("0x000000000000000000000000000000000000dead"), SNAP, NODE)[0])
print("control: isSolver(0x…dead) at snapshot:", bool(int(r, 16)))

# ---- 4. Trade events of the settlement contract in those transactions: did the trader get exactly what the trade says?
def receipt(h):
    def f():
        rc = rpc("eth_getTransactionReceipt", [h], NODE)[0]
        return {"status": rc["status"], "logs": [{"address": l["address"].lower(), "topics": l["topics"], "data": l["data"], "logIndex": int(l["logIndex"], 16)} for l in rc["logs"]
                                                  if l["address"].lower() in (C, WGNK)]}
    return cached("rc_" + h, f)


def trades_of(rc):
    out = []
    for l in rc["logs"]:
        if l["address"] == C and l["topics"][0] == T_TRADE:
            d = l["data"][2:]
            w = lambda i: d[64 * i: 64 * i + 64]
            out.append(dict(owner="0x" + l["topics"][1][-40:], sell="0x" + w(0)[-40:], buy="0x" + w(1)[-40:], sell_amt=int(w(2), 16), buy_amt=int(w(3), 16), fee=int(w(4), 16)))
    return out


print("\n== Trade events (GPv2Settlement) in the 66 pre-snapshot transactions")
cls = Counter()
rem_by = defaultdict(int)
fee_field_total = 0
rows = []
for h, b in pre_txs + draw_txs:
    rc = receipt(h)
    tr = [t for t in trades_of(rc) if WGNK in (t["sell"], t["buy"])]
    tin = [(int(l["data"], 16), "0x" + l["topics"][1][-40:]) for l in rc["logs"] if l["address"] == WGNK and l["topics"][0] == T_TRANSFER and "0x" + l["topics"][2][-40:] == C]
    tout = [(int(l["data"], 16), "0x" + l["topics"][2][-40:]) for l in rc["logs"] if l["address"] == WGNK and l["topics"][0] == T_TRANSFER and "0x" + l["topics"][1][-40:] == C]
    net = sum(v for v, _ in tin) - sum(v for v, _ in tout)
    n_settle = sum(1 for l in rc["logs"] if l["address"] == C and l["topics"][0] == T_SETTLEMENT)
    kind = "?"
    if len(tr) == 1:
        t = tr[0]
        if t["sell"] == WGNK:      # the trader sold WGNK: the contract took sell_amt (fee included) from the owner
            kind = "sell WGNK: in from the owner == Trade.sellAmount" if tin and tin[0][0] == t["sell_amt"] and tin[0][1] == t["owner"] else "sell WGNK: MISMATCH"
            fee_field_total += t["fee"]
        else:                      # the trader bought WGNK: the contract paid buy_amt
            kind = "buy WGNK: out from the contract == Trade.buyAmount" if tout and tout[0][0] == t["buy_amt"] else "buy WGNK: MISMATCH"
    else:
        kind = f"{len(tr)} WGNK trades in the tx"
    if b <= SNAP:
        cls[kind] += 1
        rem_by[kind.split(":")[0]] += net
    rows.append(dict(tx=h, block=b, status=rc["status"], settlement_events=n_settle, wgnk_trades=len(tr), kind=kind, wgnk_in=sum(v for v, _ in tin), wgnk_out=sum(v for v, _ in tout), net=net,
                     trade_fee_field=sum(t["fee"] for t in tr if t["sell"] == WGNK), owners=";".join(t["owner"] for t in tr)))
for k, v in cls.items():
    print(f"   {v:3d}  {k}")
print("   remainder by direction:", {k: fmt(v) for k, v in rem_by.items()})
print("   all 66 succeeded and carry exactly one Settlement event:", all(r["status"] == "0x1" and r["settlement_events"] == 1 for r in rows if r["block"] <= SNAP))
print("   sum of Trade.feeAmount in WGNK (signed fee field) over the WGNK-sell trades:", fmt(fee_field_total))
print("   distinct trade owners (traders) in the 66 transactions:", len({o for r in rows if r["block"] <= SNAP for o in r["owners"].split(";") if o}))
print("   post-snapshot transactions that drew from the balance:")
for r in rows:
    if r["block"] > SNAP:
        print("     ", r["tx"], "block", r["block"], "net", fmt(r["net"]), "| sender", info[r["tx"]]["sender"], "| to == contract:", info[r["tx"]]["to"] == C, "| selector", info[r["tx"]]["selector"], "|", r["kind"])
with open("out4_trades.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# ---- 5. who stands behind the solver gate, and who can collect the Uniswap protocol fees (facts for the judgement)
print("\n== addresses behind the gates (state at the snapshot)")
def c1(key, to, data, block=SNAP):
    try:
        return cached(key, lambda: call(to, data, block, NODE)[0])
    except RuntimeError as e:
        return "ERR " + str(e)[:80]
mgr = "0x" + c1("auth_manager", AUTH, sel("manager()"))[-40:]
print("authenticator", AUTH, "| manager():", mgr, "| manager code bytes:", cached("codelen_mgr", lambda: (len(rpc("eth_getCode", [mgr, hex(SNAP)], NODE)[0]) - 2) // 2))
r = c1("mgr_threshold", mgr, sel("getThreshold()"))
print("   manager.getThreshold():", int(r, 16) if r.startswith("0x") and len(r) > 2 else r)
r = c1("mgr_owners", mgr, sel("getOwners()"))
print("   manager.getOwners(): count", int(r[66:130], 16) if r.startswith("0x") and len(r) >= 130 else r)
for pool in ("0x203ee836d417cf944133bbdd2c62b4bc7388c55d", "0xdbc0edbced03c87a7f287f9949e01c012511f117"):
    fac = "0x" + c1("factory_" + pool, pool, sel("factory()"))[-40:]
    own = "0x" + c1("factory_owner_" + fac, fac, sel("owner()"))[-40:]
    print("v3 pool", pool, "| factory():", fac, "| factory.owner() (the only caller of collectProtocol):", own)
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
print("v4 PoolManager | protocolFeeController():", "0x" + c1("pm_pfc", PM, sel("protocolFeeController()"))[-40:], "| owner():", "0x" + c1("pm_owner", PM, sel("owner()"))[-40:])
print("selectors used:", {s: sel(s) for s in ("authenticator()", "manager()", "isSolver(address)", "factory()", "owner()", "protocolFeeController()", "allowance(address,address)")})
