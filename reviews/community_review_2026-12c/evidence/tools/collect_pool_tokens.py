#!/usr/bin/env python3
"""Шаг 7 (сеть): пул Ammalgam — выпуск всех шести токенов учёта на блоке снимка (доли ликвидности, вклады X/Y, долги L/X/Y)
и обёрнутый WGNK deBridge в HyperEVM (выпуск на момент снимка). Результат: 01_raw/eth/extra/ammalgam_tokens.json, 01_raw/bridges/hyperevm_token.json."""
import sys
sys.dont_write_bytecode = True
from lib import SNAP, addr_of, call, load, pad, rpc, save, sel                    # noqa: E402

PAIR = "0xd0162a989355b507f696feec3b835f073fe092d3"
NAMES = ["DEPOSIT_L", "DEPOSIT_X", "DEPOSIT_Y", "BORROW_L", "BORROW_X", "BORROW_Y"]
out = {"snapshot_block": SNAP, "tokens": {}}
for i, n in enumerate(NAMES):
    t = addr_of(call("eth", PAIR, sel("tokens(uint256)") + f"{i:064x}", SNAP))
    ts = call("eth", t, sel("totalSupply()"), SNAP) if t else None
    out["tokens"][n] = {"address": t, "total_supply_at_snapshot": str(int(ts, 16)) if ts and ts != "0x" else None}
for n in ("getReserves()", "underlyingTokens()"):
    w = call("eth", PAIR, sel(n), SNAP)
    out[n] = [str(int(w[2 + 64 * i:66 + 64 * i], 16)) if not int(w[2 + 64 * i:66 + 64 * i], 16) >> 128 else "0x" + w[26 + 64 * i:66 + 64 * i] for i in range((len(w) - 2) // 64)] if w else None
save("eth/extra/ammalgam_tokens.json", out)
print(out)
h = load("bridges/hyperevm.json")
tok, blk = "0xdca43b4fe8331a5cdb10a8e8a98649f6ba7de4ea", h["block_at_snapshot_time"]
u = lambda d, b: (lambda w: int(w, 16) if w and w != "0x" else None)(call("hyper", tok, d, b))   # noqa: E731
r = {"wrapped_token": tok, "block_at_snapshot_time": blk, "decimals": u(sel("decimals()"), "latest"), "total_supply_at_snapshot": str(u(sel("totalSupply()"), blk)),
     "total_supply_now": str(u(sel("totalSupply()"), "latest")),
     "named_by_reviewer_at_snapshot": {a: str(u(sel("balanceOf(address)") + pad(a), blk)) for a in h["named_by_reviewer"]}}
save("bridges/hyperevm_token.json", r)
print(r)
