#!/usr/bin/env python3
"""Money of a transaction that the model attributed to nobody (v0.3).

    python tools/audit_unattributed_money.py --work DIR [--out model/critique/unattributed_money.csv]

DIR is a work dir produced by tools/run_model.py. For every transaction of the data set the money and WGNK changes of every
address are recomputed from the receipts, independently of the model, and compared with the model's journal. An address is
listed if its money changed (at least 0.01 USD), its WGNK did not, it has no journal row and no rule of the model used it.
Most of the list is expected: fees of swap services, profit of bot operators, intermediate addresses of a route — none of them
is a party to a trade, because a party is the address whose WGNK changed. The strict condition, also checked by verify/run.py:
in a liquidity operation neither the sender of the transaction nor the receiver of the position NFT may be on the list
(v0.2 had three such cases — liquidity added through a service; see CHANGELOG, C-16). Exit code 1 if the condition fails.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import warnings
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "code"))
warnings.filterwarnings("ignore")

from gonka_research import critique  # noqa: E402
from gonka_research.lite import Paths  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    work = Path(args.work)
    d = critique._load(Paths(work))
    (work / "model" / "critique").mkdir(parents=True, exist_ok=True)
    res = critique.unattributed_money(d)
    if args.out:
        shutil.copy2(work / "model" / "critique" / "unattributed_money.csv", args.out)
    print(json.dumps(res, indent=1))
    return 1 if res["lp_sender_or_nft_recipient_without_row"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
