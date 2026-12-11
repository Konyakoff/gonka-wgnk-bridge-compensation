"""Сеть: все события двух пулов v3 WGNK/USDT (Swap, Mint, Burn, Collect, Flash, CollectProtocol) от T0 до T2 — есть ли транзакции вне набора модели."""
import json, gzip
from collections import Counter
from lib_rpc import get_logs
P = ["0x203ee836d417cf944133bbdd2c62b4bc7388c55d", "0xdbc0edbced03c87a7f287f9949e01c012511f117"]
N = {"0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67": "Swap", "0x7a53080ba414158be7ec69b987b5fb7d07dee101fe85488f0853ae16239d0bde": "Mint",
     "0x0c396cd989a39f4459b5fa1aed6a9a8dcdbc45908acfd67e028cd568da98982c": "Burn", "0x70935338e69775456a85ddef226c395fb668b63fa0115f5f20610b388e6ca9c0": "Collect",
     "0xbdbdb71d7860376ba52b25a5028beea23581364a40522f6bcfb86bb1f2dca633": "Flash", "0x596b573906218d3411850b26a6b437d6c4522fdb43d2d2386263f86d50b8b151": "CollectProtocol"}
ev = get_logs(P, [list(N)], 26_443_607, 26_475_449, step=3000)
with gzip.open("s39_v3_events_chain.json.gz", "wt") as f:
    json.dump(ev, f)
rcs = json.load(open("work_base/raw/eth/post_receipts.json"))
c = Counter((N[e["topics"][0]], e["transactionHash"].lower() in rcs) for e in ev)
print("v3 pool events T0..T2:", len(ev), dict(c))
miss = sorted({(int(e["blockNumber"], 16), e["transactionHash"], N[e["topics"][0]]) for e in ev if e["transactionHash"].lower() not in rcs})
print("txs not in model set:", miss[:20])
