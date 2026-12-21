"""Check every pair of docs/data/eligible_pairs.json against Ethereum, exactly as the robot would for a request.

    python redirect_form/tools/check_pairs_online.py                  every pair (network: read-only, the two nodes of docs/config.json)
    python redirect_form/tools/check_pairs_online.py 0xADDRESS_1 ...  only the pairs of these addresses 1

For each pair it runs the robot's own evidence check (verify_request.check_evidence): the evidence transaction
exists on both nodes, succeeded, is not later than the boundary block, was sent by address 1 itself as a direct
transfer() of at least 1 WGNK to address 2, and address 2 is not a contract today. Run it after every rebuild of
the list: a pair that fails here would be rejected by the robot, so it should not be offered by the page.
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import verify_request as V
from rpc import make_readers, usable

ROOT = Path(__file__).resolve().parents[2]            # the repository root


def main() -> int:
    data = V.load_data(ROOT)
    chains = usable(make_readers(data.config), data.config)
    verdicts, failed = Counter(), []
    only = {a.lower() for a in sys.argv[1:]}
    for a1, pairs in sorted(data.pairs.items()):
        for p in pairs if not only or a1 in only else []:
            try:
                bad = V.check_evidence(a1, p["a2"], p["evidence_tx"], chains, data.config)
                verdict = "ok" if bad is None else bad.code
            except V.ChainError as e:
                verdict = "not decided: " + str(e)
            verdicts[verdict] += 1
            if verdict != "ok":
                failed.append((a1, p["a2"], p["evidence_tx"], verdict))
    for row in failed:
        print(*row)
    print(json.dumps(dict(verdicts), indent=1))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
