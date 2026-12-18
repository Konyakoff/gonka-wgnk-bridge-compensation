"""Keccak-256 and secp256k1 public-key recovery in plain Python, no dependencies.

An independent second implementation: the robot recovers the signer with `eth-account` AND with this
module and refuses to decide if the two disagree. It is also what `verify_requests.py` falls back to
when `eth-account` is not installed, so anyone can re-check the public file with a bare Python.

Not constant-time. It only ever handles public data (signatures, addresses), never a private key.
"""
from __future__ import annotations

# ── Keccak-256 (the original Keccak padding 0x01, as Ethereum uses; not NIST SHA3-256) ──────────────
_RC = (0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008)
_ROT = ((0, 36, 3, 41, 18), (1, 44, 10, 45, 2), (62, 6, 43, 15, 61), (28, 55, 25, 21, 56), (27, 20, 39, 8, 14))
_M64 = (1 << 64) - 1


def _rol(x: int, n: int) -> int:
    return ((x << n) | (x >> (64 - n))) & _M64 if n else x


def _permute(a: list[list[int]]) -> None:
    for rc in _RC:
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y] ^ d[x], _ROT[x][y])
        for x in range(5):
            for y in range(5):
                a[x][y] = b[x][y] ^ (~b[(x + 1) % 5][y] & b[(x + 2) % 5][y])
        a[0][0] ^= rc


def keccak256(data: bytes) -> bytes:
    rate = 136
    p = bytearray(data) + b"\x01"
    p += b"\x00" * (-len(p) % rate)
    p[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(p[off + 8 * i:off + 8 * i + 8], "little")
        _permute(a)
    return b"".join(a[i % 5][i // 5].to_bytes(8, "little") for i in range(4))


# ── secp256k1 ───────────────────────────────────────────────────────────────────────────────────────
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def _add(a, b):
    """Affine point addition; None is the point at infinity."""
    if a is None:
        return b
    if b is None:
        return a
    (x1, y1), (x2, y2) = a, b
    if x1 == x2:
        if (y1 + y2) % P == 0:
            return None
        lam = 3 * x1 * x1 * pow(2 * y1, -1, P) % P
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, P) % P
    x3 = (lam * lam - x1 - x2) % P
    return x3, (lam * (x1 - x3) - y1) % P


def _mul(k: int, pt):
    acc = None
    while k:
        if k & 1:
            acc = _add(acc, pt)
        pt = _add(pt, pt)
        k >>= 1
    return acc


def recover_pubkey(msg_hash: bytes, r: int, s: int, rec: int) -> tuple[int, int]:
    """SEC 1 §4.1.6 for secp256k1. `rec` is 0 or 1 (parity of R.y). Raises ValueError on bad input."""
    if len(msg_hash) != 32 or rec not in (0, 1) or not (0 < r < N and 0 < s < N):
        raise ValueError("bad signature values")
    y2 = (pow(r, 3, P) + 7) % P
    y = pow(y2, (P + 1) // 4, P)
    if y * y % P != y2:
        raise ValueError("r is not the x coordinate of a curve point")
    if y & 1 != rec:
        y = P - y
    e = int.from_bytes(msg_hash, "big")
    ri = pow(r, -1, N)
    q = _add(_mul(s * ri % N, (r, y)), _mul(-e * ri % N, G))
    if q is None:
        raise ValueError("recovered the point at infinity")
    return q


def pubkey_to_address(q: tuple[int, int]) -> str:
    return "0x" + keccak256(q[0].to_bytes(32, "big") + q[1].to_bytes(32, "big"))[12:].hex()


def eip191_hash(text: str) -> bytes:
    """Hash that `personal_sign` signs: keccak256("\\x19Ethereum Signed Message:\\n" + len + message)."""
    m = text.encode("utf-8")
    return keccak256(b"\x19Ethereum Signed Message:\n" + str(len(m)).encode("ascii") + m)


def recover_address(text: str, r: int, s: int, rec: int) -> str:
    """Lower-case address of the key that signed `text` with personal_sign."""
    return pubkey_to_address(recover_pubkey(eip191_hash(text), r, s, rec))


def to_checksum(addr: str) -> str:
    """EIP-55 form of a 0x + 40 hex address."""
    h = addr[2:].lower()
    k = keccak256(h.encode("ascii")).hex()
    return "0x" + "".join(c.upper() if int(k[i], 16) >= 8 else c for i, c in enumerate(h))
