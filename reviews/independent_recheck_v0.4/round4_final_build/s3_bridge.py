"""Step 3 (R2 and the bridge requests in flight), from the raw files only.

(b) Which bridge records the upgrade v0.2.17 completes and whom they belong to:
    my own list = the BRIDGE_PENDING burns of WGNK in the bridge log (gonka.json.gz) made before the block of the unbacked mint;
    compared with data/raw/gonka/bridge_upgrade_v0217.json and with the list of pull request 2405
    (<decisions-dir>/09_proposal_124/pr2405_records.csv, section rechecked_pre_incident). The Ethereum owner of every record
    is found by my own matching of the burn event (block + amount) in bridge_events.parquet.
(c, part) Requests GNK -> WGNK never minted: successful MsgRequestBridgeMint whose request id is in no mint event."""
import json, gzip, collections, csv, pickle
from fractions import Fraction as F
import pandas as pd
R = "/repo/data/raw/"; WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
KEY_BLOCK, SNAP, HACK = 26443607, 26443612, 26443613
g = json.load(gzip.open(R + "gonka/gonka.json.gz")); up = json.load(open(R + "gonka/bridge_upgrade_v0217.json"))
be = pd.read_parquet(R + "db/bridge_events.parquet"); burns = be[be.kind == "burn"]
bb = collections.defaultdict(list)
for r in burns.itertuples(): bb[int(r.block_number)].append(r)
def eth_owner(x):
    blk, amt = int(x["blockNumber"]), int(x["amount"])
    c = [b for b in bb.get(blk, []) if int(b.amount_raw) == amt]
    return (c[0].origin_eoa or c[0].from_addr or "").lower() if c else None, len(c), [(b.from_addr or "").lower() for b in c], [b.gonka_address for b in c]
log = [x for x in g["bridge_transactions"] if x["contractAddress"].lower() == WGNK]
st = collections.Counter((x["status"], "before the mint block" if int(x["blockNumber"]) < HACK else "from the mint block on") for x in log)
print("bridge log, WGNK records:", len(log), dict(st))
print("  pending records at blocks 26,443,607..26,443,612 (after the attack start, before the mint):", [(x["id"], x["blockNumber"]) for x in log if x["status"] == "BRIDGE_PENDING" and KEY_BLOCK <= int(x["blockNumber"]) < HACK])
mine = sorted([x for x in log if x["status"] == "BRIDGE_PENDING" and int(x["blockNumber"]) < HACK], key=lambda x: (int(x["blockNumber"]), int(x["receiptIndex"])))
tot = sum(int(x["amount"]) for x in mine)
print("my list: pending burns before block", HACK, "->", len(mine), "records,", tot, "ngonka =", tot / 1e9, "GNK;", len({x["ownerAddress"] for x in mine}), "Gonka owners")
# against the package file
fr = {r["id"]: r for r in up["records"]}
print("package file: records", len(fr), "| status", up["status"], "| total_ngonka", up["total_ngonka"], "| escrow_paid_out_ngonka", up["escrow_paid_out_ngonka"])
print("  ids only mine:", sorted({x["id"] for x in mine} - set(fr)), "| only in the file:", sorted(set(fr) - {x["id"] for x in mine}))
bad = [x["id"] for x in mine if x["id"] in fr and (fr[x["id"]]["owner"] != x["ownerAddress"] or int(fr[x["id"]]["amount_ngonka"]) != int(x["amount"]) or int(fr[x["id"]]["ethereum_block"]) != int(x["blockNumber"]) or int(fr[x["id"]]["receipt_index"]) != int(x["receiptIndex"]) or int(fr[x["id"]]["epoch"]) != int(x["epochIndex"]))]
print("  records whose owner / amount / block / receipt / epoch differ between the bridge log and the file:", bad)
print("  file total equals my total:", int(up["total_ngonka"]) == tot, "| escrow paid out equals my total:", int(up["escrow_paid_out_ngonka"]) == tot)
# against the list of pull request 2405
pr = [r for r in csv.DictReader(open("<decisions-dir>/09_proposal_124/pr2405_records.csv")) if r["section"] == "rechecked_pre_incident"]
allpr = list(csv.DictReader(open("<decisions-dir>/09_proposal_124/pr2405_records.csv")))
print("PR 2405 list: sections", dict(collections.Counter(r["section"] for r in allpr)))
kpr = {(int(r["epoch"]), int(r["ethereum_block"]), int(r["receipt"]), r["owner"], int(F(r["amount_gnk"]) * 10 ** 9)) for r in pr}
kme = {(int(x["epochIndex"]), int(x["blockNumber"]), int(x["receiptIndex"]), x["ownerAddress"], int(x["amount"])) for x in mine}
print("  rechecked_pre_incident:", len(kpr), "records,", sum(k[4] for k in kpr) / 1e9, "GNK | equal to my list (epoch, block, receipt, owner, amount):", kpr == kme, "| only PR:", sorted(kpr - kme), "| only mine:", sorted(kme - kpr))
# the voided sections must not contain a pre-incident record, and every other pending record of the log must be in them
void = {(int(r["ethereum_block"]), int(r["receipt"])) for r in allpr if r["section"] != "rechecked_pre_incident"}
others = [x for x in g["bridge_transactions"] if x["status"] == "BRIDGE_PENDING" and x["id"] not in {m["id"] for m in mine}]
print("  other pending records of the log:", len(others), "| of them in the voided sections of the PR:", sum((int(x["blockNumber"]), int(x["receiptIndex"])) in void for x in others), "| voided records in the PR:", len(void))
# owners on Ethereum
G = collections.defaultdict(int); rows = []
for x in mine:
    o, n, froms, gaddr = eth_owner(x); G[o] += int(x["amount"])
    rows.append(dict(id=x["id"], block=int(x["blockNumber"]), gonka_owner=x["ownerAddress"], ngonka=int(x["amount"]), eth_owner=o, burn_events_matched=n, burn_gonka_address=";".join(str(a) for a in gaddr)))
    print("  ", x["id"], x["ownerAddress"], int(x["amount"]) / 1e9, "-> Ethereum owner", o, "(burn events with this block and amount:", n, ", gonka address recorded for the burn:", gaddr, ")")
print("delivered by the bridge per Ethereum owner (term G of the upgrade):", {k: v / 1e9 for k, v in G.items()})
pd.DataFrame(rows).to_csv("/out/my_upgrade_records.csv", index=False)
esc_now = F(str(g["escrow"]["now"]["gnk"])); esc_after = esc_now - F(tot, 10 ** 9)
print("escrow at the first collection:", float(esc_now), "| minus the 8 records:", float(esc_after))
# ---------- requests in flight
ids = {h.lower(): v for h, v in json.load(gzip.open(R + "gonka/bridge_request_ids.json.gz")).items()}
rq = pd.read_parquet(R + "db/bridge_requests_status.parquet"); me = json.load(gzip.open(R + "eth/wgnk_mint_events.json.gz"))["logs"]
minted = collections.Counter(x["topics"][2].lower() for x in me)
print("requests:", len(rq), "| successful:", int(rq.success.sum()), "| mint events:", len(me), "| distinct request ids in mint events:", len(minted), "| mint events block range:", min(x["block"] for x in me), max(x["block"] for x in me))
rq["txl"] = rq.tx_hash.str.lower(); rq["rid"] = rq.txl.map(lambda h: ((ids.get(h) or {}).get("request_id") or "").lower()); rq["code"] = rq.txl.map(lambda h: (ids.get(h) or {}).get("code"))
ok = rq[rq.success]
print("  successful without a request id:", int((ok.rid == "").sum()), "| success flag vs code of the id file differs:", int(((rq.code == 0) != rq.success).sum()), "| duplicate ids among successful:", int(ok.rid.duplicated().sum()))
un = ok[~ok.rid.isin(minted)].copy()
orphan = [r for r in minted if r not in set(ok.rid)]
print("  mint events without a successful request:", len(orphan), orphan[:3])
un["ngonka"] = un.gnk.map(lambda v: round(float(v) * 1e9))
KEY_TS = 1795024859
un["after_attack"] = un.block_time.map(lambda t: int(pd.Timestamp(t).timestamp()) >= KEY_TS)
per = un.groupby("signer").ngonka.sum()
print("in flight:", len(un), "requests,", un.ngonka.sum() / 1e9, "GNK,", un.signer.nunique(), "senders | after the attack start:", int(un.after_attack.sum()), "requests,", un[un.after_attack].ngonka.sum() / 1e9, "GNK")
un[["height", "block_time", "signer", "dest", "gnk", "ngonka", "txl", "rid", "after_attack"]].to_csv("/out/my_in_flight.csv", index=False)
pickle.dump({"G_upgrade": dict(G), "upgrade_total_ngonka": tot, "escrow_after": esc_after, "escrow_first": esc_now, "in_flight_per_sender": per.to_dict()}, open("/out/my_bridge.pkl", "wb"))
print("senders by amount:", sorted((v / 1e9 for v in per.values))[:8], "...")
