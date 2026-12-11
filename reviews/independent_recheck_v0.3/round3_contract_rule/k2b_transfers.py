#!/usr/bin/env python3
"""k2b: WGNK transfer history of every contract of the notes and of the beneficiaries (Docker, no network).
Writes k2_transfers.csv (every transfer in which one of them is sender or receiver, with tx_from where the package has it)
and out_k2b.txt."""
import gzip, json, sys
import pandas as pd
sys.dont_write_bytecode = True
pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 500)
PKG, OUT = "/v3/02_work_v0.3", "/out"
SNAP = 26_443_612
t = pd.read_parquet(f"{PKG}/data/raw/eth/wgnk_transfers.parquet")
t["value_raw"] = t["value_raw"].map(int)
notes = pd.read_csv(f"{PKG}/registers/contract_payee_notes.csv")
bens = pd.read_csv(f"{PKG}/registers/contract_beneficiaries.csv", dtype=str)
old = pd.read_csv(f"{OUT}/before_register_detailed.csv").set_index("payee_eth_address")
ptx = json.loads(gzip.decompress(open(f"{PKG}/data/raw/eth/post_txs.json.gz", "rb").read()))
dl = pd.read_csv(f"{PKG}/model/tx_deltas_windows.csv", usecols=["tx_hash", "tx_from", "tx_to"]).drop_duplicates("tx_hash").set_index("tx_hash")
txfrom = {h: x["from"] for h, x in ptx.items()}
txto = {h: x.get("to") for h, x in ptx.items()}
for h, r in dl.iterrows():
    txfrom.setdefault(h, r["tx_from"]); txto.setdefault(h, r["tx_to"])
addrs = list(notes["payee_eth_address"]) + [a for a in sorted(set(bens["beneficiary_eth_address"])) if a not in set(notes["payee_eth_address"])]
sel = t[t["from_addr"].isin(addrs) | t["to_addr"].isin(addrs)].copy()
sel["tx_from"] = sel["tx_hash"].map(txfrom); sel["tx_to"] = sel["tx_hash"].map(txto)
sel.to_csv(f"{OUT}/k2_transfers.csv", index=False)
print("transfers in the package:", len(t), "| involving the 27 contracts / beneficiaries:", len(sel), "| with tx_from known locally:", int(sel["tx_from"].notna().sum()))
for a in addrs:
    dec = notes.set_index("payee_eth_address")["decision"].get(a, "beneficiary (key)")
    rs = notes.set_index("payee_eth_address")["reason"].get(a, "")
    i, o = t[t["to_addr"] == a], t[t["from_addr"] == a]
    ib, ob = i[i["block_number"] <= SNAP], o[o["block_number"] <= SNAP]
    bal = (ib["value_raw"].sum() - ob["value_raw"].sum()) / 1e9
    balend = (i["value_raw"].sum() - o["value_raw"].sum()) / 1e9
    reg = float(old.at[a, "b0_wallet_wgnk"]) if a in old.index else float("nan")
    print(f"\n{a}  {dec}/{rs}  | balance at the snapshot {bal:.9f} (register b0_wallet {reg}) | balance after the last transfer in the data {balend:.9f}")
    print(f"   in : {len(i)} transfers ({len(ib)} to the snapshot, {len(i) - len(ib)} after), {i['value_raw'].sum() / 1e9:.6f} WGNK, {i['from_addr'].nunique()} senders; blocks {i['block_number'].min() if len(i) else '-'}..{i['block_number'].max() if len(i) else '-'}")
    for s_, g in sorted(i.groupby("from_addr"), key=lambda x: -x[1]["value_raw"].sum())[:6]:
        print(f"        from {s_}: {len(g)} transfers, {g['value_raw'].sum() / 1e9:.6f} ({(g['block_number'] <= SNAP).sum()} to the snapshot)")
    print(f"   out: {len(o)} transfers ({len(ob)} to the snapshot, {len(o) - len(ob)} after), {o['value_raw'].sum() / 1e9:.6f} WGNK, {o['to_addr'].nunique()} receivers")
    for s_, g in sorted(o.groupby("to_addr"), key=lambda x: -x[1]["value_raw"].sum())[:10]:
        print(f"        to   {s_}: {len(g)} transfers, {g['value_raw'].sum() / 1e9:.6f} ({(g['block_number'] <= SNAP).sum()} to the snapshot)")
    so = sel[sel["from_addr"] == a]
    if len(so):
        print(f"   tx senders of the outgoing transfers known in the package ({int(so['tx_from'].notna().sum())} of {len(so)}): {so['tx_from'].value_counts().to_dict()}")
    si = sel[sel["to_addr"] == a]
    if len(si):
        print(f"   tx senders of the incoming transfers known in the package ({int(si['tx_from'].notna().sum())} of {len(si)}): {dict(list(si['tx_from'].value_counts().to_dict().items())[:8])}")
