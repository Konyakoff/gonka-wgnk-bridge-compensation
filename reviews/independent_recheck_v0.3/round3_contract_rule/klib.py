"""Shared helpers for the independent re-check of C-21 (host python3, no pandas)."""
import json, sys, time, urllib.request, urllib.error
sys.dont_write_bytecode = True
sys.path.insert(0, "<work-root>/02_work_v0.3/tools")
from eip55 import keccak256  # noqa: E402

SNAP = 26_443_612
FREEZE = 26_475_449
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
TENDERLY = "https://gateway.tenderly.co/public/mainnet"
DRPC = "https://eth.drpc.org"
BLAST = "https://eth-mainnet.public.blastapi.io"
MEV = "https://rpc.mevblocker.io"
PUBNODE = "https://ethereum-rpc.publicnode.com"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SLOT_IMPL = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
SLOT_BEACON = "0xa3f0ad74e5423aebfd80d3ef4346578335a9a72aeaee59ff6cb3582b35133d50"
SLOT_ADMIN = "0xb53127684a568b3173ae13b9f8a6016e243e63b6e8ee1178d6a717850b5d6103"


def _post(url, payload, timeout=40):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", "User-Agent": "research-client"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def rpc(url, method, params, tries=6, allow_error=False):
    """Single JSON-RPC request with back-off. allow_error=True returns {'error': ...} dict for node answers with an error."""
    err = None
    for i in range(tries):
        try:
            r = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if "error" in r:
                msg = str(r["error"])[:200]
                if allow_error and ("revert" in msg.lower() or "execution" in msg.lower() or "invalid opcode" in msg.lower() or "out of gas" in msg.lower()):
                    return {"error": msg}
                raise RuntimeError(msg)
            return r["result"]
        except urllib.error.HTTPError as e:
            err = e
            time.sleep(2 + 3 * i if e.code == 429 else 1 + i)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(1 + 1.5 * i)
    raise RuntimeError(f"{url} {method} failed: {err}")


def bl(b):
    return b if isinstance(b, str) else hex(b)


def sel(sig):
    return "0x" + keccak256(sig.encode())[:4].hex()


def topic(sig):
    return "0x" + keccak256(sig.encode()).hex()


def call(url, to, sig, args="", block="latest"):
    """eth_call; returns hex string or None when the node answers with a revert."""
    r = rpc(url, "eth_call", [{"to": to, "data": sel(sig) + args}, bl(block)], allow_error=True)
    return None if isinstance(r, dict) else r


def addr_of(word):
    if not word or len(word) < 66:
        return None
    v = int(word[:66], 16)
    if v == 0 or v >> 160:
        return None
    return "0x" + word[26:66]


def kind(code):
    c = (code or "0x").lower()
    if c in ("0x", "0x0"):
        return "key"
    if c.startswith("0xef0100") and len(c) == 2 + 46:
        return "key7702"
    return "contract"
