"""Сеть: все пулы с WGNK у фабрик Uniswap v3, Uniswap v2, SushiSwap v2, PancakeSwap v3 (события создания пула с WGNK в индексируемых полях)."""
import json
from lib_rpc import get_logs
W32 = "0x" + "972a7a92d92796a98801a8818bcf91f1648f2f68".rjust(64, "0")
F = {"univ3": ("0x1f98431c8ad98523631ae4a59f267346ea31f984", "0x783cca1c0412dd0d695e784568c96da2e9c22ff989357a2e8b1d9b2b4e6b7118"),
     "univ2": ("0x5c69bee701ef814a2b6a3edd4b1652cb9cc5aa6f", "0x0d3648bd0f6ba80134a33ba9275ac585d9d315f0ad8355cddefde31afa28d0e9"),
     "sushi": ("0xc0aee478e3658e2610c5f7a4a2e1777ce9e4f2ac", "0x0d3648bd0f6ba80134a33ba9275ac585d9d315f0ad8355cddefde31afa28d0e9"),
     "pancakev3": ("0x0bfbcf9fa4f9c56b0f40a671ad40e0805a091865", "0x783cca1c0412dd0d695e784568c96da2e9c22ff989357a2e8b1d9b2b4e6b7118")}
out = {}
addrs = [a for a, _ in F.values()]
for t0 in sorted({t for _, t in F.values()}):
    for topics in ([t0, W32], [t0, None, W32]):
        for lg in get_logs(addrs, topics, 25_080_000, 26_480_449, step=6250):
            out.setdefault(lg["address"].lower(), []).append({"block": int(lg["blockNumber"], 16), "tx": lg["transactionHash"], "topics": lg["topics"], "data": lg["data"]})
json.dump(out, open("s20_factories_wgnk.json", "w"), indent=1)
for a, x in out.items():
    for e in x:
        print(a, e["block"], [t[-40:] for t in e["topics"][1:]], e["data"][-40:] if a != "0x1f98431c8ad98523631ae4a59f267346ea31f984" else e["data"][-40:])
print("done", {a: len(x) for a, x in out.items()})
