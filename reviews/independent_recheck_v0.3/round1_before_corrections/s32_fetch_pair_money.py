"""Сеть: переводы USDT/USDC/DAI/WETH между адресами, связанными простым переводом WGNK (независимо от otc_history модели)."""
import json
from lib_rpc import get_logs
TT = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
TOK = ["0xdac17f958d2ee523a2206206994597c13d831ec7", "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2", "0x6b175474e89094c44da98b954eedeac495271d0f"]
addrs = json.load(open("s12_pair_addresses.json"))
t = ["0x" + a[2:].rjust(64, "0") for a in addrs]
ev = get_logs(TOK, [TT, t, t], 26_443_607 - 14_400, 26_476_062, step=6250)
json.dump(ev, open("s32_pair_money_logs.json", "w"))
print("token transfers among", len(addrs), "addresses:", len(ev))
