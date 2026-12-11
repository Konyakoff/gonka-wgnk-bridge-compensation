"""Сеть: события ERC-6909 Transfer контракта PoolManager с id = WGNK (WGNK в виде «требований» внутри Uniswap v4, без события Transfer токена)."""
import json
from lib_rpc import get_logs
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
T6909 = "0x1b3d7edb2e9c0b0e7c525b20aaaef0f5940d2ed71663c7d39266ecafac728859"
W32 = "0x" + "972a7a92d92796a98801a8818bcf91f1648f2f68".rjust(64, "0")
ev = get_logs(PM, [T6909, None, None, W32], 25_080_000, 26_480_449, step=6250)
json.dump(ev, open("s15_pm_6909_wgnk.json", "w"))
print("6909 WGNK transfer events:", len(ev))
