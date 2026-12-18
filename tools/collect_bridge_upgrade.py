#!/usr/bin/env python3
"""The bridge records that the Gonka upgrade v0.2.17 (governance proposal 124) completes — data/raw/gonka/bridge_upgrade_v0217.json.

    python tools/collect_bridge_upgrade.py --check              # network: is the upgrade executed? prints PASS / NOT YET, writes nothing
    python tools/collect_bridge_upgrade.py                      # network: after execution — re-read the facts from the chain and write the file
    python tools/collect_bridge_upgrade.py --provisional [--pr-list CSV]   # no network: the file as the upgrade code defines it (before execution)

Background. Eight WGNK burns made before the attack (Ethereum blocks 25,473,317 … 26,442,974; bridge epochs 319, 418 and
461; 6,048.587858011 GNK; 4 owners) were still `BRIDGE_PENDING` in the Gonka bridge module when the data was collected
(data/raw/gonka/gonka.json.gz, 23 Nov 2026): the WGNK was burned, the GNK was not delivered. The upgrade v0.2.17 changes
the rule that completes bridge records and re-checks these eight records; they complete, and the bridge pays the GNK to
the owners from its own escrow. In the formula these GNK are then "already delivered by the bridge" (term G), and the
escrow that covers the register is lower by the same amount.

The eight records are not typed in by hand: they are the records of the data set with the status `BRIDGE_PENDING`, the
WGNK contract and an Ethereum block before the attack. `--provisional` writes them with the status the upgrade code gives
them and the provenance "from the upgrade code (PR 2405 / proposal 124); to be replaced by on-chain statuses after
execution"; with `--pr-list` (a CSV of the records listed in the description of pull request 2405: section, epoch,
ethereum_block, receipt, owner, amount_gnk) the eight records are also compared with that list, one by one.

The same upgrade voids the other pending records: 72 burns of the bridge incident (epochs 462 and 463) and 9 records with
invalid receipts (epoch 312). The code of the upgrade gives a voided record the new status `BRIDGE_VOIDED` (pull request
2405: "A voided record pays nothing and is never completed. It stays in state and can be queried."). These 81 records are
not typed in either: they are the other `BRIDGE_PENDING` records of the data set, those of epochs 462, 463 and 312.

Without `--provisional` the script reads a Gonka node and writes the file only if all five hold:
  1. governance proposal 124 has the status PROPOSAL_STATUS_PASSED;
  2. the height of the network is not below the upgrade height 7,585,000;
  3. each of the eight records has the status BRIDGE_COMPLETED on the chain (same owner, same amount);
  4. the balance of the bridge escrow account fell by exactly the sum of the eight records (6,048.587858011 GNK) between
     the block before the upgrade and the upgrade block (historic state, if the node still has it; otherwise the balance
     now against the balance read before the upgrade, passed with `--escrow-before`);
  5. each of the 81 records the upgrade voids (72 of the bridge incident, 9 with invalid receipts) has the status
     BRIDGE_VOIDED on the chain; the statuses seen are printed by group.
Read-only; public node, no key. Standard library only.
"""
from __future__ import annotations

import argparse
import gzip
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "data" / "raw" / "gonka" / "bridge_upgrade_v0217.json"
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
HACK_BLOCK = 26_443_613                   # the forged mint; a burn before it is a burn of genuine WGNK
PROPOSAL_ID, UPGRADE_NAME, UPGRADE_HEIGHT = 124, "v0.2.17", 7_585_000
VOTING_END = "2026-12-17T09:28:01Z"
# Before execution the day of the upgrade is an estimate: the voting ends on 17 Dec 2026 09:28:01 UTC, and at the block rate measured
# on 15-16 Dec 2026 (heights 7,553,630 at 14:29:52 UTC and 7,566,144 at 09:17:45 UTC: 5.41 s per block) height 7,585,000 comes
# on 17 Dec 2026 at about 13:40 UTC. After execution the time of the upgrade block is read from the chain.
EXPECTED_DATE = "2026-12-17"
EXPECTED_BASIS = ("estimate: voting ends 2026-12-17T09:28:01Z; at 5.41 s per block (heights 7,553,630 on 2026-12-15T14:29:52Z and 7,566,144 on "
                  "2026-12-16T09:17:45Z) height 7,585,000 is reached on 2026-12-17 at about 13:40 UTC")
ESCROW = "gonka1cjwjmyguyjaey70cgxxclxjh4wph3c8w0vvv63"       # bridge escrow module account
LCD = "https://node2.gonka.ai:8443/chain-api"
PROVISIONAL = "from the upgrade code (PR 2405 / proposal 124); to be replaced by on-chain statuses after execution"
# the records the upgrade voids: pending records of these epochs (PR 2405: "every pending record of epochs 462 and 463
# (bridge incident) and 312 (invalid receipts)"); the status the upgrade code gives them
VOID_EPOCHS = {462: "bridge incident", 463: "bridge incident", 312: "invalid receipt"}
VOID_STATUS = "BRIDGE_VOIDED"
GATE_KEYS = ("proposal_passed", "height_reached", "records_completed", "escrow_fell_by_total", "records_voided")


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def get(url: str, height: int | None = None) -> dict:
    """GET a JSON answer of the node. An HTTP error answer is returned as {"_error": …} (a pruned height is such an answer)."""
    hdr = {"User-Agent": "Mozilla/5.0 (research-readonly)"}
    if height:
        hdr["x-cosmos-block-height"] = str(height)
    err = None
    for attempt in range(4):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=60).read())
        except urllib.error.HTTPError as e:
            body = e.read()[:300].decode("utf-8", "replace")
            if e.code in (400, 404, 500, 501) and body.startswith("{"):
                return {"_error": f"HTTP {e.code}: {body}"}
            err = f"HTTP {e.code}"
        except Exception as e:  # noqa: BLE001
            err = type(e).__name__
        time.sleep(2 + 3 * attempt)
    return {"_error": err}


def expected_records() -> list[dict]:
    """The pre-attack burns the bridge had not completed when the data was collected (from the data set, no network)."""
    g = json.loads(gzip.decompress((REPO / "data" / "raw" / "gonka" / "gonka.json.gz").read_bytes()))
    rows = [x for x in g["bridge_transactions"] if x["contractAddress"].lower() == WGNK and x["status"] == "BRIDGE_PENDING" and int(x["blockNumber"]) < HACK_BLOCK]
    return [{"id": x["id"], "chain_id": x["chainId"], "epoch": int(x["epochIndex"]), "ethereum_block": int(x["blockNumber"]), "receipt_index": int(x["receiptIndex"]),
             "owner": x["ownerAddress"], "amount_ngonka": str(int(x["amount"])), "status_at_first_collection_2026_11_23": x["status"]}
            for x in sorted(rows, key=lambda x: (int(x["blockNumber"]), int(x["receiptIndex"])))]


def voided_records() -> list[dict]:
    """The pending records the upgrade voids (from the data set, no network): 72 of the bridge incident, 9 with invalid receipts."""
    g = json.loads(gzip.decompress((REPO / "data" / "raw" / "gonka" / "gonka.json.gz").read_bytes()))
    rows = [x for x in g["bridge_transactions"] if x["status"] == "BRIDGE_PENDING" and int(x["epochIndex"]) in VOID_EPOCHS]   # epoch 312: contract 0x…01
    return [{"id": x["id"], "chain_id": x["chainId"], "epoch": int(x["epochIndex"]), "ethereum_block": int(x["blockNumber"]), "receipt_index": int(x["receiptIndex"]),
             "owner": x["ownerAddress"], "amount_ngonka": str(int(x["amount"])), "reason": VOID_EPOCHS[int(x["epochIndex"])]}
            for x in sorted(rows, key=lambda x: (int(x["blockNumber"]), int(x["receiptIndex"])))]


def escrow_at_first_collection() -> int:
    g = json.loads(gzip.decompress((REPO / "data" / "raw" / "gonka" / "gonka.json.gz").read_bytes()))
    return round(float(g["escrow"]["now"]["gnk"]) * 1e9)


def base_doc(recs: list[dict]) -> dict:
    total = sum(int(r["amount_ngonka"]) for r in recs)
    return {"what": "WGNK burns made before the attack that the Gonka bridge had left pending and that the upgrade v0.2.17 completes: the bridge itself "
                    "delivers the GNK to the owners from its escrow. Input of the calculation (term G of the formula; escrow available to the register).",
            "proposal_id": PROPOSAL_ID, "upgrade_name": UPGRADE_NAME, "upgrade_height": UPGRADE_HEIGHT, "voting_end_utc": VOTING_END,
            "records_n": len(recs), "owners_n": len({r["owner"] for r in recs}), "total_ngonka": str(total), "total_gnk": total / 1e9,
            "escrow_account": ESCROW, "escrow_paid_out_ngonka": str(total),
            "escrow_at_first_collection_2026_11_23_ngonka": str(escrow_at_first_collection())}


def read_chain(lcd: str, recs: list[dict], escrow_before: int | None = None) -> dict:
    """Everything the gate needs, read once from the node."""
    out = {"read_at_utc": now(), "node": lcd}
    p = (get(f"{lcd}/cosmos/gov/v1/proposals/{PROPOSAL_ID}").get("proposal") or {})
    plan = next((m.get("plan") or {} for m in p.get("messages") or [] if m.get("@type", "").endswith("MsgSoftwareUpgrade")), {})
    out["proposal"] = {"status": p.get("status"), "voting_end_time": p.get("voting_end_time"), "final_tally_result": p.get("final_tally_result"),
                       "plan_name": plan.get("name"), "plan_height": int(plan["height"]) if plan.get("height") else None}
    tally = get(f"{lcd}/cosmos/gov/v1/proposals/{PROPOSAL_ID}/tally")
    out["proposal"]["tally_now"] = tally.get("tally") if "_error" not in tally else None
    head = get(f"{lcd}/cosmos/base/tendermint/v1beta1/blocks/latest")["block"]["header"]
    out["height"], out["block_time"] = int(head["height"]), head["time"]
    def records(rs: list[dict]) -> list[dict]:
        rows = []
        for r in rs:
            d = get(f"{lcd}/productscience/inference/inference/bridge_transaction/{r['chain_id']}/{r['ethereum_block']}/{r['receipt_index']}")
            hit = next((x for x in d.get("bridgeTransactions") or [] if x.get("id") == r["id"]), None)
            rows.append({**r, "status_on_chain": (hit or {}).get("status"), "owner_on_chain": (hit or {}).get("ownerAddress"),
                         "amount_on_chain_ngonka": (hit or {}).get("amount"), "error": d.get("_error")})
            time.sleep(0.25)
        return rows
    out["records"] = records(recs)
    out["voided_records"] = records(voided_records())

    def bal(h: int | None):
        d = get(f"{lcd}/cosmos/bank/v1beta1/balances/{ESCROW}", h)
        return None if "_error" in d else next((int(x["amount"]) for x in d.get("balances") or [] if x["denom"] == "ngonka"), 0)
    esc = {"now_ngonka": bal(None), "now_height": out["height"]}
    out["upgrade_block_time_utc"] = None
    if out["height"] >= UPGRADE_HEIGHT:
        blk = get(f"{lcd}/cosmos/base/tendermint/v1beta1/blocks/{UPGRADE_HEIGHT}")
        out["upgrade_block_time_utc"] = (((blk.get("block") or {}).get("header") or {}).get("time") or "")[:19] + "Z" if "_error" not in blk else None
        esc["at_height_before_upgrade"] = {"height": UPGRADE_HEIGHT - 1, "ngonka": bal(UPGRADE_HEIGHT - 1)}
        esc["at_upgrade_height"] = {"height": UPGRADE_HEIGHT, "ngonka": bal(UPGRADE_HEIGHT)}
    if escrow_before is not None:
        esc["before_upgrade_supplied_ngonka"] = int(escrow_before)
    out["escrow"] = esc
    return out


def evaluate(chain: dict, recs: list[dict]) -> dict:
    """The four conditions of the gate. Each: (ok, what was seen)."""
    total = sum(int(r["amount_ngonka"]) for r in recs)
    pr, esc = chain["proposal"], chain["escrow"]
    c1 = pr["status"] == "PROPOSAL_STATUS_PASSED" and pr["plan_name"] == UPGRADE_NAME and pr["plan_height"] == UPGRADE_HEIGHT
    c2 = chain["height"] >= UPGRADE_HEIGHT
    done = [r for r in chain["records"] if r["status_on_chain"] == "BRIDGE_COMPLETED" and r["owner_on_chain"] == r["owner"] and str(r["amount_on_chain_ngonka"]) == r["amount_ngonka"]]
    c3 = len(done) == len(recs) == 8
    before = after = how = None
    a, b = esc.get("at_height_before_upgrade") or {}, esc.get("at_upgrade_height") or {}
    if a.get("ngonka") is not None and b.get("ngonka") is not None:
        before, after, how = a["ngonka"], b["ngonka"], f"historic state at heights {a['height']} and {b['height']}"
    elif esc.get("before_upgrade_supplied_ngonka") is not None and c2:
        before, after, how = esc["before_upgrade_supplied_ngonka"], esc["now_ngonka"], f"balance read before the upgrade against the balance at height {esc['now_height']}"
    c4 = before is not None and after is not None and before - after == total
    seen4 = (f"{before / 1e9:,.9f} -> {after / 1e9:,.9f} GNK, fell by {(before - after) / 1e9:,.9f} ({how})" if before is not None and after is not None
             else f"no balance before and after the upgrade yet; balance now {((esc['now_ngonka'] or 0) / 1e9):,.9f} GNK at height {esc['now_height']}")
    statuses = sorted({str(r["status_on_chain"]) for r in chain["records"]})
    vo = chain.get("voided_records") or []
    by_reason: dict = {}
    for r in vo:
        by_reason.setdefault(r["reason"], {}).setdefault(str(r["status_on_chain"]), 0)
        by_reason[r["reason"]][str(r["status_on_chain"])] += 1
    n_void = sum(r["status_on_chain"] == VOID_STATUS for r in vo)
    c5 = len(vo) == 81 and n_void == len(vo)
    seen5 = (f"{n_void} of {len(vo)} records are {VOID_STATUS}; statuses seen: "
             + "; ".join(f"{k} ({sum(v.values())}): " + ", ".join(f"{s_} {n_}" for s_, n_ in sorted(v.items())) for k, v in sorted(by_reason.items())))
    return {"proposal_passed": (c1, f"status {pr['status']}, plan {pr['plan_name']} at height {pr['plan_height']}, voting ends {pr['voting_end_time']}, tally now {pr.get('tally_now')}"),
            "height_reached": (c2, f"height {chain['height']:,} ({chain['block_time'][:19]}Z), upgrade height {UPGRADE_HEIGHT:,}"),
            "records_completed": (c3, f"{len(done)} of {len(recs)} records are BRIDGE_COMPLETED with the same owner and amount; statuses seen: {', '.join(statuses)}"),
            "escrow_fell_by_total": (c4, f"expected fall {total / 1e9:,.9f} GNK; {seen4}"),
            "records_voided": (c5, seen5),
            "escrow_before_ngonka": before, "escrow_after_ngonka": after, "escrow_how": how}


def write_provisional(pr_list: str | None = None) -> dict:
    recs = expected_records()
    checked = None
    if pr_list:
        import csv
        from decimal import Decimal
        want = {(int(r["epoch"]), int(r["ethereum_block"]), int(r["receipt"]), r["owner"], int(Decimal(r["amount_gnk"]) * 10 ** 9))
                for r in csv.DictReader(open(pr_list, newline="")) if r["section"] == "rechecked_pre_incident"}
        have = {(r["epoch"], r["ethereum_block"], r["receipt_index"], r["owner"], int(r["amount_ngonka"])) for r in recs}
        if want != have:
            raise SystemExit(f"the pending pre-attack burns of the data set differ from the list of the pull request: {sorted(want ^ have)}")
        checked = f"equal to the {len(want)} records of the section 'Re-checked: pending before the incident' of pull request 2405 (epoch, block, receipt, owner, amount)"
    doc = {**base_doc(recs), "status": "provisional", "provenance": PROVISIONAL, "prepared_at_utc": now(),
           "source": "the records the upgrade re-checks: gonka-ai/gonka pull request 2405 (merge commit c5f86df82566d2a46ea2657a47ea7d1353d2fe58, part of the release "
                     "v0.2.17, governance proposal 124), section 'Re-checked: pending before the incident (8 records, 6,048.587858011)'; here they are taken from the data "
                     "set itself: the BRIDGE_PENDING burns of data/raw/gonka/gonka.json.gz with an Ethereum block before the attack",
           "compared_with_pr_list": checked,
           "records": [{**r, "status": "BRIDGE_COMPLETED", "status_source": "upgrade code (provisional)"} for r in recs],
           "upgrade_block_time_utc": None, "expected_execution_date_utc": EXPECTED_DATE, "expected_execution_basis": EXPECTED_BASIS,
           "escrow_before_upgrade": None, "escrow_after_upgrade": None}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    return doc


def write_on_chain(chain: dict, ev: dict) -> dict:
    recs = expected_records()
    by = {r["id"]: r for r in chain["records"]}
    doc = {**base_doc(recs), "status": "on-chain",
           "provenance": f"read from the Gonka chain after the upgrade {UPGRADE_NAME} executed (node {chain['node']}, height {chain['height']}, {chain['read_at_utc']})",
           "prepared_at_utc": chain["read_at_utc"], "source": "tools/collect_bridge_upgrade.py: gov proposal, bridge_transaction records, balance of the bridge escrow account",
           "upgrade_block_time_utc": chain.get("upgrade_block_time_utc"), "proposal": chain["proposal"], "gonka_height_at_read": chain["height"], "gonka_block_time_at_read": chain["block_time"],
           "records": [{**r, "status": by[r["id"]]["status_on_chain"], "status_source": "chain"} for r in recs],
           "escrow_before_upgrade": {"ngonka": str(ev["escrow_before_ngonka"]), "how": ev["escrow_how"]},
           "escrow_after_upgrade": {"ngonka": str(ev["escrow_after_ngonka"]), "how": ev["escrow_how"]},
           "voided_records": {"n": len(chain["voided_records"]), "status": VOID_STATUS, "seen": ev["records_voided"][1]}}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    return doc


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lcd", default=LCD)
    ap.add_argument("--check", action="store_true", help="read the chain and print the verdict; write nothing")
    ap.add_argument("--provisional", action="store_true", help="no network: write the file as the upgrade code defines it")
    ap.add_argument("--pr-list", default=None, help="with --provisional: CSV of the records listed in pull request 2405, to compare with")
    ap.add_argument("--escrow-before", type=int, default=None, help="escrow balance in ngonka read before the upgrade (used if the node has pruned that height)")
    args = ap.parse_args()
    recs = expected_records()
    if args.provisional:
        doc = write_provisional(args.pr_list)
        print(f"provisional file written: {OUT.relative_to(REPO)} - {doc['records_n']} records, {doc['owners_n']} owners, {doc['total_gnk']:,.9f} GNK")
        return 0
    chain = read_chain(args.lcd, recs, args.escrow_before)
    ev = evaluate(chain, recs)
    ok = all(ev[k][0] for k in GATE_KEYS)
    for k in GATE_KEYS:
        print(f"  [{'ok' if ev[k][0] else '--'}] {k}: {ev[k][1]}")
    print("PASS" if ok else "NOT YET")
    if ok and not args.check:
        write_on_chain(chain, ev)
        print(f"written with on-chain statuses: {OUT.relative_to(REPO)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
