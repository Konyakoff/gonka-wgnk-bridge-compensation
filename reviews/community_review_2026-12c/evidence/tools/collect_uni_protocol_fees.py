#!/usr/bin/env python3
"""Комиссии протокола Uniswap в пулах с WGNK на блоке снимка (открытый узел с историей; чтение). Результат: 01_raw/eth/extra/uni_protocol_fees.json."""
import sys, json
sys.dont_write_bytecode = True
from lib import SNAP, WGNK, addr_of, call, pad, save, sel   # noqa: E402
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
out = {"block": SNAP, "v3": {}}
for p in ("0x203ee836d417cf944133bbdd2c62b4bc7388c55d", "0xdbc0edbced03c87a7f287f9949e01c012511f117"):
    c = lambda sig, a="": call("eth", p, sel(sig) + a, hex(SNAP), source="public_hist")
    t0, t1 = addr_of(c("token0()")), addr_of(c("token1()"))
    pf = c("protocolFees()"); f0, f1 = int(pf[2:66], 16), int(pf[66:130], 16)
    s0 = c("slot0()"); fee_protocol = int(s0[2 + 64 * 5: 2 + 64 * 6], 16)
    fac = addr_of(c("factory()"))
    own = addr_of(call("eth", fac, sel("owner()"), hex(SNAP), source="public_hist"))
    bal = int(call("eth", WGNK, sel("balanceOf(address)") + pad(p), hex(SNAP), source="public_hist"), 16)
    out["v3"][p] = {"token0": t0, "token1": t1, "protocol_fees_wgnk": (f0 if t0 == WGNK else f1) / 1e9, "protocol_fees_other_token_units": f1 if t0 == WGNK else f0,
                    "slot0_feeProtocol": fee_protocol, "factory": fac, "factory_owner": own, "pool_wgnk_balance": bal / 1e9}
out["v4_pool_manager"] = {"address": PM, "protocol_fees_accrued_wgnk": int(call("eth", PM, sel("protocolFeesAccrued(address)") + pad(WGNK), hex(SNAP), source="public_hist"), 16) / 1e9,
                          "protocol_fee_controller": addr_of(call("eth", PM, sel("protocolFeeController()"), hex(SNAP), source="public_hist")),
                          "wgnk_balance": int(call("eth", WGNK, sel("balanceOf(address)") + pad(PM), hex(SNAP), source="public_hist"), 16) / 1e9}
out["total_protocol_fees_wgnk"] = sum(v["protocol_fees_wgnk"] for v in out["v3"].values()) + out["v4_pool_manager"]["protocol_fees_accrued_wgnk"]
save("eth/extra/uni_protocol_fees.json", out); print(json.dumps(out, indent=1))
