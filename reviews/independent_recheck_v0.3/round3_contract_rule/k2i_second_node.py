#!/usr/bin/env python3
"""k2i: the decisive reads repeated on other nodes (Blast public API at the snapshot block and at the block of k2c;
dRPC, single calls with pauses, for the share-token figures). Compares with k2c_evidence.json / k3a_ammalgam.json."""
import json, os, sys, time
sys.dont_write_bytecode = True
from klib import *  # noqa
HERE = os.path.dirname(os.path.abspath(__file__))
ev = json.load(open(f"{HERE}/k2c_evidence.json")); now = ev["now_block"]
am = json.load(open(f"{HERE}/k3a_ammalgam.json"))
u = lambda x: int(x, 16) if x and x != "0x" else None
bad = 0
for a, e in ev["contracts"].items():
    c = rpc(BLAST, "eth_getCode", [a, hex(SNAP)])
    own = addr_of(call(BLAST, a, "owner()", block=now))
    impl = addr_of(rpc(BLAST, "eth_getStorageAt", [a, SLOT_IMPL, hex(now)]))
    adm = addr_of(rpc(BLAST, "eth_getStorageAt", [a, SLOT_ADMIN, hex(now)]))
    w = u(call(BLAST, WGNK, "balanceOf(address)", "0" * 24 + a[2:], block=SNAP))
    ok = (len(c) - 2) // 2 == e["code_bytes_snap"] and own == e["owner_now"] and impl == e["eip1967_now"]["implementation"] and adm == e["eip1967_now"]["admin"] and w == e["wgnk_snap"]
    if e.get("safe"):
        go = call(BLAST, a, "getOwners()", block=now)
        owners = ["0x" + go[130 + 64 * i + 24:130 + 64 * (i + 1)] for i in range(int(go[66:130], 16))]
        ok = ok and owners == e["safe"]["owners"] and u(call(BLAST, a, "getThreshold()", block=now)) == e["safe"]["threshold"]
    bad += not ok
    print(("OK  " if ok else "DIFF"), a, "code bytes at snapshot", (len(c) - 2) // 2, "owner", own, "impl", impl, "admin", adm, "WGNK at snapshot", w, flush=True)
    time.sleep(0.15)
print("differences between Tenderly and Blast:", bad)
tok = am["tokens"]["DEPOSIT_L"]["address"]; btok = am["tokens"]["BORROW_L"]["address"]
for node in (BLAST, DRPC):
    try:
        vals = {}
        vals["supply"] = u(call(node, tok, "totalSupply()", block=SNAP)); time.sleep(1.5)
        for h in am["tokens"]["DEPOSIT_L"]["holders_snap"]:
            vals[h] = u(call(node, tok, "balanceOf(address)", "0" * 24 + h[2:], block=SNAP)); time.sleep(1.5)
        vals["borrow_supply"] = u(call(node, btok, "totalSupply()", block=SNAP)); time.sleep(1.5)
        ok = vals["supply"] == am["tokens"]["DEPOSIT_L"]["supply"]["snap"] and all(vals[h] == v for h, v in am["tokens"]["DEPOSIT_L"]["holders_snap"].items()) and vals["borrow_supply"] == am["tokens"]["BORROW_L"]["supply"]["snap"]
        print(("OK  " if ok else "DIFF"), node, vals)
    except Exception as ex:
        print("node", node, "did not answer:", str(ex)[:160])
