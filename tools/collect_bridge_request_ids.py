#!/usr/bin/env python3
"""Fetch the bridge request id of every successful MsgRequestBridgeMint transaction (GNK → WGNK requests) from a Gonka node.

    python tools/collect_bridge_request_ids.py [--lcd URL]

Each request emits `inference.bls.EventThresholdSigningRequested` with `request_id` (base64 of 32 bytes). The same 32 bytes
are the `request_id` of the WGNK mint event on Ethereum, so a request is matched to its mint exactly — not by address and amount.
Writes data/raw/gonka/bridge_request_ids.json.gz: {"<gonka tx hash>": {"request_id": "0x…", "epoch": "…", "height": …}}.
Read-only; needs network (public node, no key).
"""
from __future__ import annotations

import argparse
import base64
import gzip
import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]


def get(url: str):
    for attempt in range(6):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=40).read())
        except Exception:  # noqa: BLE001
            time.sleep(2 + attempt * 2)
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lcd", default="https://node1.gonka.ai:8443/chain-api")
    args = ap.parse_args()
    rq = pd.read_parquet(REPO / "data" / "raw" / "db" / "bridge_requests_status.parquet")
    out_p = REPO / "data" / "raw" / "gonka" / "bridge_request_ids.json.gz"
    out = json.loads(gzip.decompress(out_p.read_bytes())) if out_p.exists() else {}

    def save() -> None:
        raw = json.dumps({k: out[k] for k in sorted(out)}, separators=(",", ":")).encode()
        with open(out_p, "wb") as f:
            with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g:
                g.write(raw)
    todo = [h for h in rq["tx_hash"] if h not in out]
    for n, h in enumerate(todo, 1):
        d = get(f"{args.lcd}/cosmos/tx/v1beta1/txs/{h.upper()}")
        rec = {"request_id": None, "epoch": None, "height": None, "code": None, "bridge_request_ref": None}
        if d and "tx_response" in d:
            tr = d["tx_response"]
            rec["height"], rec["code"] = int(tr["height"]), tr.get("code")
            for ev in tr.get("events") or []:
                at = {a["key"]: a["value"] for a in ev.get("attributes") or []}
                if ev["type"].endswith("EventThresholdSigningRequested") and "request_id" in at:
                    rec["request_id"] = "0x" + base64.b64decode(at["request_id"].strip('"')).hex()
                    rec["epoch"] = at.get("current_epoch_id", "").strip('"')
                if ev["type"] == "bridge_mint_requested":
                    rec["bridge_request_ref"] = at.get("request_id")
        else:
            rec["error"] = "not fetched"
        out[h] = rec
        if n % 50 == 0:
            save()
            print(f"{n}/{len(todo)}", flush=True)
        time.sleep(0.25)
    save()
    ok = sum(1 for v in out.values() if v.get("request_id"))
    print(f"requests: {len(out)}, with request_id: {ok}, not fetched: {sum(1 for v in out.values() if v.get('error'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
