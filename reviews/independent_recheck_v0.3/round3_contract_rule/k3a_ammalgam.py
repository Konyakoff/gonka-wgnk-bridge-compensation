#!/usr/bin/env python3
"""k3a: Ammalgam pair 0xd0162a98… — the six tokens of the pair, their total supply and holders at the snapshot block
and at the data freeze, rebuilt from Transfer logs (Tenderly public gateway: state at old blocks and logs)."""
import csv, json, os, sys, time
sys.dont_write_bytecode = True
from klib import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "<work-root>/02_work_v0.3"
N = TENDERLY
PAIR = "0xd0162a989355b507f696feec3b835f073fe092d3"
NAMES = ["DEPOSIT_L", "DEPOSIT_X", "DEPOSIT_Y", "BORROW_L", "BORROW_X", "BORROW_Y"]
now = int(rpc(N, "eth_blockNumber", []), 16) - 20
u = lambda x: int(x, 16) if x and x != "0x" else None

def s(x):
    if not x or len(x) < 130: return None
    n = int(x[66:130], 16); return bytes.fromhex(x[130:130 + 2 * n]).decode(errors="replace")

# creation block of the pair: binary search on eth_getCode
lo, hi = 26_200_000, SNAP
while lo < hi:
    mid = (lo + hi) // 2
    if rpc(N, "eth_getCode", [PAIR, hex(mid)]) in ("0x", "0x0"): lo = mid + 1
    else: hi = mid
created = lo
print("pair has code from block", created)
t0, t1 = addr_of(call(N, PAIR, "token0()", block=SNAP)), addr_of(call(N, PAIR, "token1()", block=SNAP))
uw = call(N, PAIR, "underlyingTokens()", block=SNAP)
print("token0", t0, "token1", t1, "| underlyingTokens()", uw)
for lab, b in (("snapshot", SNAP), ("freeze", FREEZE), ("now", now)):
    res = call(N, PAIR, "getReserves()", block=b)
    w = u(call(N, WGNK, "balanceOf(address)", "0" * 24 + PAIR[2:], block=b))
    usdt = u(call(N, "0xdac17f958d2ee523a2206206994597c13d831ec7", "balanceOf(address)", "0" * 24 + PAIR[2:], block=b))
    print(f"{lab} {b}: WGNK balance {w / 1e9:.9f}, USDT balance {usdt / 1e6:.6f}, getReserves {[int(res[2 + 64 * i:66 + 64 * i], 16) for i in range(len(res[2:]) // 64)] if res else None}")
    ex = call(N, PAIR, "externalLiquidity()", block=b)
    print("    externalLiquidity:", u(ex))
out = {"created": created, "tokens": {}}
bens = [r for r in csv.DictReader(open(f"{PKG}/registers/contract_beneficiaries.csv")) if r["contract_eth_address"] == PAIR]
for i, nm in enumerate(NAMES):
    tok = addr_of(call(N, PAIR, "tokens(uint256)", f"{i:064x}", block=SNAP))
    name, sym, dec = s(call(N, tok, "name()", block=SNAP)), s(call(N, tok, "symbol()", block=SNAP)), u(call(N, tok, "decimals()", block=SNAP))
    sup = {lab: u(call(N, tok, "totalSupply()", block=b)) for lab, b in (("snap", SNAP), ("freeze", FREEZE), ("now", now))}
    asset = addr_of(call(N, tok, "asset()", block=SNAP))
    ta = u(call(N, tok, "totalAssets()", block=SNAP))
    logs = []
    b = created - 10
    while b <= FREEZE:
        e = min(b + 49_999, FREEZE)
        logs += rpc(N, "eth_getLogs", [{"address": tok, "fromBlock": hex(b), "toBlock": hex(e), "topics": [TRANSFER]}])
        b = e + 1
        time.sleep(0.2)
    def holders(upto):
        bal = {}
        for lg in logs:
            if int(lg["blockNumber"], 16) > upto: continue
            f, t, v = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:], int(lg["data"], 16)
            bal[f] = bal.get(f, 0) - v; bal[t] = bal.get(t, 0) + v
        return {k: v for k, v in bal.items() if v != 0 and int(k, 16) != 0}
    hs, hf = holders(SNAP), holders(FREEZE)
    n_snap = sum(1 for lg in logs if int(lg["blockNumber"], 16) <= SNAP)
    print(f"\ntokens({i}) {nm}: {tok} name={name!r} symbol={sym!r} decimals={dec} asset()={asset} totalAssets(snap)={ta}")
    print(f"   totalSupply: snapshot {sup['snap']}, freeze {sup['freeze']}, now {sup['now']}")
    print(f"   Transfer events: {n_snap} to the snapshot, {len(logs) - n_snap} between the snapshot and the freeze; first at block {int(logs[0]['blockNumber'], 16) if logs else None}")
    for lab, h, b in (("snapshot", hs, SNAP), ("freeze", hf, FREEZE)):
        tot = sum(h.values())
        print(f"   holders at the {lab}: {len(h)}, sum {tot} (totalSupply {sup['snap' if lab == 'snapshot' else 'freeze']}; equal: {tot == sup['snap' if lab == 'snapshot' else 'freeze']})")
        for k, v in sorted(h.items(), key=lambda x: -x[1]):
            bo = u(call(N, tok, "balanceOf(address)", "0" * 24 + k[2:], block=b))
            c = rpc(N, "eth_getCode", [k, hex(b)])
            print(f"        {k}: {v} ({v / tot * 100 if tot else 0:.6f} %) | balanceOf at the block: {bo} | {kind(c)} ({(len(c) - 2) // 2} bytes), nonce now {int(rpc(N, 'eth_getTransactionCount', [k, hex(now)]), 16)}")
    out["tokens"][nm] = {"address": tok, "supply": sup, "holders_snap": hs, "holders_freeze": hf, "events_to_snap": n_snap, "events_after": len(logs) - n_snap,
                         "after_events": [{"block": int(lg["blockNumber"], 16), "tx": lg["transactionHash"], "from": "0x" + lg["topics"][1][-40:], "to": "0x" + lg["topics"][2][-40:], "value": int(lg["data"], 16)} for lg in logs if int(lg["blockNumber"], 16) > SNAP]}
    if i == 0:
        mine = {k: v for k, v in hs.items()}
        tot = sup["snap"]
        ok = all(mine.get(r["beneficiary_eth_address"]) == int(r["share_numerator"]) and int(r["share_denominator"]) == tot for r in bens)
        print(f"   contract_beneficiaries.csv: numerators and denominator equal to my rebuild: {ok}; holders not listed as beneficiaries: {[(k, v) for k, v in mine.items() if k not in {r['beneficiary_eth_address'] for r in bens}]}")
json.dump(out, open(f"{HERE}/k3a_ammalgam.json", "w"), indent=1)
