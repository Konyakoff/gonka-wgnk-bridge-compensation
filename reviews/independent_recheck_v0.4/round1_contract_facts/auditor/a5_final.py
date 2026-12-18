from lib import rpc, call, sel, pad, addr_of, etherscan, SNAP, WGNK
import time
SRC = "public_hist"
ADMIN = "0xb53127684a568b3173ae13b9f8a6016e243e63b0e8ee1178d6a717850b5d6103"
def c(to, sig, args="", block=SNAP, src=SRC):
    time.sleep(0.12); return call("eth", to, sel(sig) + args, block, source=src)
def code(a):
    time.sleep(0.12); cd = rpc("eth", "eth_getCode", [a, "latest"], source=SRC)
    return "key" if cd in ("0x", "") else ("key+7702" if cd.startswith("0xef0100") else f"contract({(len(cd)-2)//2}b)")
def slot(a, s, b="latest"):
    time.sleep(0.12); return addr_of(rpc("eth", "eth_getStorageAt", [a, s, b if isinstance(b, str) else hex(b)], source=SRC))
print("=== EIP-1967 admin slot (now) ===")
for nm, a in (("row1", "0x3ee18b2214aff97000d974cf647e7c347e8fa585"), ("row4", "0x8f0382db29d2467bb565c15138ae07ff1730eda8"), ("row8", "0x43de2d77bf8027e25dbd179b491e8d64f38398aa"), ("row11", "0xad3b67bca8935cb510c8d18bd45f0b94f54a968f"),
              ("row13", "0x00000688768803bbd44095770895ad27ad6b0d95"), ("row25", "0xa243d7d2e2e7984511331dbbf2cf3acfe7dccc96"), ("row26", "0x0d07033f478f3b585397b854df4a7163cbe8986f")):
    ad = slot(a, ADMIN)
    print(nm, a, "admin", ad, code(ad) if ad else "")
print("=== beacon owners ===")
for nm, o in (("row18 beacon owner", "0x7cca80b20e103924eeaa9785109b51e8345027dd"), ("row5 beacon owner", "0x9f8102b1bb05785bad2874f2c7b1aaea4c6d976a")):
    print(nm, o, code(o), "getThreshold", c(o, "getThreshold()", block="latest"))
print("=== row18: third share holder ===")
h = "0x1a411b0fd1f368d2f413a8cbb6aad425c923015b"
r = etherscan(1, module="contract", action="getsourcecode", address=h)
x = r["result"][0] if isinstance(r.get("result"), list) else {}
print(h, "name", x.get("ContractName"), "verified", bool(x.get("SourceCode")))
pair = "0xd0162a989355b507f696feec3b835f073fe092d3"
r = c(h, "getPair(address,address)", pad(WGNK) + pad("0xdac17f958d2ee523a2206206994597c13d831ec7"), "latest")
print(" factory.getPair(WGNK,USDT)", addr_of(r) if r else r, "== pair:", (addr_of(r) == pair) if r else None)
print("=== cross-source (alchemy) spot checks at snapshot ===")
chk = [("row1 outstandingBridged", "0x3ee18b2214aff97000d974cf647e7c347e8fa585", "outstandingBridged(address)", pad(WGNK)),
       ("row18 DEPOSIT_L supply", "0x42eb53e9d60340c1cd03fd04a0e27a2ad281d615", "totalSupply()", ""),
       ("row18 BORROW_L supply", "0x2febe4c2093b2a00be222671cbfabed233fbf649", "totalSupply()", ""),
       ("row18 BORROW_L of 0x57fb", "0x2febe4c2093b2a00be222671cbfabed233fbf649", "balanceOf(address)", pad("0x57fb054732068abc075e72b26b8ace60c1d28dcf")),
       ("row14 allocatedFees", "0x00700052c0608f670705380a4900e0a8080010cc", "allocatedFees(address)", pad(WGNK)),
       ("row12 owner", "0x4ff1d40fb7b56665bf95d8d8e3a5320de46709a1", "owner()", "")]
for nm, to, sig, args in chk:
    a = c(to, sig, args, SNAP, "alchemy"); b = c(to, sig, args, SNAP, SRC)
    print(nm, "alchemy", int(a, 16) if a else a, "| open", int(b, 16) if b else b, "| equal", a == b)
