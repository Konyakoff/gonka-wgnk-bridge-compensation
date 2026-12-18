#!/usr/bin/env python3
"""Шаг 6 (сеть, Etherscan): сверка утверждения проверяющего о «казнах» Mimic — сколько переводов токенов ушло из каждого
smart vault на предложенный им адрес и на другие адреса (до блока снимка). Только для таблицы сверки; в правило не входит.
Результат: 01_raw/eth/extra/mimic_vault_outflows.json."""
import sys
from collections import Counter
sys.dont_write_bytecode = True
from lib import SNAP, etherscan, save                                             # noqa: E402

PAIRS = {"0xa9298e4ab79e68d69069039cb149c2c2ff3d6f0a": "0x463cf0d06fe64940555dde15f384a193743e588d",
         "0x764d8c21fd57db1101bbe274c0534cac63d2f5ef": "0x3b9edf9bc6f3479b4d9e296a3cd349207fc04a55",
         "0x45a6e007c874ffc6321d6fb90eac272dd6864bfa": ""}
out = {}
for vault, proposed in PAIRS.items():
    rows, page = [], 1
    while True:
        r = etherscan(1, module="account", action="tokentx", address=vault, startblock=0, endblock=SNAP, page=page, offset=1000, sort="asc")
        res = r.get("result") if isinstance(r.get("result"), list) else []
        rows += res
        if len(res) < 1000 or page >= 10:
            break
        page += 1
    outs = [x for x in rows if x["from"].lower() == vault]
    to = Counter(x["to"].lower() for x in outs)
    out[vault] = {"token_transfers_read": len(rows), "outgoing": len(outs), "recipients": to.most_common(12), "proposed_by_reviewer": proposed,
                  "outgoing_to_proposed": to.get(proposed, 0), "distinct_tx_to_proposed": len({x["hash"] for x in outs if x["to"].lower() == proposed}),
                  "incoming_from": Counter(x["from"].lower() for x in rows if x["to"].lower() == vault).most_common(6)}
    print(vault, {k: v for k, v in out[vault].items() if k != "incoming_from"}, flush=True)
save("eth/extra/mimic_vault_outflows.json", out)
