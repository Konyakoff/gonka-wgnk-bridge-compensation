#!/usr/bin/env python3
"""C-27 re-check, step 1: register files of 96e64ff vs HEAD (b2ff076) as multisets of rows.
Independent code: standard library only, reads the package through `git show`, imports nothing from it."""
import csv, io, subprocess, sys
from collections import Counter
from decimal import Decimal as D

REPO = "<work-root>/02_work_v0.4"
OLD, NEW = "96e64ff", "b2ff076"
ADDR = "0x9008d19f58aabd9ed0d60971565aa8510560ab41"
AMT = D("706.899066161")


def load(rev, path):
    txt = subprocess.run(["git", "-C", REPO, "show", f"{rev}:{path}"], check=True, capture_output=True).stdout.decode("utf-8")
    rows = list(csv.reader(io.StringIO(txt)))
    return rows[0], rows[1:]


def head_is(rev):
    return subprocess.run(["git", "-C", REPO, "rev-parse", "--short", rev], check=True, capture_output=True).stdout.decode().strip()


print("HEAD =", head_is("HEAD"), "| parent of HEAD =", head_is("HEAD~1"))
print("worktree dirty lines:", len(subprocess.run(["git", "-C", REPO, "status", "--porcelain"], capture_output=True).stdout.decode().splitlines()))

FILES = ["registers/register_detailed.csv", "registers/register.csv", "registers/option_1_payouts.csv",
         "registers/option_2_payouts.csv", "registers/option_3_payouts.csv", "registers/below_payout_threshold.csv",
         "registers/changes_vs_v0.3.csv", "registers/change_reasons_v0.4.csv", "registers/contract_payee_notes.csv"]
ok_all = True
new_rows = {}
for f in FILES:
    ho, ro = load(OLD, f)
    hn, rn = load(NEW, f)
    drop = [i for i, c in enumerate(hn) if c == "rank"]
    strip = lambda r: tuple(v for i, v in enumerate(r) if i not in drop)
    co, cn = Counter(map(strip, ro)), Counter(map(strip, rn))
    added = list((cn - co).elements())
    removed = list((co - cn).elements())
    same_header = ho == hn
    print(f"\n== {f}: header same={same_header}; rows {len(ro)} -> {len(rn)}; added {len(added)}, removed {len(removed)} (exact string compare, rank ignored)")
    acol = hn.index("payee_eth_address") if "payee_eth_address" in hn else hn.index("address")
    acol_s = acol - sum(1 for d in drop if d < acol)
    for r in added:
        print("   + ", r[acol_s], "|", ",".join(r)[:160])
    for r in removed:
        print("   - ", r[acol_s], "|", ",".join(r)[:160])
    new_rows[f] = (hn, [r for r in rn if r[acol] == ADDR])
    # order check: is the old order (minus nothing) preserved?
    order_same = [strip(r) for r in ro] == [strip(r) for r in rn if strip(r) in co]
    print("   order of the old rows preserved:", order_same)
    # rank column sanity
    if drop:
        ranks = [int(r[drop[0]]) for r in rn]
        print("   rank is 1..N without gaps:", ranks == list(range(1, len(rn) + 1)))
    expect_added = {"registers/below_payout_threshold.csv": 0, "registers/changes_vs_v0.3.csv": 3}.get(f, 1)
    good = same_header and len(removed) == 0 and len(added) == expect_added and all(r[acol_s] == ADDR for r in added)
    # duplicates of the address
    print("   rows with the address in new file:", len(new_rows[f][1]), "| in old file:", sum(1 for r in ro if r[acol] == ADDR))
    print("   RESULT:", "PASS" if good else "FAIL")
    ok_all &= good

# --- the new rows in detail
print("\n== new row in register_detailed.csv")
h, rr = new_rows["registers/register_detailed.csv"]
d = dict(zip(h, rr[0]))
for k, v in d.items():
    print(f"   {k} = {v}")
chk = []
for v in ("v1", "v2", "v3"):
    chk += [D(d[f"{v}_gnk"]) == AMT, D(d[f"{v}_wgnk_v2"]) == AMT, d[f"{v}_wgnk_v2_units"] == "706899066161", d[f"{v}_paid"] == "True",
            D(d[f"{v}_usdt"]) == 0, D(d[f"{v}_usdc"]) == 0, D(d[f"{v}_dai"]) == 0, D(d[f"{v}_eth"]) == 0, D(d[f"{v}_gnk_native"]) == 0]
chk += [d["category"] == "holder", D(d["b0_wallet_wgnk"]) == AMT, d["payee_is_contract"] == "True", d["contract_decision"] == "pay_contract"]
print("   detailed-row checks all true:", all(chk), chk.count(False), "false")
ok_all &= all(chk)

print("\n== new row in register.csv")
h, rr = new_rows["registers/register.csv"]
d = dict(zip(h, rr[0]))
print("  ", d)
R6 = D("706.899066")   # register.csv prints GNK rounded to 6 decimals (checked below for every row)
chk = [D(d[f"option{n}_gnk"]) == R6 and D(d[f"option{n}_wgnk_v2"]) == R6 and D(d[f"option{n}_gnk_native"]) == 0
       and D(d[f"option{n}_usdt"]) == 0 and D(d[f"option{n}_usdc"]) == 0 and D(d[f"option{n}_eth"]) == 0 for n in (1, 2, 3)] + [d["category"] == "holder"]
print("   checks:", chk)
ok_all &= all(chk)

# register.csv: is 6-decimal rounding the convention of the whole file, and does each row equal the detailed row rounded?
hh, allr = load(NEW, "registers/register.csv")
ixr = {c: i for i, c in enumerate(hh)}
maxdec = max(len(r[ixr[f"option{n}_wgnk_v2"]].split(".")[1]) if "." in r[ixr[f"option{n}_wgnk_v2"]] else 0 for r in allr for n in (1, 2, 3))
hd, alld = load(NEW, "registers/register_detailed.csv")
ixd = {c: i for i, c in enumerate(hd)}
det = {r[ixd["payee_eth_address"]]: r for r in alld}
bad = 0
for r in allr:
    dr = det[r[ixr["payee_eth_address"]]]
    for n in (1, 2, 3):
        if abs(D(r[ixr[f"option{n}_wgnk_v2"]]) - D(dr[ixd[f"v{n}_wgnk_v2"]])) > D("0.0000005000001"):
            bad += 1
print(f"   register.csv: max decimals of optionN_wgnk_v2 over all rows = {maxdec}; rows deviating from register_detailed by more than rounding: {bad}")
ok_all &= maxdec == 6 and bad == 0

# order: are the rows that changed places only rows with equal sort values?
def order_report(f, key_cols):
    ho, ro = load(OLD, f); hn, rn = load(NEW, f)
    ix = {c: i for i, c in enumerate(hn)}
    a = ix.get("payee_eth_address")
    oo = [r[a] for r in ro]; nn = [r[a] for r in rn if r[a] != ADDR]
    moved = [x for x, y in zip(oo, nn) if x != y]
    keys_n = [tuple(float(r[ix[c]]) for c in key_cols) for r in rn]
    sorted_ok = all(keys_n[i] >= keys_n[i + 1] for i in range(len(keys_n) - 1))
    # within equal keys: ascending address?
    tie_ok = all(not (keys_n[i] == keys_n[i + 1]) or rn[i][a] < rn[i + 1][a] for i in range(len(rn) - 1))
    ko = {r[a]: tuple(float(r[ix[c]]) for c in key_cols) for r in ro}
    # every moved address must share its key with another row
    from collections import Counter as C
    cnt = C(ko.values())
    lone = [x for x in set(moved) if cnt[ko[x]] < 2]
    print(f"   {f}: positions that differ {len(moved)}; file sorted by {key_cols} descending: {sorted_ok}; ties by address ascending: {tie_ok}; moved rows without an equal-valued neighbour: {len(lone)}")
    return sorted_ok and not lone
print("\n== order of rows")
ok_all &= order_report("registers/register_detailed.csv", ["v3_value_usd"])
ok_all &= order_report("registers/below_payout_threshold.csv", ["v3_value_usd"])
order_report("registers/register.csv", ["option3_gnk"])

for n in (1, 2, 3):
    f = f"registers/option_{n}_payouts.csv"
    h, rr = new_rows[f]
    d = dict(zip(h, rr[0]))
    good = (D(d["wgnk_v2"]) == AMT and d["wgnk_v2_units"] == "706899066161" and D(d["usdt"]) == 0 and D(d["usdc"]) == 0
            and D(d["eth"]) == 0 and D(d["gnk_native"]) == 0 and d["category"] == "holder")
    print(f"\n== new row in option_{n}_payouts.csv: rank {d['rank']}, wgnk_v2 {d['wgnk_v2']}, units {d['wgnk_v2_units']}, kind {d['payee_address_kind']}, value_usd {d['value_usd']} ->", "PASS" if good else "FAIL")
    ok_all &= good

# --- totals from the payout lists
print("\n== totals recomputed from the payout lists (Decimal sums of the printed values)")
tot = {}
for rev in (OLD, NEW):
    for n in (1, 2, 3):
        h, rows = load(rev, f"registers/option_{n}_payouts.csv")
        ix = {c: i for i, c in enumerate(h)}
        s = {c: sum(D(r[ix[c]]) for r in rows) for c in ("wgnk_v2", "gnk_native", "usdt", "usdc", "eth")}
        units = sum(int(r[ix["wgnk_v2_units"]]) for r in rows)
        ngonka = sum(int(r[ix["gnk_native_ngonka"]]) for r in rows)
        addrs = [r[ix["payee_eth_address"]] for r in rows]
        tot[rev, n] = dict(rows=len(rows), uniq=len(set(addrs)), gnk=s["wgnk_v2"] + s["gnk_native"], units=units, ngonka=ngonka, **s)
        print(f"   {rev} option {n}: rows {len(rows)} (unique addresses {len(set(addrs))}); wgnk_v2 {s['wgnk_v2']}; gnk_native {s['gnk_native']}; GNK total {s['wgnk_v2'] + s['gnk_native']}; units {units}; usdt {s['usdt']}; usdc {s['usdc']}; eth {s['eth']}")
exp_rows = {1: (945, 946), 2: (984, 985), 3: (992, 993)}
for n in (1, 2, 3):
    o, w = tot[OLD, n], tot[NEW, n]
    good = ((o["rows"], w["rows"]) == exp_rows[n] and w["gnk"] - o["gnk"] == AMT and w["units"] - o["units"] == 706899066161
            and all(w[c] == o[c] for c in ("gnk_native", "usdt", "usdc", "eth")) and w["ngonka"] == o["ngonka"])
    print(f"   option {n}: recipients {o['rows']} -> {w['rows']}; dGNK = {w['gnk'] - o['gnk']}; d units = {w['units'] - o['units']}; other currencies unchanged ->", "PASS" if good else "FAIL")
    ok_all &= good

# --- parameters_and_totals.csv vs my totals
print("\n== registers/parameters_and_totals.csv: which parameters changed, and do the printed totals agree with my sums")
po = dict(load(OLD, "registers/parameters_and_totals.csv")[1])
pn = dict(load(NEW, "registers/parameters_and_totals.csv")[1])
print("   parameters added/removed:", sorted(set(pn) ^ set(po)))
for k in pn:
    if po.get(k) != pn[k]:
        try:
            dlt = D(pn[k]) - D(po[k])
        except Exception:
            dlt = "n/a"
        print(f"   changed: {k}: {po.get(k)} -> {pn[k]} (delta {dlt})")
for n in (1, 2, 3):
    w = tot[NEW, n]
    print(f"   option {n}: file recipients {pn[f'v{n}_recipients']} vs mine {w['rows']}; file total_gnk {pn[f'v{n}_total_gnk']} vs mine {w['gnk']} (diff {D(pn[f'v{n}_total_gnk']) - w['gnk']}); file wgnk_v2 {pn[f'v{n}_total_wgnk_v2']} vs mine {w['wgnk_v2']}")
    for c in ("usdt", "usdc", "eth"):
        print(f"       {c}: file {pn[f'v{n}_total_{c}']} vs mine {w[c]} (diff {D(pn[f'v{n}_total_{c}']) - w[c]})")
p0 = D(pn["p0_usd_per_wgnk"])
print("   706.899066161 * p0 =", AMT * p0, "USD; top-up delta v1 =", D(pn["v1_protocol_top_up_usd"]) - D(po["v1_protocol_top_up_usd"]))

# --- payout lists vs register_detailed: each paid row is the detailed row
print("\n== cross-check: payout lists vs register_detailed.csv (HEAD)")
h, rows = load(NEW, "registers/register_detailed.csv")
ix = {c: i for i, c in enumerate(h)}
for n in (1, 2, 3):
    paid = {r[ix["payee_eth_address"]]: r for r in rows if r[ix[f"v{n}_paid"]] == "True"}
    hp, rp = load(NEW, f"registers/option_{n}_payouts.csv")
    ip = {c: i for i, c in enumerate(hp)}
    lst = {r[ip["payee_eth_address"]]: r for r in rp}
    mism = sum(1 for a in lst if a in paid and (paid[a][ix[f"v{n}_wgnk_v2"]] != lst[a][ip["wgnk_v2"]] or paid[a][ix[f"v{n}_usdt"]] != lst[a][ip["usdt"]]))
    print(f"   option {n}: paid rows in detailed {len(paid)}, rows in list {len(lst)}, same address set {set(paid) == set(lst)}, value mismatches {mism}")
    ok_all &= set(paid) == set(lst) and mism == 0

# --- changes file rows
print("\n== changes_vs_v0.3.csv: rows of the address")
h, rr = new_rows["registers/changes_vs_v0.3.csv"]
for r in rr:
    print("  ", r[:8])
good = (len(rr) == 3 and sorted(r[1] for r in rr) == ["1", "2", "3"] and all(r[2] == "GNK" and D(r[3]) == 0 and D(r[4]) == AMT and D(r[5]) == AMT and r[6] == "D-22" and r[7] == "C-27" for r in rr))
print("   RESULT:", "PASS" if good else "FAIL")
ok_all &= good
h, rr = new_rows["registers/change_reasons_v0.4.csv"]
print("\n== change_reasons_v0.4.csv row:", rr)
good = len(rr) == 1 and rr[0][1] == "D-22" and rr[0][2] == "C-27"
print("   RESULT:", "PASS" if good else "FAIL"); ok_all &= good
h, rr = new_rows["registers/contract_payee_notes.csv"]
d = dict(zip(h, rr[0]))
print("\n== contract_payee_notes.csv row:"); [print(f"   {k}: {v}") for k, v in d.items()]
good = len(rr) == 1 and d["decision"] == "pay_contract" and d["reason"] == "holder_of_record"
print("   RESULT:", "PASS" if good else "FAIL"); ok_all &= good

# --- v0.3 baseline: the address must be absent there, and changes file must agree with baseline for it
import os
base = "<work-root>/00_baseline_v0.3/registers"
print("\n== baseline v0.3: occurrences of the address in registers/*.csv")
for fn in sorted(os.listdir(base)):
    if fn.endswith(".csv"):
        with open(os.path.join(base, fn), encoding="utf-8") as fh:
            c = sum(1 for line in fh if ADDR in line.lower())
        if c:
            print("   ", fn, c)
print("   (no lines above = absent in every CSV of the baseline registers)")

print("\nOVERALL STEP 1:", "PASS" if ok_all else "FAIL")
