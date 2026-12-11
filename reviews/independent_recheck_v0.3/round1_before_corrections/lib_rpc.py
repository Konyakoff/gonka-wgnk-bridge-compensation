"""Мини-клиент JSON-RPC (только стандартная библиотека) с файловым кэшем.

Каждый сетевой ответ, на который опирается проверка, сохраняется в net_cache/, чтобы результат воспроизводился без сети.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / "net_cache"
CACHE.mkdir(exist_ok=True)
LOGS_RPC = ["https://rpc.mevblocker.io"]
STATE_RPC = ["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://rpc.mevblocker.io"]
UA = {"User-Agent": "curl/8", "Content-Type": "application/json"}


def _post(url: str, payload) -> dict | list:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def rpc(method: str, params: list, urls=None, cache: bool = True, tries: int = 8):
    key = hashlib.sha256(json.dumps([method, params], sort_keys=True).encode()).hexdigest()[:24]
    f = CACHE / f"{method}_{key}.json"
    if cache and f.exists():
        return json.loads(f.read_text())["result"]
    urls = urls or (LOGS_RPC if method == "eth_getLogs" else STATE_RPC)
    err = None
    for i in range(tries):
        url = urls[i % len(urls)]
        try:
            d = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if isinstance(d, dict) and "result" in d and d["result"] is not None:
                if cache:
                    f.write_text(json.dumps({"method": method, "params": params, "url": url, "result": d["result"]}))
                time.sleep(0.15)
                return d["result"]
            err = d
        except Exception as e:  # noqa: BLE001
            err = repr(e)
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"rpc failed {method} {str(params)[:200]}: {str(err)[:300]}")


def get_logs(address, topics: list, frm: int, to: int, step: int = 5000) -> list[dict]:
    """eth_getLogs кусками; если ответ упирается в предел 10 000 — диапазон делится пополам."""
    out = []
    a = frm
    while a <= to:
        b = min(to, a + step - 1)
        flt = {"fromBlock": hex(a), "toBlock": hex(b), "topics": topics}
        if address:
            flt["address"] = address
        try:
            res = rpc("eth_getLogs", [flt])
        except RuntimeError:
            if step <= 50:
                raise
            step //= 2
            continue
        if len(res) >= 10000:
            step = max(1, step // 2)
            continue
        out += res
        a = b + 1
    return out


def receipt(h: str) -> dict:
    return rpc("eth_getTransactionReceipt", [h])


def tx(h: str) -> dict:
    return rpc("eth_getTransactionByHash", [h])


def call(to: str, data: str, block="latest") -> str:
    return rpc("eth_call", [{"to": to, "data": data}, block if isinstance(block, str) else hex(block)])


def block(n: int) -> dict:
    return rpc("eth_getBlockByNumber", [hex(n), False])


def h2i(x) -> int:
    return int(x, 16) if isinstance(x, str) else int(x)


def addr(topic: str) -> str:
    return "0x" + topic[-40:].lower()
