"""Own helpers for the C-27 re-check: pure-Python keccak-256 and a patient JSON-RPC client for public nodes (no keys)."""
import json, time, urllib.request, urllib.error

# ---- keccak-256 (original Keccak padding 0x01, not SHA3's 0x06)
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
       0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
       0x000000000000800A, 0x800000008000000A, 0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _f(a):
    for rc in _RC:
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ (((c[(x + 1) % 5] << 1) | (c[(x + 1) % 5] >> 63)) & _M) for x in range(5)]
        a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                r = _ROT[x][y]
                b[y][(2 * x + 3 * y) % 5] = ((a[x][y] << r) | (a[x][y] >> (64 - r))) & _M if r else a[x][y]
        a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        a[0][0] ^= rc
    return a


def keccak256(data: bytes) -> bytes:
    rate = 136
    p = bytearray(data) + b"\x01" + b"\x00" * ((-len(data) - 2) % rate) + b"\x80" if (len(data) + 1) % rate else bytearray(data) + b"\x81"
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        blk = p[off:off + rate]
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        a = _f(a)
    out = b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))
    return out


def sel(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()[:8]


def topic(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()


def pad(addr: str) -> str:
    return addr.lower().replace("0x", "").rjust(64, "0")


NODES = ["https://rpc.mevblocker.io", "https://ethereum-rpc.publicnode.com"]
_last = [0.0]


def rpc(method, params, node=None, tries=8, pause=1.2):
    """One request at a time, with a pause between requests; retries on 429 / transport errors. Returns (result, node)."""
    order = [node] if node else NODES
    err = None
    for attempt in range(tries):
        for url in order:
            wait = pause - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            _last[0] = time.time()
            req = urllib.request.Request(url, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                         headers={"Content-Type": "application/json", "User-Agent": "recheck-script/1.0"})
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    j = json.loads(r.read())
                if "error" in j:
                    err = f"{url}: {j['error']}"
                    continue
                return j["result"], url
            except urllib.error.HTTPError as e:
                err = f"{url}: HTTP {e.code}"
                if e.code == 429:
                    time.sleep(4 + 3 * attempt)
            except Exception as e:  # noqa
                err = f"{url}: {type(e).__name__} {e}"
        time.sleep(2 + 2 * attempt)
    raise RuntimeError(f"{method} failed: {err}")


def call(to, data, block, node=None):
    return rpc("eth_call", [{"to": to, "data": data}, hex(block) if isinstance(block, int) else block], node)


if __name__ == "__main__":
    # self-test of keccak against well-known values
    assert keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
    for s, want in (("balanceOf(address)", "0x70a08231"), ("totalSupply()", "0x18160ddd"), ("transfer(address,uint256)", "0xa9059cbb"),
                    ("protocolFees()", "0x1ad8b03b"), ("protocolFeesAccrued(address)", "0x97e8cd4e")):
        print(s, sel(s), "OK" if sel(s) == want else "MISMATCH with the well-known " + want)
    print("Transfer topic", topic("Transfer(address,address,uint256)"))
    assert topic("Transfer(address,address,uint256)") == "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    print("keccak self-test passed")
