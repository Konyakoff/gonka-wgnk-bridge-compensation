#!/usr/bin/env python3
"""C-27 re-check, step 2: the raw transfer log of the package (data/raw/eth/wgnk_transfers.parquet).
Independent code (pandas only to read the parquet; arithmetic in integers of value_raw). Imports nothing from the package.
Run: docker run --rm --network none -v <work-root>:/v4:ro <python-image> python /v4/05_independent_recheck_v0.4/c27/check2_raw.py"""
import datetime as dt
from collections import defaultdict
import pandas as pd

LOG = "/v4/02_work_v0.4/data/raw/eth/wgnk_transfers.parquet"
SNAP = 26443612
C = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"      # the contract added by C-27
TOKEN = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
ZERO = "0x" + "0" * 40
U = 10 ** 9
fmt = lambda n: f"{n // U}.{n % U:09d}" if n >= 0 else "-" + fmt(-n)
day = lambda t: dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

df = pd.read_parquet(LOG)
df["v"] = df["value_raw"].map(int)
df["from_addr"] = df["from_addr"].str.lower()
df["to_addr"] = df["to_addr"].str.lower()
df = df.sort_values(["block_number", "log_index"]).reset_index(drop=True)
print("log rows:", len(df), "| blocks", df.block_number.min(), "-", df.block_number.max(),
      "| duplicates of (tx_hash, log_index):", int(df.duplicated(["tx_hash", "log_index"]).sum()))
print("max |value_wgnk - value_raw/1e9|:", float((df["value_wgnk"] - df["v"] / U).abs().max()))

pre = df[df.block_number <= SNAP]
post = df[df.block_number > SNAP]

# ---------- 1. the contract of C-27
cin = pre[pre.to_addr == C]
cout = pre[pre.from_addr == C]
bal = int(cin.v.sum()) - int(cout.v.sum())
print("\n== contract", C, "up to block", SNAP)
print("transfers in:", len(cin), "sum", fmt(int(cin.v.sum())), "| transfers out:", len(cout), "sum", fmt(int(cout.v.sum())))
print("BALANCE at the snapshot from the log:", fmt(bal), "(claimed 706.899066161) ->", "PASS" if bal == 706899066161 else "FAIL")
txs = sorted(set(cin.tx_hash) | set(cout.tx_hash))
print("distinct transactions touching it:", len(txs), "| with an incoming transfer:", cin.tx_hash.nunique(), "| with an outgoing transfer:", cout.tx_hash.nunique())
print("distinct from_addr of incoming transfers:", cin.from_addr.nunique(), "| distinct to_addr of outgoing transfers:", cout.to_addr.nunique())
print("first transfer:", day(pd.concat([cin, cout]).time.min()), "block", int(pd.concat([cin, cout]).block_number.min()),
      "| last before the snapshot:", day(pd.concat([cin, cout]).time.max()), "block", int(pd.concat([cin, cout]).block_number.max()))
print("self-transfers (from = to = contract):", int(((pre.from_addr == C) & (pre.to_addr == C)).sum()))

# per transaction: net and shape
both = pd.concat([cin.assign(sgn=1), cout.assign(sgn=-1)]).sort_values(["block_number", "log_index"])
per = []
for tx, g in both.groupby("tx_hash", sort=False):
    per.append(dict(tx=tx, block=int(g.block_number.iloc[0]), time=int(g.time.iloc[0]), n_in=int((g.sgn == 1).sum()), n_out=int((g.sgn == -1).sum()),
                    v_in=int(g.v[g.sgn == 1].sum()), v_out=int(g.v[g.sgn == -1].sum())))
per = pd.DataFrame(per).sort_values(["block"]).reset_index(drop=True)
per["net"] = per.v_in - per.v_out
print("transactions by shape (n_in, n_out):", per.groupby(["n_in", "n_out"]).size().to_dict())
print("transactions with net > 0 (left a remainder):", int((per.net > 0).sum()), "| net = 0:", int((per.net == 0).sum()), "| net < 0 (drew from the balance):", int((per.net < 0).sum()))
print("sum of positive nets:", fmt(int(per.net[per.net > 0].sum())), "| sum of negative nets:", fmt(int(per.net[per.net < 0].sum())))
# running balance, transaction by transaction and log by log
run, mono_tx, min_log, run_log = 0, True, 0, 0
for n in per.net:
    if n < 0:
        mono_tx = False
    run += n
for s, v in zip(both.sgn, both.v):
    run_log += s * v
    min_log = min(min_log, run_log)
print("balance after each transaction never decreased:", mono_tx, "| minimum of the log-by-log running balance:", fmt(min_log))
# inside a transaction: does the contract ever send out before it received (i.e. pay from its own balance)?
order_bad = 0
for tx, g in both.groupby("tx_hash", sort=False):
    r = 0
    for s, v in zip(g.sgn, g.v):
        r += s * v
        if r < 0:
            order_bad += 1
            break
print("transactions where an outgoing transfer preceded the incoming one (paid from the buffer inside the tx):", order_bad)
rem = per[per.net > 0].copy()
rem["share"] = rem.net / rem.v_in
print("remainder as share of the incoming amount: min %.6f, median %.6f, max %.6f" % (rem.share.min(), rem.share.median(), rem.share.max()))
print("largest remainders (WGNK, share, block, tx):")
for r in rem.sort_values("net", ascending=False).head(8).itertuples():
    print("   ", fmt(r.net), "%.5f" % r.share, r.block, r.tx)
print("remainders by month:", {k: fmt(int(v)) for k, v in rem.groupby(rem.time.map(lambda t: day(t)[:7])).net.sum().items()})
# who sent in and who received out: are the traders' wallets the counterparties, or pools?
print("top senders to the contract (address, transfers, WGNK):")
for a, g in sorted(cin.groupby("from_addr"), key=lambda kv: -int(kv[1].v.sum()))[:6]:
    print("   ", a, len(g), fmt(int(g.v.sum())))
print("top receivers from the contract (address, transfers, WGNK):")
for a, g in sorted(cout.groupby("to_addr"), key=lambda kv: -int(kv[1].v.sum()))[:6]:
    print("   ", a, len(g), fmt(int(g.v.sum())))

# ---------- after the snapshot (information for the judgement)
pin, pout = post[post.to_addr == C], post[post.from_addr == C]
print("\n== the same contract after the snapshot (up to the end of the log, block %d)" % df.block_number.max())
print("transfers in:", len(pin), "sum", fmt(int(pin.v.sum())), "| out:", len(pout), "sum", fmt(int(pout.v.sum())), "| balance at the end of the log:", fmt(bal + int(pin.v.sum()) - int(pout.v.sum())))
pp = pd.concat([pin.assign(sgn=1), pout.assign(sgn=-1)])
if len(pp):
    nets = pp.assign(sv=pp.sgn * pp.v).groupby("tx_hash").agg(block=("block_number", "first"), net=("sv", "sum")).sort_values("block")
    print("post-snapshot transactions:", len(nets), "| with net < 0:", int((nets.net < 0).sum()), "| with net > 0:", int((nets.net > 0).sum()))
    for r in nets[nets.net < 0].itertuples():
        print("    drew:", fmt(int(r.net)), "block", r.block, r.Index)

# ---------- 2. the token contract's own address
tin, tout = pre[pre.to_addr == TOKEN], pre[pre.from_addr == TOKEN]
print("\n== token contract's own address", TOKEN, "up to the snapshot")
print("transfers in:", len(tin), "| of them from the zero address (mints):", int((tin.from_addr == ZERO).sum()), "sum", fmt(int(tin.v[tin.from_addr == ZERO].sum())),
      "| transfers out:", len(tout), "sum", fmt(int(tout.v.sum())))
for r in tin.itertuples():
    print("   ", r.block_number, day(r.time), r.from_addr, fmt(r.v), r.tx_hash)
tb = int(tin.v.sum()) - int(tout.v.sum())
print("balance at the snapshot from the log:", fmt(tb), "->", "PASS" if tb == 259500000000 and len(tin) == 5 and (tin.from_addr == ZERO).all() and len(tout) == 0 else "FAIL")
print("after the snapshot: in", len(post[post.to_addr == TOKEN]), "out", len(post[post.from_addr == TOKEN]))

# ---------- 3. supply and whole-ledger reconciliation at the snapshot
bals = defaultdict(int)
for f, t, v in zip(pre.from_addr, pre.to_addr, pre.v):
    bals[f] -= v
    bals[t] += v
supply = -bals.pop(ZERO)
neg = {a: b for a, b in bals.items() if b < 0}
print("\n== ledger at the snapshot")
print("supply (mints - burns):", fmt(supply), "| holders with balance > 0:", sum(1 for b in bals.values() if b > 0), "| negative balances:", len(neg), "| sum of balances:", fmt(sum(bals.values())))
pools = {"0x203ee836d417cf944133bbdd2c62b4bc7388c55d": "v3 pool", "0xdbc0edbced03c87a7f287f9949e01c012511f117": "v3 pool", "0x000000000004444c5dc75cb358380d2e3de08a90": "v4 PoolManager"}
for a, n in pools.items():
    print("   ", n, a, fmt(bals.get(a, 0)))
print("    C-27 contract:", fmt(bals.get(C, 0)), "| token contract:", fmt(bals.get(TOKEN, 0)))
