"""Сеть: проверка пар «покупка на деньги второго адреса» и возврата газа в паре претензии 1."""
from lib_dump import dump
from lib_rpc import tx, receipt, h2i
for h in ["0xa99a0a48a91efa6a01021a6368879150a88afb7343516c1c24a2757e56d4ee03", "0x2aed760a4387010de0c7b1ce2b42492acb5ae56f34936380da5e197441008d4c",
          "0xceea7cb7b2294ee04fcfc658a48cc1408ce2bd6a1c24ceccd2056848a164cdb2", "0x412be864e6145e6b9b468267d38ccf95cb5b007ceb01ad1dc33762dc27042d5e"]:
    t, r = tx(h), receipt(h)
    print(h, "block", h2i(r["blockNumber"]), "status", r["status"], "from", t["from"], "to", t["to"], "value ETH", h2i(t["value"]) / 1e18, "logs", len(r["logs"]))
dump("0x2aed760a4387010de0c7b1ce2b42492acb5ae56f34936380da5e197441008d4c")
