"""The one WGNK mint event whose request id has no successful bridge request: block, recipient, amount."""
import json, gzip
me = json.load(gzip.open("/repo/data/raw/eth/wgnk_mint_events.json.gz"))["logs"]
for x in me:
    if x["topics"][2].lower() == "0xe093c5e948031b162cf34989500684e1af5b8aa01ac1ac403e4a99b39de2c717":
        print({k: x[k] for k in x if k not in ("data",)}, "| data:", x.get("data", "")[:200])
        d = x.get("data", "0x")[2:]; print("words:", [int(d[i:i + 64], 16) for i in range(0, len(d), 64)][:4])
