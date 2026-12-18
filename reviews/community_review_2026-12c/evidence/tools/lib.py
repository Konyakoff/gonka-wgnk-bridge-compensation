"""Общие функции сбора данных для анализа контрактов. Ключи берутся из окружения, в вывод и файлы не попадают."""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(os.environ.get("ANALYSIS_ROOT", "/a"))            # contracts_analysis (монтируется в контейнер как /a)
REPO = Path(os.environ.get("PACKAGE_ROOT", "/repo"))           # 02_work_v0.3, только чтение
RAW = ROOT / "01_raw"
SNAP = 26_443_612                                              # блок снимка
FREEZE = 26_475_449                                            # заморозка данных
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
TRANSFER = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
_AK = os.environ.get("ALCHEMY_API_KEY", "")
_EK = os.environ.get("ETHERSCAN_API_KEY", "")
ALCHEMY = {"eth": "eth-mainnet", "arb": "arb-mainnet", "sol": "solana-mainnet", "hyper": "hyperliquid-mainnet"}
PUBLIC = {"eth": "https://ethereum-rpc.publicnode.com", "eth_hist": "https://rpc.mevblocker.io", "arb": "https://arbitrum.gateway.tenderly.co",
          "sol": "https://api.mainnet-beta.solana.com", "hyper": "https://rpc.hyperliquid.xyz/evm"}


def _clean(s: str) -> str:
    for k in (_AK, _EK):
        if k:
            s = s.replace(k, "***")
    return s


def _post(url: str, payload, timeout=90):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", "User-Agent": "research-client"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def rpc(net: str, method: str, params: list, source: str = "alchemy", soft: bool = False):
    """JSON-RPC. source: alchemy | public | public_hist. soft=True — ошибка узла (revert и т.п.) возвращается как {'error': ...}, без повторов."""
    url = f"https://{ALCHEMY[net]}.g.alchemy.com/v2/{_AK}" if source == "alchemy" else PUBLIC["eth_hist" if (source == "public_hist" and net == "eth") else net]
    err = None
    for i in range(6):
        try:
            r = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            if "error" in r:
                if soft:
                    return {"error": _clean(str(r["error"]))[:300]}
                raise RuntimeError(_clean(str(r["error"]))[:200])
            return r["result"]
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}"
            time.sleep(2 + 3 * i)
        except Exception as e:                                                   # noqa: BLE001
            err = _clean(str(e))[:200]
            if soft and "error" in err.lower() and "HTTP" not in err:
                return {"error": err}
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"{net} {method} failed: {err}")


def etherscan(chainid: int, **q) -> dict:
    qs = "&".join(f"{k}={v}" for k, v in q.items())
    url = f"https://api.etherscan.io/v2/api?chainid={chainid}&{qs}&apikey={_EK}"
    err = None
    for i in range(6):
        try:
            time.sleep(0.45)                                                     # общий лимит с работающим приложением: не больше ~2 запросов в секунду
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=60))
            if isinstance(r.get("result"), str) and "rate limit" in r["result"].lower():
                raise RuntimeError("rate limit")
            return r
        except Exception as e:                                                   # noqa: BLE001
            err = _clean(str(e))[:160]
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"etherscan failed: {err}")


def keccak(data: bytes) -> bytes:
    from Crypto.Hash import keccak as _k                                         # pycryptodome есть в образе приложения
    return _k.new(digest_bits=256, data=data).digest()


def sel(sig: str) -> str:
    return "0x" + keccak(sig.encode())[:4].hex()


def call(net: str, to: str, data: str, block="latest", frm: str | None = None, source="alchemy"):
    """eth_call; None, если вызов отклонён (revert / нет функции)."""
    tx = {"to": to, "data": data}
    if frm:
        tx["from"] = frm
    r = rpc(net, "eth_call", [tx, block if isinstance(block, str) else hex(block)], source=source, soft=True)
    return None if isinstance(r, dict) else r


def addr_of(word: str | None) -> str | None:
    if not word or len(word) != 66 or int(word, 16) == 0 or int(word, 16) >> 160:
        return None
    return "0x" + word[-40:]


def pad(a: str) -> str:
    return a[2:].lower().rjust(64, "0")


def save(rel: str, obj) -> Path:
    p = RAW / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True))
    return p


def load(rel: str):
    p = RAW / rel
    return json.loads(p.read_text()) if p.exists() else None


def sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]
