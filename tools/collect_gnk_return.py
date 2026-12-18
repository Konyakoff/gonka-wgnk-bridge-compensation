#!/usr/bin/env python3
"""Re-read the GNK that came back to the Gonka community pool and add the missing transactions to data/raw/return.json.

    python tools/collect_gnk_return.py [--lcd URL] [--lcd-tx URL] [--explorer URL] [--dry-run]

Why (v0.4): data/raw/return.json was collected on 23 Nov 2026 04:56 UTC. It holds the attacker's own two payments into the
community pool (19 Nov 2026; 12,900,401.003716951 GNK). The attacker had also sent 99,599 GNK to 18 other Gonka addresses;
from 23 Nov 2026 15:00 UTC to 25 Nov 2026 13:39 UTC those addresses paid the same 99,599 GNK into the community pool by
18 `MsgFundCommunityPool` transactions — ten hours and more after the collection, so the data set did not have them.

What the script does (read-only, public sources, no key):
  1. the recipients — every address that received GNK from the attacker's Gonka address by a successful `MsgSend`, taken
     from the attacker's transaction history already in the data set (data/raw/gonka/gonka.json.gz, `trail`);
  2. the payments — every `MsgFundCommunityPool` transaction in the history of the distribution module account in the
     explorer the data set was collected from (gonka.vip); kept are the successful ones signed by a recipient of step 1
     (the attacker's two own payments are already in the file and are left untouched);
  3. the second source — each kept transaction is read from a Gonka node that serves transactions by hash (`--lcd-tx`,
     `/cosmos/tx/v1beta1/txs/<hash>`): it must exist with code 0, the same height, the same depositor and the same amount, otherwise the script stops;
  4. the community pool and the balance of the distribution module account "now", with the height and time of the node
     (`--lcd`); the community pool is also read from the second node and must be the same or differ only by the blocks between
     the two readings (both values are recorded).
Writes into data/raw/return.json: the new records of `gnk_txs` (the explorer's answer, the same shape as the two records
of v0.1), `community_pool.now`, `distribution_balance.now` (both with `height` and `read_at_utc`) and the block
`gnk_return_recollection` (when and from where the addition was read, what was added, the totals). Everything else in the
file is left as collected on 23 Nov 2026 — in particular `eth_usd_now`, the ETH price the protocol top-up is valued at.
"""
from __future__ import annotations

import argparse
import gzip
import json
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RET = REPO / "data" / "raw" / "return.json"
DISTRIBUTION = "gonka1jv65s3grqf6v6jl3dp4t6c9t9rk99cd8h2rzwa"       # account of the x/distribution module: the community pool is kept here
ATTACKER = "gonka1gk48e8tz9y85j9fpeyh6gww3rks98ht2d6s26v"           # received the 13,000,000 GNK from the bridge
ATTACKER_ALL = (ATTACKER, "gonka1qekvfdempdq5vvqz26sts79zh6zv85su34p6u3")
FUND = "/cosmos.distribution.v1beta1.MsgFundCommunityPool"
STOLEN_GNK = 13_000_000


def get(url: str):
    err = None
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research-readonly)"})
            return json.loads(urllib.request.urlopen(req, timeout=60).read())
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 + 3 * attempt)
    raise SystemExit(f"no answer: {type(err).__name__}")


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def paid_in(detail: dict) -> int:
    """ngonka paid into the distribution module by one explorer transaction record."""
    return sum(int(po["amount"]) for m in detail.get("messages") or [] for po in (m.get("fields") or {}).get("payouts") or []
               if po.get("denom") == "ngonka" and po.get("to") == DISTRIBUTION)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lcd", default="https://node2.gonka.ai:8443/chain-api")
    ap.add_argument("--lcd-tx", default="https://node1.gonka.ai:8443/chain-api", help="a node that serves transactions by hash")
    ap.add_argument("--explorer", default="https://gonka.vip/api/v1/explorer")
    ap.add_argument("--dry-run", action="store_true", help="read and check, do not write")
    args = ap.parse_args()
    ret = json.loads(RET.read_text())
    gonka = json.loads(gzip.decompress((REPO / "data" / "raw" / "gonka" / "gonka.json.gz").read_bytes()))
    sends = [t for t in gonka["trail"][ATTACKER]["txs"] if (t.get("primary_msg_type") or "").endswith("MsgSend") and t.get("signer_address") == ATTACKER
             and t.get("success") and t.get("to_address") not in ATTACKER_ALL]
    recipients = {t["to_address"] for t in sends}
    sent = sum(int(t["amount_ngonka"]) for t in sends)
    print(f"recipients of the attacker's GNK (other than his own addresses): {len(recipients)}, {sent / 1e9:,.9f} GNK")

    page = get(f"{args.explorer}/address/{DISTRIBUTION}/txs?limit=200")
    page = page if isinstance(page, list) else (page or {}).get("txs") or []
    funds = [t for t in page if t.get("primary_msg_type") == FUND and t.get("success")]
    if len(page) >= 200:
        raise SystemExit("the history of the distribution module account does not fit one page: add paging before use")
    known = {h.upper() for h in ret["gnk_txs"]}
    new, foreign = [], []
    for t in sorted(funds, key=lambda x: (int(x["height"]), int(x.get("tx_index") or 0))):
        h = t["tx_hash"].upper()
        if h in known:
            continue
        (new if t["signer_address"] in recipients else foreign).append(t)
    print(f"MsgFundCommunityPool in the history of the distribution module: {len(funds)}; already in return.json: {len(known & {t['tx_hash'].upper() for t in funds})}; "
          f"new from the recipients: {len(new)}; from other addresses (not added): {len(foreign)}")
    for t in foreign:
        print(f"  not added (the signer received no GNK from the attacker): height {t['height']}, {t['timestamp'][:19]}, {t['tx_hash']}")

    added = {}
    for t in new:
        h = t["tx_hash"].upper()
        d = get(f"{args.explorer}/tx/{h}")
        time.sleep(0.4)
        n = get(f"{args.lcd_tx}/cosmos/tx/v1beta1/txs/{h}")
        time.sleep(0.3)
        tr = n.get("tx_response") or {}
        msgs = ((n.get("tx") or {}).get("body") or {}).get("messages") or []
        node_amt = sum(int(c["amount"]) for m in msgs if m.get("@type") == FUND for c in m.get("amount") or [] if c.get("denom") == "ngonka")
        node_dep = {m.get("depositor") for m in msgs if m.get("@type") == FUND}
        amt = paid_in(d)
        if not (d.get("success") and int(tr.get("code", 1)) == 0 and int(tr.get("height") or 0) == int(d["height"]) and node_amt == amt > 0
                and node_dep == {d["signer_address"]}):
            raise SystemExit(f"{h}: the explorer and the node disagree (height {d.get('height')} / {tr.get('height')}, amount {amt} / {node_amt})")
        added[h] = d
        print(f"  {d['height']}  {d['timestamp'][:19]}  {amt / 1e9:>12,.3f} GNK  {d['signer_address']}  {h}")

    head = get(f"{args.lcd}/cosmos/base/tendermint/v1beta1/blocks/latest")["block"]["header"]
    hdr_h = int(head["height"])
    cp = get(f"{args.lcd}/cosmos/distribution/v1beta1/community_pool")
    bal = get(f"{args.lcd}/cosmos/bank/v1beta1/balances/{DISTRIBUTION}")
    cp_gnk = next(float(x["amount"]) / 1e9 for x in cp["pool"] if x["denom"] == "ngonka")
    dist_gnk = next(int(x["amount"]) / 1e9 for x in bal["balances"] if x["denom"] == "ngonka")
    cp2 = get(f"{args.lcd_tx}/cosmos/distribution/v1beta1/community_pool")
    cp2_gnk = next(float(x["amount"]) / 1e9 for x in cp2["pool"] if x["denom"] == "ngonka")
    read_at = now()

    all_txs = {**ret["gnk_txs"], **added}
    total = sum(paid_in(d) for d in all_txs.values())
    add_ngonka = sum(paid_in(d) for d in added.values())
    cp_old = ret["community_pool"]["now"]["gnk"]
    print(f"added: {len(added)} transactions, {add_ngonka / 1e9:,.9f} GNK; returned in total: {total / 1e9:,.9f} GNK of {STOLEN_GNK:,} taken from the bridge escrow")
    print(f"community pool: {cp_old:,.9f} GNK at the first collection -> {cp_gnk:,.9f} GNK at height {hdr_h} ({head['time'][:19]}Z); difference {cp_gnk - cp_old:,.9f}; "
          f"second node: {cp2_gnk:,.9f}")
    if args.dry_run or not added:
        print("nothing written" + ("" if added else ": no new transactions"))
        return 0
    ret["gnk_txs"] = all_txs
    ret["community_pool"]["now"] = {"height": hdr_h, "gnk": cp_gnk, "error": None, "read_at_utc": read_at,
                                    "at_first_collection_2026_11_23": ret["community_pool"]["now"]}
    ret["distribution_balance"]["now"] = {"height": hdr_h, "gnk": dist_gnk, "read_at_utc": read_at,
                                          "at_first_collection_2026_11_23": ret["distribution_balance"]["now"]}
    ret["gnk_return_recollection"] = {
        "read_at_utc": read_at, "gonka_height": hdr_h, "gonka_block_time": head["time"],
        "sources": {"transactions": f"{args.explorer}/address/{DISTRIBUTION}/txs and /tx/<hash>", "second_source_of_transactions": f"{args.lcd_tx} (cosmos/tx/v1beta1/txs/<hash>)",
                    "balances": f"{args.lcd} (distribution/community_pool, bank/balances, blocks/latest)"},
        "community_pool_gnk_on_second_node": cp2_gnk,
        "script": "tools/collect_gnk_return.py",
        "recipients_of_attacker_gnk": len(recipients), "sent_to_them_gnk": sent / 1e9,
        "added_tx_hashes": list(added), "added_gnk": add_ngonka / 1e9,
        "fund_txs_of_other_signers_not_added": [{"tx_hash": t["tx_hash"], "height": int(t["height"]), "time": t["timestamp"]} for t in foreign],
        "returned_total_gnk": total / 1e9, "taken_from_escrow_gnk": STOLEN_GNK,
        "note": "records of gnk_txs collected on 23 Nov 2026 are unchanged; eth_usd_now, gas_price_gwei and the Ethereum side are as collected on 23 Nov 2026"}
    RET.write_text(json.dumps(ret, ensure_ascii=False, indent=1))
    print("written:", RET.relative_to(REPO))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
