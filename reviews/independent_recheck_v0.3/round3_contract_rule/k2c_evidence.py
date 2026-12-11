#!/usr/bin/env python3
"""k2c: evidence behind every decision, re-read from the chain (Tenderly public gateway; Sourcify for names).
Output: k2c_evidence.json and printed lines (out_k2c.txt)."""
import csv, json, os, sys, time, urllib.request
sys.dont_write_bytecode = True
from klib import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = "<work-root>/02_work_v0.3"
N = TENDERLY
notes = list(csv.DictReader(open(f"{PKG}/registers/contract_payee_notes.csv")))
now = int(rpc(N, "eth_blockNumber", []), 16) - 20


def sourcify(a):
    url = f"https://sourcify.dev/server/v2/contract/1/{a}?fields=compilation.name,compilation.fullyQualifiedName,proxyResolution"
    for i in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=30))
            pr = r.get("proxyResolution") or {}
            return {"match": r.get("match"), "name": (r.get("compilation") or {}).get("name"), "fqn": (r.get("compilation") or {}).get("fullyQualifiedName"),
                    "isProxy": pr.get("isProxy"), "proxyType": pr.get("proxyType"), "impls": [x.get("address") for x in (pr.get("implementations") or [])]}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {"match": None, "name": None, "http": 404}
            time.sleep(2 + 2 * i)
        except Exception as e:  # noqa: BLE001
            time.sleep(2 + 2 * i)
    return {"match": None, "name": None, "error": "no answer"}


def code(a, block):
    return rpc(N, "eth_getCode", [a, bl(block)])


def describe(a, block="latest"):
    c = code(a, block if block != "latest" else now)
    return {"kind": kind(c), "bytes": (len(c) - 2) // 2, "nonce": int(rpc(N, "eth_getTransactionCount", [a, hex(now)]), 16), "head": c[:50]}


def u(x):
    return int(x, 16) if x and x != "0x" else None


out = {"now_block": now, "node": N, "contracts": {}}
for r in notes:
    a = r["payee_eth_address"]
    rec = {"decision": r["decision"], "reason": r["reason"]}
    cs, cn = code(a, SNAP), code(a, now)
    rec["code_bytes_snap"], rec["code_bytes_now"], rec["code_same"] = (len(cs) - 2) // 2, (len(cn) - 2) // 2, cs == cn
    rec["code_hash_now"] = keccak256(bytes.fromhex(cn[2:])).hex()[:16]
    rec["nonce_now"] = int(rpc(N, "eth_getTransactionCount", [a, hex(now)]), 16)
    for lab, b in (("snap", SNAP), ("now", now)):
        sl = {k: addr_of(rpc(N, "eth_getStorageAt", [a, s, hex(b)])) for k, s in (("implementation", SLOT_IMPL), ("beacon", SLOT_BEACON), ("admin", SLOT_ADMIN))}
        rec[f"eip1967_{lab}"] = sl
    sl = rec["eip1967_now"]
    impl = sl["implementation"] or (addr_of(call(N, sl["beacon"], "implementation()", block=now)) if sl["beacon"] else None)
    if not impl and cn.startswith("0x363d3d373d3d3d363d73") and len(cn) == 92:
        impl = "0x" + cn[22:62]; rec["minimal_proxy"] = True
    slot0 = rpc(N, "eth_getStorageAt", [a, "0x0", hex(now)])
    rec["slot0"] = slot0
    rec["implementation"] = impl
    rec["sourcify"] = sourcify(a)
    time.sleep(0.5)
    if impl:
        rec["implementation_sourcify"] = sourcify(impl); time.sleep(0.5)
        rec["implementation_code_bytes"] = (len(code(impl, now)) - 2) // 2
    if sl["admin"]:
        rec["admin"] = {**describe(sl["admin"]), "address": sl["admin"], "owner": addr_of(call(N, sl["admin"], "owner()", block=now))}
        if rec["admin"]["owner"]:
            rec["admin"]["owner_desc"] = describe(rec["admin"]["owner"])
    if sl["beacon"]:
        rec["beacon_owner"] = addr_of(call(N, sl["beacon"], "owner()", block=now))
    for lab, b in (("snap", SNAP), ("now", now)):
        rec[f"owner_{lab}"] = addr_of(call(N, a, "owner()", block=b))
    if rec["owner_now"]:
        o = rec["owner_now"]
        rec["owner_desc"] = describe(o)
        if rec["owner_desc"]["kind"] == "contract":
            go = call(N, o, "getOwners()", block=now)
            if go and len(go) > 130:
                k = int(go[66:130], 16)
                rec["owner_safe"] = {"owners": ["0x" + go[130 + 64 * i + 24:130 + 64 * (i + 1)] for i in range(k)], "threshold": u(call(N, o, "getThreshold()", block=now)),
                                     "version": call(N, o, "VERSION()", block=now), "sourcify": sourcify(o), "singleton": addr_of(rpc(N, "eth_getStorageAt", [o, "0x0", hex(now)]))}
    go = call(N, a, "getOwners()", block=now)
    if go and len(go) > 130:
        k = int(go[66:130], 16)
        owners = ["0x" + go[130 + 64 * i + 24:130 + 64 * (i + 1)] for i in range(k)]
        gos = call(N, a, "getOwners()", block=SNAP)
        ver = call(N, a, "VERSION()", block=now)
        rec["safe"] = {"owners": owners, "threshold": u(call(N, a, "getThreshold()", block=now)), "threshold_snap": u(call(N, a, "getThreshold()", block=SNAP)),
                       "owners_same_at_snap": gos == go, "singleton": addr_of(slot0), "safe_nonce": u(call(N, a, "nonce()", block=now)),
                       "version": bytes.fromhex(ver[130:]).rstrip(b"\0").decode(errors="replace") if ver and len(ver) > 130 else ver,
                       "owners_desc": {o: describe(o) for o in owners}}
        if rec["safe"]["singleton"]:
            rec["safe"]["singleton_sourcify"] = sourcify(rec["safe"]["singleton"])
    ep = call(N, a, "entryPoint()", block=now)
    if ep and addr_of(ep):
        rec["entryPoint"] = addr_of(ep)
        oc = u(call(N, a, "ownerCount()", block=now))
        rec["csw_ownerCount"] = oc
        nxt = u(call(N, a, "nextOwnerIndex()", block=now))
        rec["csw_nextOwnerIndex"] = nxt
        rec["csw_owners"] = [call(N, a, "ownerAtIndex(uint256)", f"{i:064x}", block=now) for i in range(min(nxt or 0, 5))]
    rec["wgnk_snap"] = u(call(N, WGNK, "balanceOf(address)", "0" * 24 + a[2:], block=SNAP))
    rec["wgnk_now"] = u(call(N, WGNK, "balanceOf(address)", "0" * 24 + a[2:], block=now))
    rec["eth_now_wei"] = int(rpc(N, "eth_getBalance", [a, hex(now)]), 16)
    # would a plain ETH transfer be accepted? (eth_call with value 1 wei and empty data from an address that has ETH)
    r1 = rpc(N, "eth_call", [{"from": "0xd8dA6BF26964aF9D7eEd9e03E53415D37aA96045", "to": a, "value": "0x1", "data": "0x"}, hex(now)], allow_error=True)
    rec["accepts_plain_eth"] = not isinstance(r1, dict)
    if isinstance(r1, dict):
        rec["plain_eth_error"] = r1["error"][:120]
    out["contracts"][a] = rec
    json.dump(out, open(f"{HERE}/k2c_evidence.json", "w"), indent=1)
    s = rec["sourcify"]; si = rec.get("implementation_sourcify") or {}
    print(f"\n{a}  {r['decision']}/{r['reason']}  [{r['what_it_is']}]")
    print(f"   code {rec['code_bytes_snap']} -> {rec['code_bytes_now']} bytes (same: {rec['code_same']}), nonce {rec['nonce_now']}; WGNK snap {rec['wgnk_snap'] / 1e9 if rec['wgnk_snap'] is not None else None} now {rec['wgnk_now'] / 1e9 if rec['wgnk_now'] is not None else None}; ETH now {rec['eth_now_wei'] / 1e18:.6f}; accepts plain ETH: {rec['accepts_plain_eth']} {rec.get('plain_eth_error', '')}")
    print(f"   Sourcify: {s.get('match')} {s.get('name')} proxy={s.get('isProxy')} {s.get('proxyType')} | impl {impl} ({rec.get('implementation_code_bytes')} bytes): {si.get('match')} {si.get('name')} | slots now {sl} | slots same at snap: {rec['eip1967_snap'] == sl}{' | minimal proxy' if rec.get('minimal_proxy') else ''}")
    if rec.get("admin"):
        print(f"   admin {rec['admin']}")
    print(f"   owner() snap {rec['owner_snap']} now {rec['owner_now']} {rec.get('owner_desc', '')}")
    if rec.get("owner_safe"):
        print(f"   owner is a Safe? {rec['owner_safe']}")
    if rec.get("safe"):
        sf = rec["safe"]
        print(f"   Safe: {len(sf['owners'])} owners, threshold {sf['threshold']} (snap {sf['threshold_snap']}, owners same at snap: {sf['owners_same_at_snap']}), version {sf['version']}, singleton {sf['singleton']} {sf.get('singleton_sourcify', {}).get('name')}, safe nonce {sf['safe_nonce']}")
        for o, dsc in sf["owners_desc"].items():
            print(f"        owner {o}: {dsc['kind']} nonce {dsc['nonce']}")
    if rec.get("entryPoint"):
        print(f"   smart account: entryPoint {rec['entryPoint']}, ownerCount {rec['csw_ownerCount']}, nextOwnerIndex {rec['csw_nextOwnerIndex']}, owners(bytes) {[x[:200] if x else x for x in rec['csw_owners']]}")
    sys.stdout.flush()
    time.sleep(0.3)
print("\ndone; read at block", now)
