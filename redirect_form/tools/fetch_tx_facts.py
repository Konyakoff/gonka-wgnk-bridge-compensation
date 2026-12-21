"""Read from Ethereum the sender, target and call of evidence transactions the package does not describe.

    python redirect_form/tools/fetch_tx_facts.py        (network: read-only, public nodes of docs/config.json, no keys)

For every pair of docs/data/eligible_pairs.json with "sender_checked": false it asks two independent nodes for the
evidence transaction and stores {from, to, input} in redirect_form/tools/tx_facts.json — only when both give the same answer.
redirect_form/tools/build_eligible_pairs.py then uses the file. Run the two in turn until the builder reports that nothing is
left for the live check (a pair whose earliest transfer fails moves on to its next transfer).
"""
from __future__ import annotations

import json
from pathlib import Path

from rpc import make_readers, usable
from verify_request import ChainError, _agree

ROOT = Path(__file__).resolve().parents[2]            # the repository root


def main() -> None:
    config = json.loads((ROOT / "docs/config.json").read_text())
    pairs = json.loads((ROOT / "docs/data/eligible_pairs.json").read_text())["pairs"]
    out = Path(__file__).with_name("tx_facts.json")
    facts = json.loads(out.read_text()) if out.exists() else {}
    wanted = sorted({p["evidence_tx"] for ps in pairs.values() for p in ps if not p["sender_checked"]} - set(facts))
    chains = usable(make_readers(config), config)
    failed = 0
    for i, h in enumerate(wanted, 1):
        try:
            tx = _agree(chains, "transaction", h)
        except ChainError as e:
            failed += 1
            print(f"{h}: {e}")
            continue
        if tx is None:
            failed += 1
            print(f"{h}: not found")
            continue
        facts[h] = {"from": tx["from"], "to": tx["to"] or "", "input": tx["input"][:138]}
        if i % 25 == 0:
            print(f"{i}/{len(wanted)}")
    out.write_text(json.dumps(facts, indent=0, sort_keys=True) + "\n")
    print(f"asked: {len(wanted)}, failed: {failed}, facts in the file: {len(facts)}")


if __name__ == "__main__":
    main()
