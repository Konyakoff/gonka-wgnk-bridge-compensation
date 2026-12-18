#!/usr/bin/env python3
"""Extend the raw data from the block of the first data collection to the end of window B.

    ETH_RPC=<archive node> python tools/collect_window_b_end.py --check-first-collection   # self-test, writes nothing
    ETH_RPC=<archive node> [ETHERSCAN_API_KEY=…] python tools/collect_window_b_end.py     # extend the data set

Why (v0.4, C-31). Up to v0.3 window B ended where the data had been frozen: block 26,475,449 (23 Nov 2026 04:30:00 UTC,
the first data collection). Since v0.4 window B ends at the first publication of the rules: block 26,476,573
(23 Nov 2026 08:15:11 UTC, hash 0x773d54b9…e026a2) — the last block not later than the moment the first version of this
repository appeared on GitHub. The data set must therefore reach 1,124 blocks further.

What is read, for the blocks 26,475,450 … 26,476,573 (logs are read from two nodes and must be identical):
  WGNK `Transfer` logs                      → data/raw/eth/wgnk_transfers.parquet (rows appended; same columns);
  every log of the two Uniswap v3 pools     → `Swap`: data/raw/db/swaps.parquet (rows appended; the columns the database
                                              table had, derived from the log and the transaction as described in
                                              `swap_row`); `Mint`/`Burn`/`Collect` would have to go to lp_events.parquet —
                                              the script stops if there is one (there is none in these blocks);
  PoolManager `Initialize` with WGNK,       → must be none: a new pool or a liquidity operation of a Uniswap v4 pool with
  `ModifyLiquidity`, pool-factory events      WGNK would need v4_extra.json / v4_modify.parquet rows; the script stops if
                                              there is one. (`Swap`/`Donate` of the v4 pools: tools/collect_v4_swaps.py.)
  transaction + receipt of every new hash   → post_txs.json.gz, post_receipts.json.gz (appended at the end), block_ts.json.gz;
  Chainlink ETH/USD at the 25-block bucket  → eth_usd.json.gz (new buckets only).
The state "at T2" is read again at block 26,476,573 (archive `eth_call`), replacing the values read at block 26,475,449:
  lp_extra.json.gz   owners of the position NFTs, slot0 and WGNK/USDT balances of the pools            (tag `end`);
  v4_extra.json.gz   slot0 of every Uniswap v4 pool with WGNK, owners of the v4 position NFTs         (tag `end`);
  lp_fees.json.gz    liquidity, tokens owed and uncollected fees of every position; pool fee growth  (tag `end`);
  balances_end.json.gz  USDT and USDC of every address that held WGNK before the attack or moved it after;
  forensics.json.gz  `reserves[<block>]`: USDT and USDC of the bridge contract and the WGNK total supply (new key).
meta.json gets the new last block (`s_end_block`, `s_end_time`) and keeps the block of the first collection
(`first_collection_block`, `freeze_ts`). With an Etherscan key the money history of the addresses of new plain WGNK
transfers is added to otc_history.json.gz (same fields as the first collection; used only by the self-audit).
Not touched: everything read "now" at the first collection (return.json — in particular `eth_usd_now`, the ETH price
the protocol top-up is valued at: a valuation parameter, not the boundary), the Gonka side, the state before the attack
and at the warning.

`--check-first-collection` proves the reading method: it reads the same state at block 26,475,449 and compares it with
what the data set holds (every value of lp_extra / v4_extra / lp_fees / forensics, and every tenth address of
balances_end). It must report 0 differences before the data is extended.

Afterwards run, in this order: tools/collect_v4_swaps.py (reference list of v4 events up to the new block),
tools/collect_internal.py (internal ETH transfers of the new transactions), tools/collect_block_miners.py (fee
recipients of the new blocks). Read-only on chain. The node address may carry a key: it is never printed or stored.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eip55 import keccak256  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "raw"
ETH = RAW / "eth"
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
USDT = "0xdac17f958d2ee523a2206206994597c13d831ec7"
USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
DAI = "0x6b175474e89094c44da98b954eedeac495271d0f"
MONEY = (USDT, USDC, WETH, DAI)
ZERO = "0x0000000000000000000000000000000000000000"
POOL_MANAGER = "0x000000000004444c5dc75cb358380d2e3de08a90"
NPM_V3 = "0xc36442b4a4522e871399cd717abdd847ab11fe88"
POSM_V4 = "0xbd216513d74c8cf14cf4747e6aaa6420ff64ee9e"
STATE_VIEW_V4 = "0x7ffe42c4a5deea5b0fec41c94c136cf115597227"
CHAINLINK_ETH_USD = "0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419"
POOL_FACTORY = "0x5336ede8f971339f6c0e304c66ba16f1296a2fbe"
POOL_OF_FEE = {3000: "0x203ee836d417cf944133bbdd2c62b4bc7388c55d", 10000: "0xdbc0edbced03c87a7f287f9949e01c012511f117"}
KEY_BLOCK, SNAP_BLOCK = 26_443_607, 26_443_612
FIRST_COLLECTION_BLOCK = 26_475_449                       # the data freeze of 23 Nov 2026 04:30:00 UTC
END_BLOCK, END_TS = 26_476_573, 1_795_421_711             # end of window B: 23 Nov 2026 08:15:11 UTC
END_HASH = "0x773d54b9ded9edeb548ada2abcab32847166df74f86f480b8d2bfb8b3ee026a2"
T = {"transfer": "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
     "v3_swap": "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67",
     "v3_mint": "0x7a53080ba414158be7ec69b987b5fb7d07dee101fe85488f0853ae16239d0bde",
     "v3_burn": "0x0c396cd989a39f4459b5fa1aed6a9a8dcdbc45908acfd67e028cd568da98982c",
     "v3_collect": "0x70935338e69775456a85ddef226c395fb668b63fa0115f5f20610b388e6ca9c0",
     "v4_init": "0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438",
     "v4_swap": "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f",
     "v4_modify": "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec",
     "v4_donate": "0x29ef05caaff9404b7cb6d1c0e9bbae9eaa7ab2541feba1a9c4248594c08156cb",
     "pool_created": "0x8494fe594cd5087021d4b11758a2bbc7be28a430e94f2b268d668e5991ed3b8a"}
RPC_MAIN = os.environ.get("ETH_RPC", "https://rpc.mevblocker.io")         # must serve historic state (archive)
RPC_SECOND = os.environ.get("ETH_RPC_SECOND", "https://rpc.mevblocker.io")  # an independent node for the logs
M256 = 1 << 256
CALLS = {"n": 0}


# ── network ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def _post(url: str, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", "User-Agent": "research-client"})
    return json.loads(urllib.request.urlopen(req, timeout=90).read())


def rpc(method: str, params: list, url: str = RPC_MAIN):
    err = None
    for attempt in range(6):
        try:
            r = _post(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
            CALLS["n"] += 1
            if "error" not in r:
                return r["result"]
            err = "node error " + str((r["error"] or {}).get("code"))
        except Exception as e:  # noqa: BLE001 — the address of the node may carry a key: only the type of the error is kept
            err = type(e).__name__
        time.sleep(2 + 3 * attempt)
    raise SystemExit(f"RPC failed: {method}: {err}")


def calls(items: list, block: int) -> list:
    """eth_call for a list of (to, data) at one block, in JSON-RPC batches. A reverted call gives None (a position NFT that
    does not exist at the block); any other error of the node is asked again and stops the script if it stays."""
    out = []
    for i in range(0, len(items), 40):
        part = items[i:i + 40]
        body = [{"jsonrpc": "2.0", "id": k, "method": "eth_call", "params": [{"to": to, "data": data}, hex(block)]} for k, (to, data) in enumerate(part)]
        for attempt in range(6):
            try:
                res = _post(RPC_MAIN, body)
                if isinstance(res, list) and len(res) == len(part) and not any((x.get("error") or {}).get("code") in (429, -32005) for x in res):
                    break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(2 + 3 * attempt)
        else:
            raise SystemExit("RPC failed: eth_call batch")
        CALLS["n"] += len(part)
        by = {x["id"]: x for x in res}
        for k, (to, data) in enumerate(part):
            x = by[k]
            for attempt in range(4):
                if "error" not in x or "revert" in str((x["error"] or {}).get("message", "")).lower():
                    break
                time.sleep(2 + 2 * attempt)
                x = _post(RPC_MAIN, {"jsonrpc": "2.0", "id": k, "method": "eth_call", "params": [{"to": to, "data": data}, hex(block)]})
                CALLS["n"] += 1
            else:
                raise SystemExit(f"eth_call keeps failing with a node error (code {(x['error'] or {}).get('code')})")
            out.append(x.get("result") if "error" not in x else None)
        time.sleep(0.15)
    return out


def get_logs(flt: dict, lo: int, hi: int, url: str) -> list:
    out, b, step = [], lo, 2000
    while b <= hi:
        e = min(b + step - 1, hi)
        try:
            r = _post(url, {"jsonrpc": "2.0", "id": 1, "method": "eth_getLogs", "params": [{**flt, "fromBlock": hex(b), "toBlock": hex(e)}]})
            CALLS["n"] += 1
        except Exception:  # noqa: BLE001
            r = {"error": {}}
        if r.get("result") is not None:
            out += r["result"]
            b = e + 1
        elif step > 10:
            step //= 4
        else:
            raise SystemExit(f"eth_getLogs keeps failing at block {b}")
        time.sleep(0.2)
    return sorted(out, key=lambda l: (int(l["blockNumber"], 16), int(l["logIndex"], 16)))


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ── files ────────────────────────────────────────────────────────────────────────────────────────────────────────────

def jz(path: Path):
    return json.loads(gzip.decompress(path.read_bytes()))


def wz(path: Path, obj) -> None:
    """Rewrite a *.json.gz in the form it already has (indented or compact), reproducibly (no time stamp in the archive)."""
    indented = gzip.decompress(path.read_bytes())[:2] == b"{\n"
    raw = json.dumps(obj, ensure_ascii=False, indent=1) if indented else json.dumps(obj, separators=(",", ":"))
    with open(path, "wb") as f:
        with gzip.GzipFile(filename=path.name[:-3], fileobj=f, mode="wb", mtime=0) as g:
            g.write(raw.encode())


def append_rows(path: Path, rows: list[dict]) -> None:
    """Append rows to a parquet table keeping its schema (column types of the first collection) and its metadata."""
    old = pq.read_table(path)
    new = pa.Table.from_pylist(rows, schema=old.schema.remove_metadata())
    pq.write_table(pa.concat_tables([old.replace_schema_metadata(None), new]).replace_schema_metadata(old.schema.metadata), path)


# ── encoding helpers ─────────────────────────────────────────────────────────────────────────────────────────────────

def sel(sig: str) -> str:
    return "0x" + keccak256(sig.encode())[:4].hex()


def w(r: str | None, i: int) -> int:
    return int(r[2 + 64 * i: 66 + 64 * i], 16) if r and len(r) >= 66 + 64 * i else 0


def s256(v: int) -> int:
    v &= M256 - 1
    return v - M256 if v >= 1 << 255 else v


def pad(a: str) -> str:
    return a[2:].lower().rjust(64, "0")


def i24(t: int) -> str:
    return hex(t % M256)[2:].rjust(64, "0")


def fg_inside(fg: int, lo_out: int, up_out: int, tick: int, tl: int, tu: int) -> int:
    below = lo_out if tick >= tl else (fg - lo_out) % M256
    above = up_out if tick < tu else (fg - up_out) % M256
    return (fg - below - above) % M256


def slot0_of(r: str | None) -> dict:
    return {"sqrt_price_x96": str(int(r[2:66], 16)) if r and len(r) > 66 else None, "tick": s256(int(r[66:130], 16)) if r and len(r) > 130 else None}


def owner_of(r: str | None) -> str | None:
    return ("0x" + r[-40:]) if r and len(r) >= 42 else None


# ── the state at a block (the same readings as the first collection made for the tag `end`) ────────────────────────────

def t2_state(block: int, balances_every: int = 1) -> dict:
    lpx, v4x, fees = jz(ETH / "lp_extra.json.gz"), jz(ETH / "v4_extra.json.gz"), jz(ETH / "lp_fees.json.gz")
    pools = pd.read_parquet(RAW / "db" / "pools.parquet")
    lp = pd.read_parquet(RAW / "db" / "lp_events.parquet")
    mods = pd.read_parquet(ETH / "v4_modify.parquet")
    out: dict = {"block": block}

    # lp_extra: owners of position NFTs (v3: NonfungiblePositionManager, v4: PositionManager), slot0 and balances of the pools
    keys = list(lpx["owners"])
    res = calls([(NPM_V3 if k.startswith("v3:") else POSM_V4, "0x6352211e" + hex(int(k.split(":")[1]))[2:].rjust(64, "0")) for k in keys], block)
    out["lpx_owners"] = {k: owner_of(r) for k, r in zip(keys, res)}
    prow = [(p["pool_id"], p["version"]) for _, p in pools.iterrows()]
    res = calls([(pid, "0x3850c7bd") if ver == "v3" else (STATE_VIEW_V4, "0xc815641c" + pid[2:]) for pid, ver in prow], block)
    out["lpx_slot0"] = {pid: slot0_of(r) for (pid, _), r in zip(prow, res)}
    holders = list(dict.fromkeys(pid if ver == "v3" else POOL_MANAGER for pid, ver in prow))
    res = calls([(tok, "0x70a08231" + pad(h)) for h in holders for tok in (WGNK, USDT)], block)
    out["lpx_pool_balances"] = {h: {WGNK: int(res[2 * i], 16) if res[2 * i] else None, USDT: int(res[2 * i + 1], 16) if res[2 * i + 1] else None} for i, h in enumerate(holders)}

    # v4_extra: slot0 of every pool with WGNK, owners of the v4 position NFTs
    v4pools = [p["pool_id"] for p in v4x["pools"] if int(p["block"]) <= block]
    res = calls([(STATE_VIEW_V4, "0xc815641c" + pid[2:]) for pid in v4pools], block)
    out["v4x_slot0"] = {pid: slot0_of(r) for pid, r in zip(v4pools, res)}
    keys = list(v4x["owners"])
    res = calls([(POSM_V4, "0x6352211e" + hex(int(k.split(":")[1]))[2:].rjust(64, "0")) for k in keys], block)
    out["v4x_owners"] = {k: owner_of(r) for k, r in zip(keys, res)}

    # lp_fees: liquidity, tokens owed and uncollected fees of every position
    lp3 = lp[lp["pool_version"] == "v3"].copy()
    lp3["owner"] = lp3["owner"].str.lower()
    nft_ids = sorted({int(e["token_id"]) for e in lpx["npm_events"]})
    own = sorted({(r.pool_id.lower(), r.owner, int(r.tick_lower), int(r.tick_upper)) for r in lp3.itertuples() if r.owner != NPM_V3})
    v4pos = sorted({(r.pool_id, r.sender, int(r.tick_lower), int(r.tick_upper), r.salt) for r in mods.itertuples()}) if len(mods) else []
    v3pools = sorted({p for p, *_ in own} | {p.lower() for p in lp3["pool_id"].unique()})
    res = calls([(p, d) for p in v3pools for d in ("0x3850c7bd", sel("feeGrowthGlobal0X128()"), sel("feeGrowthGlobal1X128()"))], block)
    pg = {p: {"tick": s256(w(res[3 * i], 1)), "fg0": w(res[3 * i + 1], 0), "fg1": w(res[3 * i + 2], 0)} for i, p in enumerate(v3pools)}
    out["fees_pools"] = {p: {k: str(v) for k, v in x.items()} for p, x in pg.items()}
    res = calls([(NPM_V3, sel("positions(uint256)") + hex(i)[2:].rjust(64, "0")) for i in nft_ids], block)
    nft = {}
    for i, r in zip(nft_ids, res):
        if not r or len(r) < 2 + 64 * 12:
            continue                                                   # the NFT does not exist at this block (not minted yet or burned)
        nft[i] = {"token0": "0x" + r[2 + 64 * 2: 2 + 64 * 3][-40:], "fee": w(r, 4), "tl": s256(w(r, 5)), "tu": s256(w(r, 6)), "liq": w(r, 7),
                  "last0": w(r, 8), "last1": w(r, 9), "owed0": w(r, 10), "owed1": w(r, 11)}
    ticks = {(p, t) for p, _, tl, tu in own for t in (tl, tu)}
    ticks |= {(POOL_OF_FEE[x["fee"]], t) for x in nft.values() if x["fee"] in POOL_OF_FEE and x["token0"] == WGNK for t in (x["tl"], x["tu"])}
    ticks = sorted(ticks)
    res = calls([(p, sel("ticks(int24)") + i24(t)) for p, t in ticks], block)
    tk = {pt: (w(r, 2), w(r, 3)) for pt, r in zip(ticks, res)}
    pkeys = ["0x" + keccak256(bytes.fromhex(o[2:]) + (tl % (1 << 24)).to_bytes(3, "big") + (tu % (1 << 24)).to_bytes(3, "big")).hex() for _, o, tl, tu in own]
    res = calls([(p, sel("positions(bytes32)") + k[2:]) for (p, *_), k in zip(own, pkeys)], block)
    out["fees_v3own"] = {}
    for (p, o, tl, tu), r in zip(own, res):
        liq, last0, last1, owed0, owed1 = (w(r, i) for i in range(5))
        g = pg[p]
        in0 = fg_inside(g["fg0"], tk[(p, tl)][0], tk[(p, tu)][0], g["tick"], tl, tu)
        in1 = fg_inside(g["fg1"], tk[(p, tl)][1], tk[(p, tu)][1], g["tick"], tl, tu)
        f0, f1 = liq * ((in0 - last0) % M256) >> 128, liq * ((in1 - last1) % M256) >> 128
        out["fees_v3own"][f"own:{p}:{o}:{tl}:{tu}"] = {"liq": str(liq), "extra0": str(owed0 + f0), "extra1": str(owed1 + f1)}
    out["fees_v3nft"] = {}
    for i, x in nft.items():
        p = POOL_OF_FEE.get(x["fee"])
        if not p or x["token0"] != WGNK or (p, x["tl"]) not in tk:
            continue
        g = pg[p]
        in0 = fg_inside(g["fg0"], tk[(p, x["tl"])][0], tk[(p, x["tu"])][0], g["tick"], x["tl"], x["tu"])
        in1 = fg_inside(g["fg1"], tk[(p, x["tl"])][1], tk[(p, x["tu"])][1], g["tick"], x["tl"], x["tu"])
        f0, f1 = x["liq"] * ((in0 - x["last0"]) % M256) >> 128, x["liq"] * ((in1 - x["last1"]) % M256) >> 128
        out["fees_v3nft"][f"v3:{i}"] = {"liq": str(x["liq"]), "extra0": str(x["owed0"] + f0), "extra1": str(x["owed1"] + f1), "pool": p}
    c_in, c_pos = [], []
    for pool, sender, tl, tu, salt in v4pos:
        pid = "0x" + keccak256(bytes.fromhex(sender[2:]) + (tl % (1 << 24)).to_bytes(3, "big") + (tu % (1 << 24)).to_bytes(3, "big") + bytes.fromhex(salt[2:])).hex()
        c_in.append((STATE_VIEW_V4, sel("getFeeGrowthInside(bytes32,int24,int24)") + pool[2:] + i24(tl) + i24(tu)))
        c_pos.append((STATE_VIEW_V4, sel("getPositionInfo(bytes32,bytes32)") + pool[2:] + pid[2:]))
    rin, rpo = calls(c_in, block), calls(c_pos, block)
    out["fees_v4"] = {}
    for (pool, sender, tl, tu, salt), ri, rp in zip(v4pos, rin, rpo):
        liq, last0, last1 = w(rp, 0), w(rp, 1), w(rp, 2)
        f0, f1 = liq * ((w(ri, 0) - last0) % M256) >> 128, liq * ((w(ri, 1) - last1) % M256) >> 128
        key = f"v4:{int(salt, 16)}" if sender == POSM_V4 else f"v4own:{pool}:{sender}:{tl}:{tu}:{salt}"
        out["fees_v4"][f"{pool}|{key}"] = {"liq": str(liq), "extra0": str(f0), "extra1": str(f1)}

    # balances_end: USDT and USDC of every address that held WGNK before the attack or moved it after
    tr = pd.read_parquet(ETH / "wgnk_transfers.parquet")
    pre, post = tr[tr["block_number"] <= SNAP_BLOCK], tr[tr["block_number"] >= KEY_BLOCK]
    addrs = sorted((set(pre["to_addr"]) | set(pre["from_addr"]) | set(post["to_addr"]) | set(post["from_addr"])) - {ZERO})
    out["addresses"] = addrs
    pick = addrs[::balances_every]
    bal = {a: {} for a in pick}
    for tok, name in ((USDT, "usdt"), (USDC, "usdc")):
        for a, r in zip(pick, calls([(tok, "0x70a08231" + pad(a)) for a in pick], block)):
            bal[a][name] = int(r, 16) / 10 ** 6 if r and r != "0x" else None
    out["balances"] = bal

    # forensics: what the bridge contract holds and the WGNK total supply
    r = calls([(USDT, "0x70a08231" + pad(WGNK)), (USDC, "0x70a08231" + pad(WGNK)), (WGNK, "0x18160ddd")], block)
    out["reserves"] = {"usdt": int(r[0], 16) / 1e6, "usdc": int(r[1], 16) / 1e6, "wgnk_supply": int(r[2], 16) / 1e9}
    return out


def stored_state() -> dict:
    """The values of the tag `end` the data set holds, in the layout of t2_state()."""
    lpx, v4x, fees = jz(ETH / "lp_extra.json.gz"), jz(ETH / "v4_extra.json.gz"), jz(ETH / "lp_fees.json.gz")
    blk = json.loads((RAW / "meta.json").read_text())["s_end_block"]
    pick = lambda d: {k: v["end"] for k, v in d.items() if "end" in v}
    return {"block": blk, "lpx_owners": pick(lpx["owners"]), "lpx_slot0": pick(lpx["slot0"]), "lpx_pool_balances": pick(lpx["pool_balances"]),
            "v4x_slot0": pick(v4x["slot0"]), "v4x_owners": pick(v4x["owners"]), "fees_pools": fees["pools"]["end"], "fees_v3own": pick(fees["v3own"]),
            "fees_v3nft": pick(fees["v3nft"]), "fees_v4": pick(fees["v4"]), "balances": jz(ETH / "balances_end.json.gz"),
            "reserves": jz(ETH / "forensics.json.gz")["reserves"].get(str(blk))}


def diff_state(got: dict, have: dict) -> tuple[int, list[str]]:
    n, bad = 0, []
    for part in ("lpx_owners", "lpx_slot0", "lpx_pool_balances", "v4x_slot0", "v4x_owners", "fees_pools", "fees_v3own", "fees_v3nft", "fees_v4", "balances"):
        a, b = got[part], have[part]
        keys = set(a) if part == "balances" else set(a) | set(b)                 # balances may be read for a sample of the addresses
        for k in sorted(keys):
            n += 1
            if json.dumps(a.get(k), sort_keys=True) != json.dumps(b.get(k), sort_keys=True):
                bad.append(f"{part}[{k}]: chain {json.dumps(a.get(k))[:90]} / data {json.dumps(b.get(k))[:90]}")
    n += 1
    if got["reserves"] != have["reserves"]:
        bad.append(f"reserves: chain {got['reserves']} / data {have['reserves']}")
    return n, bad


# ── new rows ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def swap_row(lg: dict, tx: dict, ts: int, labels: dict) -> dict:
    """A Uniswap v3 `Swap` log as a row of swaps.parquet, the way the database table recorded it for the first collection:
    amounts are positive; `direction` is the side of the trader (`sell` — the pool received WGNK); `price_usdt` = USDT / WGNK
    rounded to 12 decimals; `usd_value` = the USDT amount; `origin_eoa` and `tx_to` are the sender and the target of the
    transaction; `router_label` is the label the table gave to the same `tx_to` in earlier rows (none if it never occurred)."""
    d = lg["data"][2:]
    a0, a1 = s256(int(d[0:64], 16)), s256(int(d[64:128], 16))                    # token0 = WGNK (9 decimals), token1 = USDT (6)
    wg, us = Decimal(abs(a0)) / Decimal(10 ** 9), Decimal(abs(a1)) / Decimal(10 ** 6)
    to = (tx["to"] or "").lower()
    return {"pool_id": lg["address"].lower(), "pool_version": "v3", "block_number": int(lg["blockNumber"], 16),
            "block_time": dt.datetime.fromtimestamp(ts, dt.timezone.utc), "tx_hash": lg["transactionHash"].lower(), "log_index": int(lg["logIndex"], 16),
            "tx_index": int(lg["transactionIndex"], 16), "sender": "0x" + lg["topics"][1][-40:], "recipient": "0x" + lg["topics"][2][-40:],
            "origin_eoa": tx["from"].lower(), "tx_to": to, "router_label": labels.get(to), "amount_wgnk": wg, "amount_usdt": us,
            "direction": "sell" if a0 > 0 else "buy", "price_usdt": (us / wg).quantize(Decimal("1e-12")) if wg else None, "usd_value": us,
            "sqrt_price_x96": str(int(d[128:192], 16)), "tick": s256(int(d[256:320], 16)), "tx_status": 1}


def account_history(addr: str, start: int, end: int, key: str) -> dict:
    """Money history of one address in the form of otc_history.json (Etherscan account lists, as at the first collection)."""
    rec, keep = {}, ("blockNumber", "timeStamp", "hash", "from", "to", "value", "contractAddress", "isError", "methodId")
    for action in ("txlist", "txlistinternal", "tokentx"):
        q = urllib.parse.urlencode({"chainid": 1, "module": "account", "action": action, "address": addr, "startblock": start, "endblock": end,
                                    "page": 1, "offset": 3000, "sort": "asc", "apikey": key})
        for attempt in range(6):
            r = json.loads(urllib.request.urlopen(f"https://api.etherscan.io/v2/api?{q}", timeout=60).read())
            if isinstance(r.get("result"), list):
                break
            time.sleep(1.5 + attempt)
        else:
            raise SystemExit(f"Etherscan did not answer for {action}")
        rows = r["result"]
        if len(rows) >= 3000:
            raise SystemExit(f"{addr}: the {action} history does not fit one page")
        if action == "tokentx":
            rows = [x for x in rows if (x.get("contractAddress") or "").lower() in MONEY]
        rec[action] = [{k: x.get(k) for k in keep if x.get(k) is not None} for x in rows]
        time.sleep(0.4)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-first-collection", action="store_true", help="read the state at the block the data set ends at and compare; write nothing")
    args = ap.parse_args()
    meta_p = RAW / "meta.json"
    meta = json.loads(meta_p.read_text())

    if args.check_first_collection:
        blk = int(meta["s_end_block"])
        got = t2_state(blk, balances_every=10)
        n, bad = diff_state(got, stored_state())
        print(f"state at block {blk:,} read again: {n} values compared with the data set, {len(bad)} differences; node requests: {CALLS['n']}")
        for b in bad[:20]:
            print("  -", b)
        return 1 if bad else 0

    # 1. the boundary block, on two nodes
    for url in (RPC_MAIN, RPC_SECOND):
        h = rpc("eth_getBlockByNumber", [hex(END_BLOCK), False], url)
        if h["hash"] != END_HASH or int(h["timestamp"], 16) != END_TS:
            raise SystemExit("the boundary block differs from the recorded hash or time")
    lo = int(meta.get("first_collection_block") or meta["s_end_block"]) + 1
    if lo != FIRST_COLLECTION_BLOCK + 1:
        raise SystemExit(f"meta.json: unexpected block of the first collection {lo - 1}")
    print(f"boundary block {END_BLOCK:,}: hash and time confirmed on two nodes; reading blocks {lo:,} … {END_BLOCK:,}", flush=True)

    # 2. logs of the new blocks, from two nodes
    v4x = jz(ETH / "v4_extra.json.gz")
    ids = sorted(p["pool_id"] for p in v4x["pools"])
    w32 = "0x" + pad(WGNK)
    filters = {"wgnk_transfer": {"address": WGNK, "topics": [T["transfer"]]}, "v3_pools": {"address": list(POOL_OF_FEE.values())},
               "v4_pools": {"address": POOL_MANAGER, "topics": [[T["v4_swap"], T["v4_modify"], T["v4_donate"]], ids]},
               "v4_init_currency0": {"address": POOL_MANAGER, "topics": [T["v4_init"], None, w32]},
               "v4_init_currency1": {"address": POOL_MANAGER, "topics": [T["v4_init"], None, None, w32]},
               "pool_factory": {"address": POOL_FACTORY, "topics": [T["pool_created"]]}}
    logs = {}
    for name, flt in filters.items():
        a, b = get_logs(flt, lo, END_BLOCK, RPC_MAIN), get_logs(flt, lo, END_BLOCK, RPC_SECOND)
        ka, kb = [(l["blockNumber"], l["transactionHash"], l["logIndex"], l["data"]) for l in a], [(l["blockNumber"], l["transactionHash"], l["logIndex"], l["data"]) for l in b]
        if ka != kb:
            raise SystemExit(f"{name}: the two nodes return different logs ({len(a)} / {len(b)})")
        logs[name] = a
        print(f"  {name}: {len(a)} logs, the same on both nodes", flush=True)
    tr_old = pd.read_parquet(ETH / "wgnk_transfers.parquet")
    gap = get_logs(filters["wgnk_transfer"], int(tr_old.loc[tr_old["block_number"] <= FIRST_COLLECTION_BLOCK, "block_number"].max()) + 1, FIRST_COLLECTION_BLOCK, RPC_MAIN)
    if gap:
        raise SystemExit(f"{len(gap)} WGNK transfers up to the first-collection block are missing from the data set")
    v3 = {k: [l for l in logs["v3_pools"] if l["topics"][0] == T[k]] for k in ("v3_swap", "v3_mint", "v3_burn", "v3_collect")}
    v4 = {k: [l for l in logs["v4_pools"] if l["topics"][0] == T[k]] for k in ("v4_swap", "v4_modify", "v4_donate")}
    created = [l for l in logs["pool_factory"] if WGNK[2:] in l["data"]]
    print(f"  Uniswap v3: Swap {len(v3['v3_swap'])}, Mint {len(v3['v3_mint'])}, Burn {len(v3['v3_burn'])}, Collect {len(v3['v3_collect'])}, other {len(logs['v3_pools']) - sum(map(len, v3.values()))}; "
          f"Uniswap v4: Swap {len(v4['v4_swap'])}, ModifyLiquidity {len(v4['v4_modify'])}, Donate {len(v4['v4_donate'])}, new pools {len(logs['v4_init_currency0']) + len(logs['v4_init_currency1'])}; "
          f"private pools with WGNK created: {len(created)}")
    if v3["v3_mint"] or v3["v3_burn"] or v3["v3_collect"] or v4["v4_modify"] or logs["v4_init_currency0"] or logs["v4_init_currency1"] or created:
        raise SystemExit("a liquidity operation or a new pool in the new blocks: lp_events.parquet / v4_modify.parquet / v4_extra.json need rows this script does not write")

    # 3. transactions, receipts, block times
    txs, rcs, bts = jz(ETH / "post_txs.json.gz"), jz(ETH / "post_receipts.json.gz"), jz(ETH / "block_ts.json.gz")
    hashes = list(dict.fromkeys(l["transactionHash"].lower() for l in logs["wgnk_transfer"] + v3["v3_swap"]))
    full = {}
    for h in hashes:
        t, r = rpc("eth_getTransactionByHash", [h]), rpc("eth_getTransactionReceipt", [h])
        full[h] = t
        b = int(t["blockNumber"], 16)
        if str(b) not in bts:
            bts[str(b)] = int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
        if h not in txs:
            txs[h] = {"from": t["from"].lower(), "to": (t["to"] or "").lower(), "value": t["value"], "blockNumber": t["blockNumber"],
                      "transactionIndex": t["transactionIndex"], "input": (t["input"] or "")[:10], "nonce": t["nonce"]}
        if h not in rcs:
            rcs[h] = {"status": r["status"], "from": r["from"].lower(), "to": (r["to"] or "").lower(), "gasUsed": r["gasUsed"], "effectiveGasPrice": r["effectiveGasPrice"],
                      "logs": [{"address": lg["address"].lower(), "topics": lg["topics"], "data": lg["data"], "logIndex": lg["logIndex"]} for lg in r["logs"]]}
        print(f"  transaction {h}: block {b:,}, status {r['status']}, {len(r['logs'])} logs", flush=True)

    # 4. rows of the tables
    have = set(zip(tr_old["tx_hash"], tr_old["log_index"]))
    tr_rows = [{"block_number": int(l["blockNumber"], 16), "time": bts[str(int(l["blockNumber"], 16))], "tx_hash": l["transactionHash"].lower(), "log_index": int(l["logIndex"], 16),
                "tx_index": int(l["transactionIndex"], 16), "from_addr": "0x" + l["topics"][1][-40:], "to_addr": "0x" + l["topics"][2][-40:],
                "value_raw": str(int(l["data"], 16)), "value_wgnk": int(l["data"], 16) / 1e9} for l in logs["wgnk_transfer"]]
    tr_rows = [r for r in tr_rows if (r["tx_hash"], r["log_index"]) not in have]
    sw_old = pd.read_parquet(RAW / "db" / "swaps.parquet")
    labels = {k: v for k, v in zip(sw_old["tx_to"], sw_old["router_label"]) if v is not None}
    have = set(zip(sw_old["tx_hash"], sw_old["log_index"]))
    sw_rows = [swap_row(l, full[l["transactionHash"].lower()], bts[str(int(l["blockNumber"], 16))], labels) for l in v3["v3_swap"]]
    sw_rows = [r for r in sw_rows if (r["tx_hash"], r["log_index"]) not in have]
    if any(rcs[r["tx_hash"]]["status"] != "0x1" for r in sw_rows):
        raise SystemExit("a swap log of a failed transaction")

    # 5. ETH/USD at the 25-block buckets of the new transactions
    px = jz(ETH / "eth_usd.json.gz")
    buckets = sorted({int(t["blockNumber"], 16) // 25 * 25 for t in full.values()} - {int(k) for k in px})
    for b in buckets:
        r = rpc("eth_call", [{"to": CHAINLINK_ETH_USD, "data": "0xfeaf968c"}, hex(b)])      # latestRoundData() at the bucket block
        px[str(b)] = int(r[2 + 64: 2 + 128], 16) / 1e8
        print(f"  ETH/USD at block {b:,}: {px[str(b)]}")

    # 6. write the appended data, then read the state at the new last block (the list of addresses includes the new transfers)
    if tr_rows:
        append_rows(ETH / "wgnk_transfers.parquet", tr_rows)
    if sw_rows:
        append_rows(RAW / "db" / "swaps.parquet", sw_rows)
    wz(ETH / "post_txs.json.gz", txs)
    wz(ETH / "post_receipts.json.gz", rcs)
    wz(ETH / "block_ts.json.gz", bts)
    wz(ETH / "eth_usd.json.gz", {k: px[k] for k in sorted(px, key=int)})
    print(f"appended: {len(tr_rows)} WGNK transfers, {len(sw_rows)} swaps, {len(hashes)} transactions; reading the state at block {END_BLOCK:,} …", flush=True)
    st = t2_state(END_BLOCK)
    read_at = now()
    lpx, fees = jz(ETH / "lp_extra.json.gz"), jz(ETH / "lp_fees.json.gz")
    old = stored_state()
    for part, target in (("lpx_owners", lpx["owners"]), ("lpx_slot0", lpx["slot0"]), ("lpx_pool_balances", lpx["pool_balances"]), ("v4x_slot0", v4x["slot0"]),
                         ("v4x_owners", v4x["owners"]), ("fees_v3own", fees["v3own"]), ("fees_v3nft", fees["v3nft"]), ("fees_v4", fees["v4"])):
        for k in target:
            if k in st[part]:
                target[k]["end"] = st[part][k]
            else:
                target[k].pop("end", None)                                        # no such position at this block
        extra = set(st[part]) - set(target)
        if extra:
            raise SystemExit(f"{part}: positions without a record in the data set: {sorted(extra)[:3]}")
    fees["pools"]["end"] = st["fees_pools"]
    wz(ETH / "lp_extra.json.gz", lpx)
    wz(ETH / "v4_extra.json.gz", v4x)
    wz(ETH / "lp_fees.json.gz", fees)
    wz(ETH / "balances_end.json.gz", st["balances"])
    fz = jz(ETH / "forensics.json.gz")
    fz["reserves"][str(END_BLOCK)] = st["reserves"]
    wz(ETH / "forensics.json.gz", fz)
    n, changed = diff_state(st, old)
    print(f"state at block {END_BLOCK:,}: {n} values read; {len(changed)} differ from the state at block {old['block']:,}:")
    for c in changed[:60]:
        print("  ~", c)

    # 7. money history of the addresses of new plain WGNK transfers (self-audit only)
    key = os.environ.get("ETHERSCAN_API_KEY")
    otc = jz(ETH / "otc_history.json.gz")
    plain = set()
    for h in hashes:
        if int(txs[h]["value"], 16) == 0 and all(lg["address"] == WGNK for lg in rcs[h]["logs"]):
            plain |= {a for r in tr_rows if r["tx_hash"] == h for a in (r["from_addr"], r["to_addr"])} - {ZERO}
    todo = sorted(plain - set(otc["history"]))
    if todo and key:
        until = END_BLOCK + 14_400                                               # two days after the boundary: the window the self-audit looks at
        for a in todo:
            otc["history"][a] = account_history(a, int(otc["start_block"]), until, key)
        otc.setdefault("added", []).append({"read_at_utc": read_at, "addresses": todo, "start_block": int(otc["start_block"]), "end_block": until,
                                            "why": "addresses of plain WGNK transfers in the blocks added for the end of window B"})
        wz(ETH / "otc_history.json.gz", otc)
        print(f"money history added for {len(todo)} addresses of plain WGNK transfers")
    elif todo:
        print(f"NOT added (no ETHERSCAN_API_KEY): money history of {len(todo)} addresses of plain WGNK transfers")

    # 8. meta.json: the new last block; the block of the first collection stays recorded
    meta.setdefault("first_collection_block", FIRST_COLLECTION_BLOCK)
    meta.setdefault("first_collection_time", meta["s_end_time"])
    meta.update({"s_end_block": END_BLOCK, "s_end_time": dt.datetime.fromtimestamp(END_TS, dt.timezone.utc).isoformat(), "window_b_end_ts": END_TS, "window_b_end_hash": END_HASH,
                 "window_b_extension": {"read_at_utc": read_at, "script": "tools/collect_window_b_end.py", "blocks": [lo, END_BLOCK],
                                        "wgnk_transfers_added": len(tr_rows), "swaps_added": len(sw_rows), "transactions_added": hashes,
                                        "eth_usd_buckets_added": buckets, "state_values_read": n, "state_values_changed": len(changed),
                                        "logs": "two nodes, identical: WGNK Transfer; all logs of the two Uniswap v3 pools; PoolManager Swap / ModifyLiquidity / Donate of "
                                                "the pools with WGNK and Initialize with WGNK; pool-factory events",
                                        "state": "archive eth_call at the last block: lp_extra, v4_extra, lp_fees (tag end), balances_end, forensics.reserves"}})
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"done; node requests: {CALLS['n']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
