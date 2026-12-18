from lib import rpc, call, sel, pad, addr_of, etherscan, SNAP, WGNK
import csv, json, time
from collections import defaultdict
SRC = "public_hist"
T = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
rows = list(csv.DictReader(open("/a/03_registry/contract_decisions.csv", encoding="utf-8")))
gen = json.load(open("state_generic.json"))
def c(to, sig, args="", block=SNAP):
    time.sleep(0.12); return call("eth", to, sel(sig) + args, block, source=SRC)
def code(a, block="latest"):
    time.sleep(0.12); return rpc("eth", "eth_getCode", [a, block if isinstance(block, str) else hex(block)], source=SRC)
def U(r): return int(r, 16) if r and r != "0x" else None
def A(r): return addr_of(r[:66]) if r and len(r) >= 66 else r
def kind(cd): return "key" if cd in ("0x", "") else ("key+7702" if cd.startswith("0xef0100") else f"contract({(len(cd)-2)//2}b)")

print("=== ETHERSCAN getsourcecode ===")
targets = []
for i, r in enumerate(rows, 1):
    targets.append((f"row{i}", r["contract"]))
extra_impl = {}
for i, r in enumerate(rows, 1):
    g = gen[r["contract"]]
    for k in ("impl_snap", "impl_now"):
        if g.get(k) and g[k] not in extra_impl.values():
            extra_impl[f"row{i}.{k}"] = g[k]
# minimal proxies (rows 2,3) and beacon (row 5, 18)
for nm, a in (("row2", "0xcd654003e2fb3d5c517329cf8dc84ccd78d0b2c7"), ("row3", "0x6378457208561584c2e4d5b2dd90a4b0c20043ff"), ("payto45a6", "0x45a6e007c874ffc6321d6fb90eac272dd6864bfa")):
    cd = code(a)
    if cd.startswith("0x363d3d373d3d3d363d73"):
        extra_impl[nm + ".clone_of"] = "0x" + cd[22:62]
for nm, b in (("row5.beacon", "0xd25c6f0293d41758552b0b27d6f69353a1134d51"), ("row18.beacon", "0xf6ef8febba67e70640d5f293c8fe3ea35906990a")):
    im = A(c(b, "implementation()", block="latest")); ims = A(c(b, "implementation()"))
    print(nm, "implementation() snap/now", ims, im, "| beacon owner()", A(c(b, "owner()", block="latest")))
    if im: extra_impl[nm + ".impl_now"] = im
    if ims and ims != im: extra_impl[nm + ".impl_snap"] = ims
targets += list(extra_impl.items())
targets += [("payto45a6", "0x45a6e007c874ffc6321d6fb90eac272dd6864bfa"), ("row10.releaser", "0x4e5da24a82c6d14a54ff941750b75c711a3d68a3"), ("row20.payer", "0xad2eae16157002a97e11b4201d111e6cd4c977ca"),
            ("row18.shareToken", "0x42eb53e9d60340c1cd03fd04a0e27a2ad281d615"), ("7702target", "0x63c0c19a282a1b52b07dd5a65b58948a07dae32b")]
n_es = 0
for nm, a in targets:
    r = etherscan(1, module="contract", action="getsourcecode", address=a); n_es += 1
    x = r["result"][0] if isinstance(r.get("result"), list) else {}
    print(f"{nm:22s} {a} name={x.get('ContractName')!r} verified={bool(x.get('SourceCode'))} proxy={x.get('Proxy')} impl={x.get('Implementation')}", flush=True)

print("\n=== bytecode selector scan for unpublished step-2 contracts (transfer a9059cbb / transferFrom 23b872dd / approve 095ea7b3 / delegatecall opcode not checked) ===")
for i, r in enumerate(rows, 1):
    if r["code"].strip() != "не опубликован": continue
    a = r["contract"]; g = gen[a]
    cds = {"self": code(a)}
    if g.get("impl_now"): cds["impl_now"] = code(g["impl_now"])
    print(f"row{i} {a}", {k: {"len": (len(v) - 2) // 2, "transfer": "a9059cbb" in v, "transferFrom": "23b872dd" in v, "approve": "095ea7b3" in v, "owner()": "8da5cb5b" in v, "balanceOf": "70a08231" in v} for k, v in cds.items()}, flush=True)

print("\n=== ROW 12: any outgoing ERC-20 of any token (etherscan tokentx) ===")
a = "0x4ff1d40fb7b56665bf95d8d8e3a5320de46709a1"
r = etherscan(1, module="account", action="tokentx", address=a, startblock=0, endblock=99999999, page=1, offset=1000, sort="asc"); n_es += 1
tx = r.get("result") if isinstance(r.get("result"), list) else []
print(" total token transfers", len(tx), "| outgoing", sum(1 for t in tx if t["from"].lower() == a), "| tokens out", sorted(set(t["tokenSymbol"] for t in tx if t["from"].lower() == a))[:15], "| first/last block", (tx[0]["blockNumber"], tx[-1]["blockNumber"]) if tx else None)
r = etherscan(1, module="account", action="txlist", address=a, startblock=0, endblock=99999999, page=1, offset=1000, sort="asc"); n_es += 1
tl = r.get("result") if isinstance(r.get("result"), list) else []
from collections import Counter
print(" normal txs to contract", len(tl), "senders", Counter(t["from"] for t in tl).most_common(5), "last block", tl[-1]["blockNumber"] if tl else None)

print("\n=== ROW 14: second account ===")
v = "0x00700052c0608f670705380a4900e0a8080010cc"
g2 = "0x08a3c2a819e3de7aca384c798269b3ce1cd0e437"
print(" getBalance(WGNK, guess 0x08a3c2a819e3…e437)@snap", U(c(v, "getBalance(address,address)", pad(WGNK) + pad(g2))))
print(" unallocated = balance - allocatedFees @snap:", U(c(WGNK, "balanceOf(address)", pad(v))) - U(c(v, "allocatedFees(address)", pad(WGNK))))

print("\n=== ROW 18: share token holders by logs (etherscan getLogs) and borrow-L token ===")
pair = "0xd0162a989355b507f696feec3b835f073fe092d3"
for nm, tok in (("DEPOSIT_L tokens(0)", "0x42eb53e9d60340c1cd03fd04a0e27a2ad281d615"), ("BORROW_L tokens(3)", "0x2febe4c2093b2a00be222671cbfabed233fbf649")):
    r = etherscan(1, module="logs", action="getLogs", address=tok, fromBlock=0, toBlock=SNAP, topic0=T, page=1, offset=1000); n_es += 1
    lg = r.get("result") if isinstance(r.get("result"), list) else []
    bal = defaultdict(int)
    for l in lg:
        if len(l["topics"]) < 3: continue
        f = "0x" + l["topics"][1][-40:]; t = "0x" + l["topics"][2][-40:]; val = int(l["data"][:66], 16) if l["data"] != "0x" else 0
        bal[f] -= val; bal[t] += val
    print(nm, tok, "transfer logs up to snap:", len(lg), "first block", int(lg[0]["blockNumber"], 16) if lg else None)
    for h, b in sorted(bal.items(), key=lambda kv: -kv[1]):
        if b != 0:
            print("   holder(by logs)", h, b, "| balanceOf@snap", U(c(tok, "balanceOf(address)", pad(h))), "| kind", kind(code(h)) if int(h, 16) else "zero")
    print("   totalSupply@snap", U(c(tok, "totalSupply()")))
for h in ("0x57fb054732068abc075e72b26b8ace60c1d28dcf", "0x74eb970cb623634168904a92ca4c54d2d25a6e64"):
    print("  BORROW_L.balanceOf", h, U(c("0x2febe4c2093b2a00be222671cbfabed233fbf649", "balanceOf(address)", pad(h))))
for sig in ("totalAssets()", "getTickRange()", "externalLiquidity()", "referenceReserves()"):
    r = c(pair, sig); print(" ", sig, [int(r[2 + 64 * k:66 + 64 * k], 16) for k in range((len(r) - 2) // 64)] if r else r)

print("\n=== ROW 23 coinbase wallet owners kinds ===")
for o in ("0x6816acdeefeddbcf58ca75b037677befa33966f9", "0x7cdc493f1d88c0f01165e7663af019c86319e268", "0xf85210b21cc50302f477ba56686d2019dc9b67ad", "0xce788926f8836799b832af6197824441eddc3bb6"):
    print(" ", o, kind(code(o)))
print("\n=== Safe modules/guard (rows 22, 27, 28) ===")
for s in ("0xe6b738da243e8fa2a0ed5915645789add5de5152", "0x74eb970cb623634168904a92ca4c54d2d25a6e64", "0xffc41198cac84a5dc43aa5b641f9105ee98bf56c"):
    r = c(s, "getModulesPaginated(address,uint256)", pad("0x0000000000000000000000000000000000000001") + pad(hex(10)), "latest")
    n = int(r[2 + 128:2 + 192], 16) if r and len(r) >= 194 else None
    print(" ", s, "modules count now:", n, "| nonce()", U(c(s, "nonce()", block="latest")))
print("etherscan requests:", n_es)

print("\n=== ROW 21 / ROW 20 receipts: who paid ===")
L = json.load(open("wgnk_logs.json"))["logs"]
WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"; USDT = "0xdac17f958d2ee523a2206206994597c13d831ec7"
names = {WETH: "WETH", USDT: "USDT", WGNK: "WGNK"}
def receipt(h):
    time.sleep(0.15)
    r = rpc("eth", "eth_getTransactionReceipt", [h], source=SRC)
    t = rpc("eth", "eth_getTransactionByHash", [h], source=SRC)
    print("  tx", h, "block", int(r["blockNumber"], 16), "from", r["from"], "to", r["to"], "value_eth", int(t["value"], 16) / 1e18, "gas_eth", int(r["gasUsed"], 16) * int(r["effectiveGasPrice"], 16) / 1e18)
    for l in r["logs"]:
        if l["topics"] and l["topics"][0] == T and len(l["topics"]) == 3 and l["address"].lower() in names:
            dec = {"WETH": 18, "USDT": 6, "WGNK": 9}[names[l["address"].lower()]]
            print("     ", names[l["address"].lower()], "0x" + l["topics"][1][-40:], "->", "0x" + l["topics"][2][-40:], int(l["data"], 16) / 10 ** dec)
for h in ("0x2873249d3ac8c9ad192d3e2698c983f1db2f9088759ad765f29a0d732deac87c", "0x116aea4427cb0822907759d009e9f3aed22a97d6ff4243ef749300af527022d1"):
    receipt(h)
a20 = "0x0faeb60e1b406c2f84454f169a2512a5792e1aa8"
hs = [l["tx"] for l in L if l["t"] == a20]
print(" row20 sample receipts (first, last of 23):")
for h in (hs[0], hs[-1]):
    receipt(h)
print(" WGNK balance now of 0x0faeb60e:", U(c(WGNK, "balanceOf(address)", pad(a20), "latest")), "| USDT now of payer 0xad2eae16:", U(c(USDT, "balanceOf(address)", pad("0xad2eae16157002a97e11b4201d111e6cd4c977ca"), "latest")))
