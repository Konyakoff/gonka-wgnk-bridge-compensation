from lib import rpc, call, sel, pad, addr_of, SNAP, WGNK
import csv, json, time
SRC = "public_hist"
rows = list(csv.DictReader(open("/a/03_registry/contract_decisions.csv", encoding="utf-8")))
IMPL = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
ADMIN = "0xb53127684a568b3173ae13b9f8a6016e243e63b53bbc98a04ead7576a5a14103"
BEACON = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
res = {}

def c(to, sig, args="", block=SNAP):
    time.sleep(0.12)
    return call("eth", to, sel(sig) + args, block, source=SRC)

def code(a, block="latest"):
    time.sleep(0.12)
    return rpc("eth", "eth_getCode", [a, block if isinstance(block, str) else hex(block)], source=SRC)

def kind(cd):
    if cd in ("0x", "0x0", None, ""):
        return "key"
    if cd.startswith("0xef0100"):
        return "key+7702->0x" + cd[8:48]
    return f"contract({(len(cd)-2)//2}b)"

def slot(a, s, block):
    time.sleep(0.12)
    return rpc("eth", "eth_getStorageAt", [a, s, block if isinstance(block, str) else hex(block)], source=SRC)

def both(to, sig, args="", dec=None):
    out = {}
    for name, blk in (("snap", SNAP), ("now", "latest")):
        r = c(to, sig, args, blk)
        out[name] = dec(r) if (dec and r) else r
    return out

def A(r): return addr_of(r[:66]) if r and len(r) >= 66 else r
def U(r): return int(r, 16) if r and r != "0x" else None
def ARR(r):
    if not r or len(r) < 130: return r
    n = int(r[66:130], 16)
    return ["0x" + r[130 + 64 * i + 24:130 + 64 * (i + 1)] for i in range(n)]
def WORDS(r):
    if not r: return r
    h = r[2:]
    return [h[i:i + 64] for i in range(0, len(h), 64)]

print("=== GENERIC: balance@snap, code kind snap/now, proxy slots, owner() ===")
for i, r in enumerate(rows, 1):
    a = r["contract"]
    bal = U(c(WGNK, "balanceOf(address)", pad(a)))
    k_s, k_n = kind(code(a, SNAP)), kind(code(a))
    impl_s, impl_n = slot(a, IMPL, SNAP), slot(a, IMPL, "latest")
    adm = slot(a, ADMIN, "latest"); bc = slot(a, BEACON, "latest")
    own = both(a, "owner()", dec=A)
    g = {"bal": bal, "kind_snap": k_s, "kind_now": k_n, "impl_snap": addr_of(impl_s), "impl_now": addr_of(impl_n), "admin_now": addr_of(adm), "beacon_now": addr_of(bc), "owner": own}
    res[a] = g
    print(i, a, "step", r["step"], "| reg", r["wgnk_v2"].replace(" ", "").replace(" ", ""), "| chain", bal / 1e9 if bal is not None else None, "|", k_s, "/", k_n, "| impl", g["impl_snap"], g["impl_now"], "| admin", g["admin_now"], "| beacon", g["beacon_now"], "| owner", own, flush=True)

def show(title, d):
    print(title, json.dumps(d, ensure_ascii=False), flush=True)

print("\n=== ROW 1 wormhole ===")
show("outstandingBridged(WGNK)", both("0x3ee18b2214aff97000d974cf647e7c347e8fa585", "outstandingBridged(address)", pad(WGNK), U))
print("\n=== ROWS 2,3 mimic ===")
for a in ("0xcd654003e2fb3d5c517329cf8dc84ccd78d0b2c7", "0x6378457208561584c2e4d5b2dd90a4b0c20043ff"):
    show(a + " smartVault()", both(a, "smartVault()", dec=A))
    show(a + " tokensSource()", both(a, "tokensSource()", dec=A))
print("\n=== ROW 5 feecollector ===")
a = "0x90cbe4bdd538d6e9b379bff5fe72c3d67a521de5"
show("operator()", both(a, "operator()", dec=A)); show("owner()", both(a, "owner()", dec=A))
print("\n=== ROW 6 fulfillhelper ===")
show("guardian()", both("0x3e07be15370d8b12d80a159a7ef14b9e51869497", "guardian()", dec=A))
print("\n=== ROW 8 debridge ===")
a = "0x43de2d77bf8027e25dbd179b491e8d64f38398aa"
did = c(a, "getDebridgeId(uint256,address)", pad(hex(1)) + pad(WGNK))
print("getDebridgeId(1,WGNK)", did)
if did:
    show("getDebridge(id)", both(a, "getDebridge(bytes32)", did[2:], WORDS))
    show("getDebridgeFeeInfo(id)", both(a, "getDebridgeFeeInfo(bytes32)", did[2:], WORDS))
print("\n=== ROW 10 tokenjar ===")
show("releaser()", both("0xfee5fee50000062bd986e86502c5acdf989067a0", "releaser()", dec=A))
print("\n=== ROW 14 augustus fee vault ===")
a = "0x00700052c0608f670705380a4900e0a8080010cc"
for p in ("0x45a6e007c874ffc6321d6fb90eac272dd6864bfa",):
    show("getBalance(WGNK," + p + ")", both(a, "getBalance(address,address)", pad(WGNK) + pad(p), U))
show("allocatedFees(WGNK)", both(a, "allocatedFees(address)", pad(WGNK), U))
print("\n=== ROW 17 pendingOwner ===")
a = "0xb36599414542f6630d411485d968f25592ca9091"
po = both(a, "pendingOwner()", dec=A); show("pendingOwner()", po)
print("\n=== ROW 18 ammalgam ===")
a = "0xd0162a989355b507f696feec3b835f073fe092d3"
USDT = "0xdac17f958d2ee523a2206206994597c13d831ec7"
toks = []
for k in range(6):
    t = A(c(a, "tokens(uint256)", pad(hex(k))))
    toks.append(t)
    ts = U(c(t, "totalSupply()")) if t else None
    print("tokens(%d)" % k, t, "totalSupply@snap", ts)
print("pair USDT bal@snap", U(c(USDT, "balanceOf(address)", pad(a))))
print("token0/token1", A(c(a, "token0()")), A(c(a, "token1()")))
print("underlyingTokens", WORDS(c(a, "underlyingTokens()")))
print("getReserves@snap", WORDS(c(a, "getReserves()")))
if toks[0]:
    for h in ("0x57fb054732068abc075e72b26b8ace60c1d28dcf", "0x74eb970cb623634168904a92ca4c54d2d25a6e64"):
        show("shareToken.balanceOf(" + h + ")", both(toks[0], "balanceOf(address)", pad(h), U))
    show("shareToken.totalSupply", both(toks[0], "totalSupply()", dec=U))
    print("factory()", A(c(a, "factory()")))
    f = A(c(a, "factory()"))
    if f:
        show("shareToken.balanceOf(factory)", both(toks[0], "balanceOf(address)", pad(f), U))
    show("shareToken.balanceOf(pair)", both(toks[0], "balanceOf(address)", pad(a), U))
    show("shareToken.balanceOf(0x0)", both(toks[0], "balanceOf(address)", pad("0x0000000000000000000000000000000000000000"), U))
print("\n=== ROW 20 owners ===")
for a in ("0x0faeb60e1b406c2f84454f169a2512a5792e1aa8", "0xad2eae16157002a97e11b4201d111e6cd4c977ca"):
    show(a + " owner()", both(a, "owner()", dec=A)); print(" kind now", kind(code(a)))
    show(a + " getOwners()", both(a, "getOwners()", dec=ARR)); show(a + " getThreshold()", both(a, "getThreshold()", dec=U))
print("\n=== SAFES ===")
for a in ("0xe6b738da243e8fa2a0ed5915645789add5de5152", "0x74eb970cb623634168904a92ca4c54d2d25a6e64", "0xffc41198cac84a5dc43aa5b641f9105ee98bf56c", "0x19b3eb3af5d93b77a5619b047de0eed7115a19e7"):
    print(a, "kind snap/now", kind(code(a, SNAP)), kind(code(a)))
    show(" getOwners()", both(a, "getOwners()", dec=ARR)); show(" getThreshold()", both(a, "getThreshold()", dec=U))
    print(" slot0(masterCopy) snap/now", addr_of(slot(a, "0x0", SNAP)), addr_of(slot(a, "0x0", "latest")))
    r = c(a, "VERSION()"); print(" VERSION raw", bytes.fromhex(r[130:]).rstrip(b"\0") if r and len(r) > 130 else r)
print("\n=== COINBASE SMART WALLETS ===")
for a in ("0xbf2e4d86f5549af6539114e5b75fc8e7849e580c", "0xb6b6e4e0660bccbc8ad520ca0718bc7029b92552"):
    print(a, "impl slot snap/now", addr_of(slot(a, IMPL, SNAP)), addr_of(slot(a, IMPL, "latest")))
    show(" implementation()", both(a, "implementation()", dec=A))
    show(" ownerCount()", both(a, "ownerCount()", dec=U)); show(" nextOwnerIndex()", both(a, "nextOwnerIndex()", dec=U)); show(" removedOwnersCount()", both(a, "removedOwnersCount()", dec=U))
    for k in range(3):
        r = c(a, "ownerAtIndex(uint256)", pad(hex(k)), "latest"); print("  ownerAtIndex", k, r)
print("\n=== KIND OF NAMED ADDRESSES (snap / now) ===")
named = """0x57fb054732068abc075e72b26b8ace60c1d28dcf 0x74eb970cb623634168904a92ca4c54d2d25a6e64 0x45a6e007c874ffc6321d6fb90eac272dd6864bfa 0xa4a80480bb0bd578d92a13111bd8b46c99a17f7a
0xffc41198cac84a5dc43aa5b641f9105ee98bf56c 0xa45a2e929c6d07419ac2b52fa656528f132fe613 0xa9298e4ab79e68d69069039cb149c2c2ff3d6f0a 0x764d8c21fd57db1101bbe274c0534cac63d2f5ef
0x09e2ed299377c5a0552ce5d9b2863b4690aede5e 0xa98f85f55f259ef41548251c93409f1d60e804e4 0xf767bca575404030d3df44664eedc57b91d8bef5 0x90b1c35ac4ccf24a7596c8f80da0078f46be195b
0x2bfd1fc5e25a8f55c2e849492ad7966ea8a0dd9e 0x4e5da24a82c6d14a54ff941750b75c711a3d68a3 0xc8e45f393a5fab555f918106fc990df5d5647a10 0x8e90675e889fcf027d47b04d859aa537f7052626
0x9c1197cf983f0bb2b3dcc19c9dd676beff59fb23 0xed1bc3acb986a57a4abcaf13d9c3174fbf5e941b 0x19b3eb3af5d93b77a5619b047de0eed7115a19e7 0xef2dfe6cb055fa0de1bd903db2b8b2cedbda6550
0xa31922c36f63e823d45d723364c53985f814a032 0x42eb53e9d60340c1cd03fd04a0e27a2ad281d615""".split()
for a in named:
    print(a, kind(code(a, SNAP)), "/", kind(code(a)), "| nonce now", int(rpc("eth", "eth_getTransactionCount", [a, "latest"], source=SRC), 16), flush=True)
json.dump(res, open("state_generic.json", "w"), indent=1)
