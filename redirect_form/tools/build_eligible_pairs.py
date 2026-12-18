"""Build docs/data/payouts.json and docs/data/eligible_pairs.json from the package this folder is part of. Offline.

    python redirect_form/tools/build_eligible_pairs.py            (from the repository root; needs pandas + pyarrow)

payouts.json        every payee of the register and what it is owed under each option (exact decimal strings).
eligible_pairs.json for every payee ("address 1") the addresses it may name ("address 2"): address 1 ITSELF sent
                    at least 1 WGNK to address 2 by a direct transfer, in a block not later than the boundary block
                    of docs/config.json, over the whole history of the token.

"Direct transfer" = a transaction signed by address 1 (tx.from) that calls transfer(address 2, amount) on the WGNK
contract (tx.to) and logs Transfer(address 1 -> address 2). The package has the sender and the call only for
transactions after the start of the attack (data/raw/eth/post_txs.json.gz); for earlier ones it knows the sender
only where the transaction also holds a swap / liquidity / bridge event. Where the package cannot tell, the facts
come from redirect_form/tools/tx_facts.json (read from Ethereum by redirect_form/tools/fetch_tx_facts.py);
without them the pair is kept with "sender_checked": false. The robot re-reads the evidence transaction from the
chain in every case.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]            # the repository root
UNITS = {"wgnk_v2": ("wgnk_v2_units", 9), "gnk_native": ("gnk_native_ngonka", 9), "usdt": ("usdt_units", 6),
         "usdc": ("usdc_units", 6), "eth": ("eth_wei", 18)}
ASSETS = ("wgnk_v2", "gnk_native", "usdt", "usdc", "dai", "eth")
MONEY = ("usdt", "usdc", "dai", "eth")
SELECTOR_TRANSFER = "0xa9059cbb"


def units_to_str(units: str, decimals: int) -> str:
    n = int(units)
    whole, frac = divmod(n, 10 ** decimals)
    return f"{whole}.{frac:0{decimals}d}".rstrip("0").rstrip(".")


def gz(path: Path):
    with gzip.open(path) as f:
        return json.load(f)


def build_payouts(pkg: Path) -> dict:
    with open(pkg / "registers/register.csv", newline="") as f:
        register = list(csv.DictReader(f))
    payees = {r["payee_eth_address"]: {"kind": r["payee_address_kind"],
                                       **{o: dict.fromkeys(ASSETS, "0") for o in "123"}} for r in register}
    for r in register:                      # DAI has no column in the option lists (no DAI payout since v0.2)
        for o in "123":
            if float(r[f"option{o}_dai"]) != 0:
                payees[r["payee_eth_address"]][o]["dai"] = r[f"option{o}_dai"]
    for o in "123":
        with open(pkg / f"registers/option_{o}_payouts.csv", newline="") as f:
            for r in csv.DictReader(f):
                for asset, (col, dec) in UNITS.items():
                    payees[r["payee_eth_address"]][o][asset] = units_to_str(r[col], dec)
    return {"source": "registers/register.csv, registers/option_{1,2,3}_payouts.csv of the package",
            "note": "amounts are exact decimal strings cut from the integer base-unit columns; dai from register.csv",
            "assets": ASSETS, "payees": dict(sorted(payees.items()))}


def excluded_addresses(pkg: Path) -> dict[str, str]:
    """Addresses that can never be address 2, from the package's own lists (imported, not retyped)."""
    sys.path.insert(0, str(pkg / "code"))
    from gonka_research import exploit_const as C, exploit_model as M
    pools = pd.read_parquet(pkg / "data/raw/db/pools.parquet")
    out = {}
    for name, addrs in (
            ("zero address", [C.ZERO]), ("WGNK / bridge contract", [C.WGNK]), ("attacker", C.HACKER_ETH),
            ("INFRA", M.INFRA), ("INFRA_HOLDERS", M.INFRA_HOLDERS), ("ENTRY_POINTS", M.ENTRY_POINTS),
            ("ROUTE_HOPS", M.ROUTE_HOPS), ("BUILDERS", M.BUILDERS), ("OWN_POOLS", M.OWN_POOLS),
            ("pool", [p.lower() for p in pools.loc[pools["version"] == "v3", "pool_id"]] + [C.POOL_MANAGER]),
            ("pool factory", [M.POOL_FACTORY]), ("money token", C.MONEY),
            ("protocol contract", [C.NPM_V3, C.POSM_V4, C.STATE_VIEW_V4, C.CHAINLINK_ETH_USD]),
            ("block fee recipient", gz(pkg / "data/raw/eth/block_miner.json.gz").values())):
        for a in addrs:
            out.setdefault(a.lower(), name)
    assert C.WGNK == json.loads((ROOT / "docs/config.json").read_text())["token_contract"]
    return out


def tx_facts(pkg: Path) -> dict[str, dict]:
    """tx hash -> {"from", "to", "input" (may be absent)} as far as known."""
    facts = {}
    raw = pkg / "data/raw"
    for name in ("swaps", "lp_events", "bridge_events"):            # sender and target only
        df = pd.read_parquet(raw / f"db/{name}.parquet")
        for h, frm, to in zip(df["tx_hash"], df["origin_eoa"], df["tx_to"]):
            if frm and to:
                facts[h] = {"from": frm.lower(), "to": to.lower()}
    extra = Path(__file__).with_name("tx_facts.json")                            # read from the chain by fetch_tx_facts.py
    if extra.exists():
        facts.update(json.loads(extra.read_text()))
    for h, t in gz(raw / "eth/post_txs.json.gz").items():           # the package's own copy wins
        facts[h] = {"from": t["from"].lower(), "to": (t["to"] or "").lower(), "input": t["input"].lower()}
    return facts


def is_direct(fact: dict | None, a1: str, a2: str, token: str) -> bool | None:
    """True / False / None (the package cannot tell) for "address 1 itself called transfer(address 2, ...)"."""
    if fact is None:
        return None
    if fact["from"] != a1 or fact["to"] != token:
        return False
    if "input" not in fact:
        return None
    call = fact["input"]
    if len(call) == 10:         # the package keeps only the 4-byte selector; a plain ERC-20 transfer() logs exactly
        return call == SELECTOR_TRANSFER        # one Transfer, from the caller to the named recipient
    return call.startswith(SELECTOR_TRANSFER) and len(call) >= 138 and call[10:74] == "0" * 24 + a2[2:]


def address_kinds(pkg: Path) -> dict[str, str]:
    kinds = {a: {"contract": "contract", "eoa": "key address", "eoa_7702": "key address with EIP-7702 delegation"}[t["kind"]]
             for a, t in gz(pkg / "data/raw/eth/twins.json.gz").items()}
    for a, c in gz(pkg / "data/raw/eth/payee_code.json.gz")["addresses"].items():      # the later reading wins
        delegated = c["code_bytes"] == 23 and c["code_head"].startswith("0xef0100")
        kinds[a] = "key address" if c["code_bytes"] == 0 else "key address with EIP-7702 delegation" if delegated else "contract"
    return kinds


def build_pairs(pkg: Path, config: dict, payees: dict) -> tuple[dict, dict]:
    token, boundary, min_units = config["token_contract"], config["boundary_block"], int(config["min_transfer_units"])
    excluded, facts, kinds = excluded_addresses(pkg), tx_facts(pkg), address_kinds(pkg)
    tr = pd.read_parquet(pkg / "data/raw/eth/wgnk_transfers.parquet")
    meta = json.loads((pkg / "data/raw/meta.json").read_text())
    if meta["s_end_block"] != boundary:
        sys.exit(f"the package's data ends at block {meta['s_end_block']}, the boundary of docs/config.json is {boundary}")
    tr = tr.sort_values(["block_number", "log_index"])
    dropped, found = Counter(), defaultdict(list)
    for r in tr.itertuples(index=False):
        a1, a2, units = r.from_addr, r.to_addr, int(r.value_raw)
        if a1 not in payees or a1 == a2:
            continue
        if r.block_number > boundary:
            dropped["after the boundary block"] += 1
        elif units < min_units:
            dropped["below 1 WGNK"] += 1
        elif a2 in excluded:
            dropped["address 2 excluded: " + excluded[a2]] += 1
        elif kinds.get(a2) == "contract":
            dropped["address 2 is a contract (not in the lists)"] += 1
        else:
            direct = is_direct(facts.get(r.tx_hash), a1, a2, token)
            if direct is False:
                sender = facts[r.tx_hash]["from"]
                dropped["sent by someone else (tx.from is not address 1)" if sender != a1
                        else "sent by address 1 through another contract (not a direct transfer)"] += 1
            else:
                found[(a1, a2)].append((r, units, direct))
    pairs = defaultdict(list)
    for (a1, a2), rows in sorted(found.items()):
        r, units, direct = next((x for x in rows if x[2]), rows[0])      # earliest proven transfer, else earliest
        pairs[a1].append({
            "a2": a2, "a2_kind": kinds.get(a2, "unknown"), "evidence_tx": r.tx_hash, "block": int(r.block_number),
            "time_utc": datetime.fromtimestamp(int(r.time), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "amount": units_to_str(str(units), 9), "sender_checked": bool(direct),
            "transfers": len(rows), "total": units_to_str(str(sum(x[1] for x in rows)), 9)})
    doc = {"rule": "address 1 itself sent >= 1 WGNK to address 2 by a direct transfer at a block <= boundary_block",
           "token_contract": token, "boundary_block": boundary, "min_transfer_units": str(min_units),
           "transfer_log": "data/raw/eth/wgnk_transfers.parquet of the package, complete up to the boundary block",
           "note": "sender_checked=false: the package does not hold the sender of that transaction; the robot reads it "
                   "from the chain. a2_kind is the package's reading of the address (key address / with EIP-7702 "
                   "delegation / unknown); contracts are not listed.",
           "pairs": dict(pairs)}
    return doc, dropped


def print_stats(pkg: Path, payouts: dict, doc: dict, dropped: Counter) -> None:
    pairs, payees = doc["pairs"], payouts["payees"]
    flat = [(a1, p) for a1, ps in pairs.items() for p in ps]
    print(f"payees in the register: {len(payees)}")
    print(f"eligible pairs: {len(flat)}; payees with at least one eligible address 2: {len(pairs)}")
    print(f"  pairs with the sender proven from data: {sum(p['sender_checked'] for _, p in flat)}, "
          f"left for the robot's live check: {sum(not p['sender_checked'] for _, p in flat)}")
    print(f"  address 2 kinds: {dict(Counter(p['a2_kind'] for _, p in flat))}")
    print(f"  evidence before the attack (block < 26443607): {sum(p['block'] < 26443607 for _, p in flat)}, after: "
          f"{sum(p['block'] >= 26443607 for _, p in flat)}")
    print(f"  payees with 1 / 2 / 3+ eligible addresses: "
          f"{dict(sorted(Counter(min(len(v), 3) for v in pairs.values()).items()))}")
    print("transfers from payees that did not qualify:")
    for why, n in sorted(dropped.items(), key=lambda x: -x[1]):
        print(f"  {n:5d}  {why}")
    for o in "123":
        owed = {a: payees[a][o] for a in pairs}
        paid = {a: v for a, v in owed.items() if any(float(x) for x in v.values())}
        money = [a for a, v in paid.items() if any(float(v[m]) for m in MONEY)]
        sums = {s: sum(float(v[s]) for v in paid.values()) for s in ASSETS}
        print(f"option {o}: covered payees paid under it: {len(paid)}; owed money (ETH/USDT/USDC): {len(money)}; "
              f"only WGNK v2 / native GNK: {len(paid) - len(money)}")
        print("   sums owed to covered payees: " + ", ".join(f"{s} {x:,.6f}" for s, x in sums.items() if x))
    # Cross-check with the package's own list of plain transfers after the start of the attack.
    with open(pkg / "model/critique/plain_transfer_pairs.csv", newline="") as f:
        theirs = set()
        for r in csv.DictReader(f):
            if float(r["wgnk_1_to_2"]) > 0:
                theirs.add((r["addr_1"], r["addr_2"]))
            if float(r["wgnk_2_to_1"]) > 0:
                theirs.add((r["addr_2"], r["addr_1"]))
    ours_post = {(a1, p["a2"]) for a1, p in flat}
    ours_all_post = {(a1, p["a2"]) for a1, p in flat if p["block"] >= 26443607}
    print(f"cross-check with model/critique/plain_transfer_pairs.csv: {len(theirs)} directed pairs there "
          f"(from {sum(1 for _ in open(pkg / 'model/critique/plain_transfer_pairs.csv')) - 1} rows)")
    print(f"  also eligible here: {len(theirs & ours_post)}; eligible here with evidence after the attack start: "
          f"{len(ours_all_post)}, of them not in that list: {len(ours_all_post - theirs)}")
    kinds, excluded = address_kinds(pkg), excluded_addresses(pkg)
    why = Counter()
    for a1, a2 in theirs - ours_post:
        why["sender (address 1) is not a payee of the register" if a1 not in payees else
            "address 2 is a contract" if kinds.get(a2) == "contract" else
            "address 2 is in an excluded list" if a2 in excluded else
            "no single transfer of 1 WGNK or more, or not a direct transfer sent by address 1"] += 1
    for k, n in sorted(why.items(), key=lambda x: -x[1]):
        print(f"  not eligible here: {n:3d}  {k}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", default=str(ROOT), help="folder of the package (by default the repository this file is in)")
    pkg = Path(ap.parse_args().package)
    config = json.loads((ROOT / "docs/config.json").read_text())
    payouts = build_payouts(pkg)
    doc, dropped = build_pairs(pkg, config, payouts["payees"])
    for name, obj in (("payouts.json", payouts), ("eligible_pairs.json", doc)):
        (ROOT / "docs/data" / name).write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n")
    print_stats(pkg, payouts, doc, dropped)


if __name__ == "__main__":
    main()
