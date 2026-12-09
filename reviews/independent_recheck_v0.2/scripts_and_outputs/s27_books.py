import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
import pandas as pd, json, collections
from lib import *
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 50); pd.set_option("display.max_rows", 500)
D = Data()
o = pd.read_csv("/out/scan_rows.csv")
reg = pd.read_csv("/v/02_work_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
# find contracts emitting topic 0xc2c0245e (order-book-like)
em = collections.defaultdict(collections.Counter)
full = {}
for h, rc in D.rcs.items():
    for lg in rc["logs"]:
        if lg["topics"] and lg["topics"][0][:10] in ("0xc2c0245e", "0xdf176ad1", "0x0b82e930", "0x9950d5a2"):
            em[lg["address"]][lg["topics"][0][:10]] += 1; full[lg["topics"][0][:10]] = lg["topics"][0]
print(full); print({a: dict(c) for a, c in em.items()})
books = set(em)
tr = pd.read_parquet(R + "eth/wgnk_transfers.parquet")
print(tr.columns.tolist())
t = tr[tr.block_number >= KEY_BLOCK]
for b in books:
    print("\nBOOK", b, "register:", reg.loc[b, ["category","honest_wgnk","net_a_usd","net_b_usd","v3_value_usd","owner_group","group_size"]].to_dict() if b in reg.index else None)
    bal0 = tr[(tr.block_number <= 26443612)]
    b0 = sum(int(v) for v in bal0[bal0.to_addr == b].value_raw) - sum(int(v) for v in bal0[bal0.from_addr == b].value_raw)
    bend = sum(int(v) for v in tr[tr.to_addr == b].value_raw) - sum(int(v) for v in tr[tr.from_addr == b].value_raw)
    print("  WGNK balance at snapshot", b0 / 1e9, "at end", bend / 1e9, "first seen block", tr[(tr.to_addr == b) | (tr.from_addr == b)].block_number.min())
    rows = []
    for h in set(t[(t.to_addr == b) | (t.from_addr == b)].tx_hash):
        if h not in D.txs: continue
        n = D.nets(h)
        for a, d in n.items():
            if a == b or abs(d.get("WGNK", 0)) < 1: continue
            if a in D.v3pools or a == PM: continue
            money = {k: round(v, 4) for k, v in d.items() if k in ("USDT","USDC","DAI","WETH","ETH") and abs(v) > 1e-6}
            # direct transfer between a and book?
            direct = sum((amt if f == a else -amt) for kind, tok, f, to, amt, li in D.ledger(h) if tok == "WGNK" and ((f == a and to == b) or (f == b and to == a)))
            if abs(direct) < 1: continue
            rows.append(dict(h=h[:14], block=D.block(h), a=a, to_book_wgnk=round(direct, 3), a_money=json.dumps(money), a_is_sender=D.txs[h]["from"].lower() == a))
    x = pd.DataFrame(rows)
    if not len(x): continue
    x["v3"] = x.a.map(reg.v3_value_usd); x["honest"] = x.a.map(reg.honest_wgnk); x["cat"] = x.a.map(reg.category)
    dep = x[(x.a_is_sender)]
    print("  direct WGNK transfers with tx senders (deposits >0 / withdrawals <0):"); print(dep.sort_values("block").to_string())
