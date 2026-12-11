#!/usr/bin/env python3
"""Тезис 2.2: события пулов WGNK, собранные независимо от переводов WGNK.

Сеть: открытые узлы Ethereum (без ключей). Пишет в ../ (папка evidence):
  t2_pool_events_raw.json.gz   — все скачанные события как есть
  t2_v4_swaps.csv              — каждый Swap пулов v4 с WGNK за окна А+Б и отметка «есть в данных модели»
  t2_pool_events_summary.json  — счётчики по видам событий и список транзакций, которых нет в данных модели
  t2_missing_txs.json.gz       — транзакция, квитанция и блок для каждой недостающей транзакции

Запуск:  python3 t2_collect_pool_events.py /путь/к/00_baseline_v0.2 [--full]

Без --full: события пулов за окна А+Б (минуты). С --full дополнительно: поиск пулов v4 с WGNK по событиям Initialize и
пулов на фабриках Uniswap v2/v3, Sushi, Pancake по событиям создания пула с блока SCAN_FROM (тысячи запросов; открытый
узел ограничивает частоту, поэтому это долго). Список пулов без --full проверяет отдельный скрипт t2_pool_lists.py
(→ t2_pool_lists.json).
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
import time
import urllib.request
from pathlib import Path

BASE = Path(sys.argv[1])
FULL = "--full" in sys.argv
OUT = Path(__file__).resolve().parents[1]
RPC_LOGS = "https://rpc.mevblocker.io"
RPC_ANY = ["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://rpc.mevblocker.io"]
SCAN_FROM = 24_800_000      # заведомо раньше первого пула с WGNK (первый пул v4 в данных модели — блок 25 248 811)
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
KEY_BLOCK, T1_BLOCK, T2_BLOCK = 26_443_607, 26_445_519, 26_475_449
FACTORIES = {
    "uniswap_v3": ("0x1f98431c8ad98523631ae4a59f267346ea31f984", "PoolCreated(address,address,uint24,int24,address)"),
    "uniswap_v2": ("0x5c69bee701ef814a2b6a3edd4b1652cb9cc5aa6f", "PairCreated(address,address,address,uint256)"),
    "sushi_v2": ("0xc0aee478e3658e2610c5f7a4a2e1777ce9e4f2ac", "PairCreated(address,address,address,uint256)"),
    "sushi_v3": ("0xbaceb8ec6b9355dfc0269c18bac9d6e2bdc29c4f", "PoolCreated(address,address,uint24,int24,address)"),
    "pancake_v3": ("0x0bfbcf9fa4f9c56b0f40a671ad40e0805a091865", "PoolCreated(address,address,uint24,int24,address)"),
}


def call(url: str, method: str, params: list):
    req = urllib.request.Request(url, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "curl/8"})
    return json.load(urllib.request.urlopen(req, timeout=60))


def rpc(method: str, params: list, urls=RPC_ANY):
    last = None
    for _ in range(4):
        for u in urls:
            try:
                r = call(u, method, params)
                if r.get("result") is not None:
                    return r["result"]
                last = r.get("error")
            except Exception as e:  # noqa: BLE001
                last = repr(e)[:120]
        time.sleep(2)
    raise RuntimeError(f"{method}: {last}")


def topic(sig: str) -> str:
    return rpc("web3_sha3", ["0x" + sig.encode().hex()])


def logs(address: str, topics: list, lo: int, hi: int, step: int = 10_000) -> list:
    """Узел отдаёт не более 10 000 блоков и 10 000 событий за запрос; при превышении шаг уменьшается."""
    out, b, fails = [], lo, 0
    step = min(step, 10_000)
    while b <= hi:
        e = min(b + step - 1, hi)
        try:
            r = call(RPC_LOGS, "eth_getLogs", [{"address": address, "fromBlock": hex(b), "toBlock": hex(e), "topics": topics}])
        except Exception as ex:  # noqa: BLE001
            fails += 1
            if fails > 200:
                raise RuntimeError(f"eth_getLogs keeps failing at block {b}: {ex!r}")
            time.sleep(6 if "429" in repr(ex) else 3)
            continue
        if "result" in r and r["result"] is not None:
            out += r["result"]
            b, fails = e + 1, 0
        elif (r.get("error") or {}).get("code") == -32005 and step > 50:
            step //= 2
        else:
            fails += 1
            if fails > 30:
                raise RuntimeError(f"eth_getLogs keeps failing at block {b}: {r.get('error')}")
            time.sleep(3)
    return out


def s256(x: str) -> int:
    v = int(x, 16)
    return v - (1 << 256) if v >> 255 else v


def main() -> None:
    v4x = json.load(gzip.open(BASE / "data/raw/eth/v4_extra.json.gz"))
    raw_txs = set(json.load(gzip.open(BASE / "data/raw/eth/post_txs.json.gz")))
    pools = {p["pool_id"]: p for p in v4x["pools"]}
    ids = list(pools)
    w32 = "0x" + "0" * 24 + WGNK[2:]
    T = {name: topic(sig) for name, sig in {
        "v4_swap": "Swap(bytes32,address,int128,int128,uint160,uint128,int24,uint24)",
        "v4_modify": "ModifyLiquidity(bytes32,address,int24,int24,int256,bytes32)",
        "v4_donate": "Donate(bytes32,address,uint256,uint256)",
        "v4_init": "Initialize(bytes32,address,address,uint24,int24,address,uint160,int24)",
        "erc6909_transfer": "Transfer(address,address,address,uint256,uint256)",
        "v3_swap": "Swap(address,address,int256,int256,uint160,uint128,int24)",
        "v3_mint": "Mint(address,address,int24,int24,uint128,uint256,uint256)",
        "v3_burn": "Burn(address,int24,int24,uint128,uint256,uint256)",
        "v3_collect": "Collect(address,address,int24,int24,uint128,uint128)",
        "v3_collect_protocol": "CollectProtocol(address,address,uint128,uint128)",
    }.items()}
    raw: dict = {"topics": T, "window": [KEY_BLOCK, T2_BLOCK]}
    summary: dict = {"window_blocks": [KEY_BLOCK, T2_BLOCK], "t1_block": T1_BLOCK, "raw_dataset_txs": len(raw_txs)}

    def win(b: int) -> str:
        return "A" if b <= T1_BLOCK else "B"

    def note(name: str, ev: list) -> list:
        txs = sorted({(int(l["blockNumber"], 16), l["transactionHash"]) for l in ev})
        miss = [(b, h) for b, h in txs if h not in raw_txs]
        summary[name] = {"events": len(ev), "txs": len(txs), "txs_in_raw_dataset": len(txs) - len(miss),
                         "txs_missing": [{"block": b, "window": win(b), "tx": h} for b, h in miss]}
        print(f"{name}: events {len(ev)}, txs {len(txs)}, missing from raw dataset {len(miss)}", flush=True)
        return miss

    # 1) Uniswap v4: события по 25 пулам с WGNK за окна А+Б
    missing = set()
    for name in ("v4_swap", "v4_modify", "v4_donate"):
        ev = logs(PM, [T[name], ids], KEY_BLOCK, T2_BLOCK)
        raw[name] = ev
        missing |= set(note(name, ev))
    # требования ERC-6909 на WGNK внутри PoolManager (id = адрес токена)
    ev = logs(PM, [T["erc6909_transfer"], None, None, w32], KEY_BLOCK, T2_BLOCK)
    raw["erc6909_transfer_wgnk"] = ev
    missing |= set(note("erc6909_transfer_wgnk", ev))
    # новые пулы v4 с WGNK, созданные в окнах (в данных модели 25 пулов)
    init = (logs(PM, [T["v4_init"], None, w32], SCAN_FROM, T2_BLOCK) + logs(PM, [T["v4_init"], None, None, w32], SCAN_FROM, T2_BLOCK)) if FULL else []
    raw["v4_init_wgnk"] = init
    summary["v4_pools_with_wgnk"] = ({"found_on_chain_since_block": SCAN_FROM, "found": len({l["topics"][1] for l in init}),
                                      "in_model": len(ids), "not_in_model": sorted({l["topics"][1] for l in init} - set(ids))} if FULL else
                                     {"in_model": len(ids), "note": "полный поиск по событиям Initialize — t2_pool_lists.py → t2_pool_lists.json"})
    print("v4 pools with WGNK:", summary["v4_pools_with_wgnk"], flush=True)

    # 2) Uniswap v3: два пула модели — все события за окна
    lpx = json.load(gzip.open(BASE / "data/raw/eth/lp_extra.json.gz"))
    v3_pools = sorted(k for k in (lpx.get("slot0") or {}) if len(k) == 42)      # адреса пулов v3 (в том же словаре есть идентификаторы пулов v4)
    summary["v3_pools_in_model"] = v3_pools
    for name in ("v3_swap", "v3_mint", "v3_burn", "v3_collect"):
        ev = []
        for p in v3_pools:
            ev += logs(p, [T[name]], KEY_BLOCK, T2_BLOCK)
        raw[name] = ev
        missing |= set(note(name, ev))

    # сбор комиссии протокола Uniswap из пулов v3 (находка Д-18): WGNK в этих транзакциях не двигается, в «недостающие» для
    # пробного пересчёта они не включаются — отдельный счётчик
    ev = []
    for p in v3_pools:
        ev += logs(p, [T["v3_collect_protocol"]], KEY_BLOCK, T2_BLOCK)
    raw["v3_collect_protocol"] = ev
    cp_tx = sorted({(int(l["blockNumber"], 16), l["transactionHash"]) for l in ev})
    a0 = sum(int(l["data"][2:66], 16) for l in ev)
    a1 = sum(int(l["data"][66:130], 16) for l in ev)
    summary["v3_collect_protocol"] = {"events": len(ev), "txs": len(cp_tx), "txs_in_raw_dataset": sum(1 for _, h in cp_tx if h in raw_txs),
                                      "amount0_wgnk": a0 / 1e9, "amount1_usdt": a1 / 1e6, "txs_list": [{"block": b, "tx": h} for b, h in cp_tx]}
    print("v3_collect_protocol:", {k: v for k, v in summary["v3_collect_protocol"].items() if k != "txs_list"}, flush=True)

    # 3) Пулы с WGNK, которых модель не знает: события создания пулов на фабриках
    fact: dict = {}
    for fname, (faddr, sig) in (FACTORIES.items() if FULL else ()):
        t0 = topic(sig)
        ev = logs(faddr, [t0, w32], SCAN_FROM, T2_BLOCK) + logs(faddr, [t0, None, w32], SCAN_FROM, T2_BLOCK)
        raw[f"factory_{fname}"] = ev
        fact[fname] = [{"block": int(l["blockNumber"], 16), "tx": l["transactionHash"], "token0": "0x" + l["topics"][1][-40:],
                        "token1": "0x" + l["topics"][2][-40:], "pool": "0x" + l["data"][-40:] if "v3" in fname else "0x" + l["data"][26:66]} for l in ev]
        print(f"factory {fname}: pools with WGNK {len(ev)}", flush=True)
    summary["factories"] = fact

    # 4) Таблица обменов v4
    with open(OUT / "t2_v4_swaps.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["block", "window", "tx_hash", "log_index", "pool_id", "pair", "swapper_wgnk", "swapper_other_raw", "other_token", "in_model_raw_dataset"])
        for l in sorted(raw["v4_swap"], key=lambda l: (int(l["blockNumber"], 16), int(l["logIndex"], 16))):
            p = pools[l["topics"][1]]
            d = l["data"][2:]
            a0, a1 = s256(d[0:64]), s256(d[64:128])
            wg, ot, other = (a0, a1, p["currency1"]) if p["currency0"] == WGNK else (a1, a0, p["currency0"])
            sym = (v4x["tokens"].get(other) or {}).get("symbol", other)
            b = int(l["blockNumber"], 16)
            w.writerow([b, win(b), l["transactionHash"], int(l["logIndex"], 16), l["topics"][1], f"WGNK/{sym}", f"{wg / 1e9:.9f}", ot, sym,
                        "yes" if l["transactionHash"] in raw_txs else "NO"])

    # 5) Недостающие транзакции целиком
    miss_full = {}
    for b, h in sorted(missing):
        tx = rpc("eth_getTransactionByHash", [h])
        rc = rpc("eth_getTransactionReceipt", [h])
        blk = rpc("eth_getBlockByNumber", [hex(b), False])
        miss_full[h] = {"tx": tx, "receipt": rc, "block": {"number": b, "timestamp": int(blk["timestamp"], 16), "miner": blk["miner"]}}
    summary["missing_txs_all_kinds"] = [{"block": b, "window": win(b), "tx": h} for b, h in sorted(missing)]
    with gzip.open(OUT / "t2_missing_txs.json.gz", "wt") as f:
        json.dump(miss_full, f)
    with gzip.open(OUT / "t2_pool_events_raw.json.gz", "wt") as f:
        json.dump(raw, f)
    (OUT / "t2_pool_events_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print("missing txs (all kinds):", len(missing))


if __name__ == "__main__":
    main()
