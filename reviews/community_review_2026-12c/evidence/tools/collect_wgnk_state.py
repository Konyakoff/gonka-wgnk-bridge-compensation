#!/usr/bin/env python3
"""Состояние контракта моста WGNK сейчас и на снимке (открытый узел; чтение): режим, последняя эпоха ключа, владелец, выпуск,
остатки на адресе самого токена и на расчётном контракте CoW, комиссии протокола в пулах Uniswap v3. Результат: 01_raw/eth/extra/wgnk_state.json."""
import sys, time
sys.dont_write_bytecode = True
from lib import SNAP, WGNK, addr_of, call, pad, rpc, save, sel   # noqa: E402

COW = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"
u = lambda sig, args="", blk="latest", to=WGNK, src="public": call("eth", to, sel(sig) + args, blk, source=src)
i = lambda x: int(x, 16) if x and x != "0x" else None
now = int(rpc("eth", "eth_blockNumber", [], source="public"), 16)
ts = int(rpc("eth", "eth_getBlockByNumber", [hex(now), False], source="public")["timestamp"], 16)
info = u("getLatestEpochInfo()")
out = {"block_now": now, "time_now": ts, "state_now (0 admin control, 1 normal operation)": i(u("getCurrentState()")),
       "latest_epoch_id": int(info[2:66], 16), "latest_key_submission_timestamp": int(info[66:130], 16),
       "owner": addr_of(u("owner()")), "timeout_reached": i(u("isTimeoutReached()")),
       "total_supply_now": i(u("totalSupply()")) / 1e9, "wgnk_on_token_contract_now": i(u("balanceOf(address)", pad(WGNK))) / 1e9,
       "wgnk_on_cow_settlement_now": i(u("balanceOf(address)", pad(COW))) / 1e9,
       "snapshot": {"block": SNAP, "total_supply": i(u("totalSupply()", "", hex(SNAP), src="public_hist")) / 1e9,
                    "wgnk_on_token_contract": i(u("balanceOf(address)", pad(WGNK), hex(SNAP), src="public_hist")) / 1e9,
                    "wgnk_on_cow_settlement": i(u("balanceOf(address)", pad(COW), hex(SNAP), src="public_hist")) / 1e9}}
out["seconds_since_last_key"] = ts - out["latest_key_submission_timestamp"]
out["timeout_at"] = out["latest_key_submission_timestamp"] + 30 * 86400
code = rpc("eth", "eth_getCode", [out["owner"], "latest"], source="public")
out["owner_kind"] = "contract" if len(code) > 2 else "key address"
out["owner_code_bytes"] = (len(code) - 2) // 2
save("eth/extra/wgnk_state.json", out)
import json; print(json.dumps(out, indent=1))
