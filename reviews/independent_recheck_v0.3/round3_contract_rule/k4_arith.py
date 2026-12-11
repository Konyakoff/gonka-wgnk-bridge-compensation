#!/usr/bin/env python3
"""k4: arithmetic of the contract rule (C-21). Runs in Docker without network:
docker run --rm --network none -v <v0.3_corrections>:/v3:ro -v <c21>:/out <python-image> python /out/k4_arith.py
Register before the rule = /out/before_register_detailed.csv (git show 801700e:registers/register_detailed.csv)."""
import json, math, sys
from decimal import Decimal, ROUND_DOWN
from fractions import Fraction
import pandas as pd
sys.dont_write_bytecode = True
pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_colwidth", 60)

PKG, OUT = "/v3/02_work_v0.3", "/out"
V, CUR = ("v1", "v2", "v3"), ("gnk", "usdt", "usdc", "dai", "eth")
UNITS = {"gnk": ("gnk_ngonka", 9), "usdt": ("usdt_units", 6), "usdc": ("usdc_units", 6), "dai": ("dai_wei", 18), "eth": ("eth_wei", 18)}
P0 = 0.1427372322301924
ko = []
def check(name, ok, detail=""):
    print(("OK   " if ok else "FAIL ") + name + (" | " + str(detail) if detail != "" else ""))
    if not ok:
        ko.append(name)

rd = lambda p: pd.read_csv(p, dtype={c: str for v in V for c in [f"{v}_{u}" for u, _ in UNITS.values()] + [f"{v}_gnk_native_ngonka", f"{v}_wgnk_v2_units"]})
old = rd(f"{OUT}/before_register_detailed.csv").set_index("payee_eth_address")
new = rd(f"{PKG}/registers/register_detailed.csv").set_index("payee_eth_address")
notes = pd.read_csv(f"{PKG}/registers/contract_payee_notes.csv").set_index("payee_eth_address")
bens = pd.read_csv(f"{PKG}/registers/contract_beneficiaries.csv", dtype=str)
cp = pd.read_csv(f"{PKG}/model/critique/contract_payees.csv").set_index("payee_eth_address")
summ = json.load(open(f"{PKG}/model/summary_three_options.json"))
print("rows before/after:", len(old), len(new), "| only before:", sorted(set(old.index) - set(new.index)), "| only after:", sorted(set(new.index) - set(old.index)))
contracts = set(notes.index)
ben_set = set(bens["beneficiary_eth_address"])
print("contracts in notes:", len(contracts), notes["decision"].value_counts().to_dict(), "| beneficiaries:", sorted(ben_set))

# ── (a) everybody else is unchanged ─────────────────────────────────────────
print("\n=== (a) addresses that are neither one of the 27 contracts nor a beneficiary ===")
others = [a for a in old.index if a not in contracts and a not in ben_set]
check("a0: every such address of the old register is in the new one", all(a in new.index for a in others), len(others))
common_cols = [c for c in old.columns if c in new.columns]
num_cols = [f"{v}_{k}" for v in V for k in CUR] + [f"{v}_value_usd" for v in V] + [f"{v}_{k}" for v in V for k in ("gnk_native", "wgnk_v2")]
unit_cols = [f"{v}_{u}" for v in V for u, _ in UNITS.values()] + [f"{v}_{k}" for v in V for k in ("gnk_native_ngonka", "wgnk_v2_units")]
o, n = old.loc[others], new.loc[others]
mx = max(float((o[c].astype(float) - n[c].astype(float)).abs().max()) for c in num_cols)
check("a1: amount columns of the three options equal to 1e-9", mx <= 1e-9, f"max |diff| = {mx:.3e} over {len(others)} addresses x {len(num_cols)} columns")
nu = sum(int((o[c].fillna('0') != n[c].fillna('0')).sum()) for c in unit_cols)
check("a2: base-unit columns exactly equal", nu == 0, f"{nu} differing cells over {len(unit_cols)} columns")
diffcols = {}
for c in common_cols:
    if c in num_cols or c in unit_cols:
        continue
    a_, b_ = o[c], n[c]
    if a_.dtype.kind == "f" or b_.dtype.kind == "f":
        d = ~(((a_.astype(float) - b_.astype(float)).abs() <= 1e-9) | (a_.isna() & b_.isna()))
    else:
        d = ~((a_.astype(str) == b_.astype(str)))
    if d.any():
        diffcols[c] = int(d.sum())
check("a3: every other common column (category, paid flags, kind, balances…) unchanged", not diffcols, diffcols)
for c in diffcols:
    d = o[c].astype(str) != n[c].astype(str)
    print("   ", c, pd.DataFrame({"old": o.loc[d, c], "new": n.loc[d, c]}).head(12).to_string().replace("\n", "\n    "))
check("a4: new columns empty for them (contract_decision empty, via_contract_wgnk = 0)", bool((n["contract_decision"].fillna("") == "").all() and (n["via_contract_wgnk"].astype(float) == 0).all()))

# ── (b) not paid / pay_beneficiaries contracts ──────────────────────────────
print("\n=== (b) contracts with decisions not_paid and pay_beneficiaries ===")
zeroed = [a for a in notes.index if notes.at[a, "decision"] in ("not_paid", "pay_beneficiaries")]
miss = [a for a in zeroed if a not in new.index or a not in old.index]
check("b0: all of them are in both registers", not miss, miss)
allz = all(float(new.at[a, c]) == 0 for a in zeroed for c in num_cols) and all(str(new.at[a, c]) == "0" for a in zeroed for c in unit_cols)
check("b1: every amount and unit column is zero now", allz, f"{len(zeroed)} contracts")
check("b2: not one of them is flagged paid", not any(bool(new.at[a, f"{v}_paid"]) for a in zeroed for v in V))
mxb = 0.0
for a in zeroed:
    for v in V:
        for k, name in (("gnk", "wgnk_v2"), ("usdt", "usdt"), ("usdc", "usdc"), ("eth", "eth")):
            mxb = max(mxb, abs(float(old.at[a, f"{v}_{k}"]) - float(cp.at[a, f"{v}_{name}"])))
        mxb = max(mxb, abs(float(old.at[a, f"{v}_dai"])))
check("b3: amounts before the rule = model/critique/contract_payees.csv (and DAI = 0)", mxb <= 1e-9, f"max |diff| = {mxb:.3e}")
check("b3a: for these contracts GNK was all WGNK v2 before (no native part)", all(float(old.at[a, f"{v}_gnk_native"]) == 0 for a in zeroed for v in V))
check("b4: contract_decision in the register = notes", all(new.at[a, "contract_decision"] == notes.at[a, "decision"] for a in notes.index if a in new.index and a in old.index or a in zeroed),
      new.loc[[a for a in notes.index if a in new.index], "contract_decision"].value_counts().to_dict())
payc = [a for a in notes.index if notes.at[a, "decision"] == "pay_contract"]
mxp = max(abs(float(old.at[a, c]) - float(new.at[a, c])) for a in payc if a in old.index for c in num_cols)
check("b5: pay_contract rows that were in the register before keep every amount", mxp <= 1e-9, f"{sum(a in old.index for a in payc)} of {len(payc)} rows, max |diff| = {mxp:.3e}")
check("b6: units of pay_contract rows unchanged", all(str(old.at[a, c]) == str(new.at[a, c]) for a in payc if a in old.index for c in unit_cols))
check("b7: contract_payees.csv lists exactly the addresses of the notes", set(cp.index) == set(notes.index), len(cp))
check("b8: decision/reason in contract_payees.csv = notes", all(cp.at[a, "decision"] == notes.at[a, "decision"] and cp.at[a, "reason"] == notes.at[a, "reason"] for a in notes.index))
print("    before-rule amounts of the not-paid contracts (float sums):")
tot_np = {}
for dec in ("not_paid", "pay_beneficiaries", "pay_contract"):
    g = [a for a in notes.index if notes.at[a, "decision"] == dec and a in old.index]
    tot_np[dec] = {f"{v}_{k}": float(sum(float(old.at[a, f"{v}_{k}"]) for a in g)) for v in V for k in CUR}
    print("   ", dec, len(g), {k: round(x, 9) for k, x in tot_np[dec].items() if x})
    sm = summ["contract_rule"]["by_decision"][dec]
    check(f"b9[{dec}]: sums = summary contract_rule.by_decision", sm["contracts"] == len(g) and all(abs(sm[f"{v}_{k}"] - tot_np[dec][f"{v}_{k}"]) <= 1e-9 for v in V for k in CUR if k != "dai"))
print("    not-paid contracts: paid flags BEFORE the rule:", {v: int(sum(bool(old.at[a, f'{v}_paid']) for a in zeroed)) for v in V}, "of", len(zeroed))
for reason, g in notes[notes["decision"] == "not_paid"].groupby("reason"):
    s_ = {f"{v}_{k}": float(sum(float(old.at[a, f"{v}_{k}"]) for a in g.index)) for v in V for k in CUR if k != "dai"}
    sm = summ["contract_rule"]["not_paid_by_reason"][reason]
    check(f"b10[{reason}]: sums = summary not_paid_by_reason", sm["contracts"] == len(g) and all(abs(sm[k] - s_[k]) <= 1e-9 for k in s_), {k: round(x, 6) for k, x in s_.items() if x})

# ── (c) beneficiaries ───────────────────────────────────────────────────────
print("\n=== (c) beneficiaries: own amount before + contract amount x share ===")
def units_down(x, keep, dec):
    """independent rounding down: exact decimal of repr(x), cut to `keep` decimals (no noise lifting)."""
    if not x > 0:
        return 0
    return int(Decimal(repr(float(x))).scaleb(keep).to_integral_value(rounding=ROUND_DOWN)) * 10 ** (dec - keep)
KEEP = {"gnk": 9, "usdt": 6, "usdc": 6, "dai": 9, "eth": 9}
rem = {f"{v}_{k}": 0.0 for v in V for k in CUR}
exp = {}
for c, g in bens.groupby("contract_eth_address"):
    tot_share = Fraction(0)
    for b in g.itertuples(index=False):
        sh = Fraction(int(b.share_numerator), int(b.share_denominator))
        tot_share += sh
        for v in V:
            for k in CUR:
                exp[(b.beneficiary_eth_address, v, k)] = exp.get((b.beneficiary_eth_address, v, k), 0.0) + float(old.at[c, f"{v}_{k}"]) * float(sh)
    for v in V:
        for k in CUR:
            rem[f"{v}_{k}"] += float(old.at[c, f"{v}_{k}"]) * float(1 - tot_share)
    print(f"    {c}: shares add up to {float(tot_share):.15f} (1 - sum = {float(1 - tot_share):.3e})")
mxc, rows, unit_bad = 0.0, [], []
for a in sorted(ben_set):
    for v in V:
        for k in CUR:
            was = float(old.at[a, f"{v}_{k}"]) if a in old.index else 0.0
            add = exp.get((a, v, k), 0.0)
            now = float(new.at[a, f"{v}_{k}"])
            mxc = max(mxc, abs(was + add - now))
            ucol, dec = UNITS[k]
            u_now = int(new.at[a, f"{v}_{ucol}"])
            u_exp = units_down(was + add, KEEP[k], dec)
            if u_now != u_exp:
                unit_bad.append((a, v, k, u_now, u_exp))
            if add or was:
                rows.append({"beneficiary": a[:10], "opt": v, "cur": k, "before": was, "added": add, "now": now, "units_now": u_now, "units_expected(floor)": u_exp})
print(pd.DataFrame(rows).to_string(index=False))
check("c1: new = old + contract x share, floats, every option and currency", mxc <= 1e-9, f"max |diff| = {mxc:.3e}")
check("c2: base units = floor(new amount)", not unit_bad, unit_bad)
for a in sorted(ben_set):
    print("   ", a, "category", old.at[a, "category"] if a in old.index else "(not in the register before)", "->", new.at[a, "category"], "| kind:", new.at[a, "payee_address_kind"],
          "| via_contract_wgnk", new.at[a, "via_contract_wgnk"], "| paid before:", [bool(old.at[a, f"{v}_paid"]) for v in V] if a in old.index else None, "now:", [bool(new.at[a, f"{v}_paid"]) for v in V],
          "| net_a_usd", new.at[a, "net_a_usd"], "net_b_usd", new.at[a, "net_b_usd"])
    if a in old.index:
        other = [c for c in common_cols if c not in num_cols and c not in unit_cols and str(old.at[a, c]) != str(new.at[a, c])]
        print("        other columns changed:", {c: (old.at[a, c], new.at[a, c]) for c in other})
print("    undistributed remainder (float):", {k: x for k, x in rem.items() if x})
un = summ["contract_rule"]["unassigned"]
check("c3: remainder = summary contract_rule.unassigned", all(abs(un.get(f"{v}_unassigned_{k}", 0.0) - rem[f"{v}_{k}"]) <= 1e-12 for v in V for k in CUR), un)
# base units: what the contract would have got vs what the beneficiaries get
for c, g in bens.groupby("contract_eth_address"):
    for v in V:
        for k in ("gnk", "usdt"):
            ucol, dec = UNITS[k]
            cu = int(old.at[c, f"{v}_{ucol}"])
            got = sum(int(new.at[b, f"{v}_{ucol}"]) - (int(old.at[b, f"{v}_{ucol}"]) if b in old.index else 0) for b in g["beneficiary_eth_address"])
            print(f"    units {c[:10]} {v} {k}: contract before {cu}, beneficiaries' increase {got}, not distributed {cu - got} base units")

# ── (d) totals ──────────────────────────────────────────────────────────────
print("\n=== (d) totals ===")
pt = pd.read_csv(f"{PKG}/registers/parameters_and_totals.csv").set_index("parameter")["value"]
pf = pd.read_csv(f"{PKG}/registers/payout_form_summary.csv")
bsum = json.load(open(f"{OUT}/before_summary_three_options.json"))
for v in V:
    po, pn = old[old[f"{v}_paid"]], new[new[f"{v}_paid"]]
    check(f"d1[{v}]: recipients now = {len(pn)} = summary = parameters", len(pn) == summ["variants"][v]["recipients"] == int(float(pt[f"{v}_recipients"])), f"before {len(po)} (summary before_contract_rule {summ['before_contract_rule'][v]['recipients']}, summary at 801700e {bsum['variants'][v]['recipients']})")
    gone_paid = [a for a in zeroed if bool(old.at[a, f"{v}_paid"])]
    came = [a for a in pn.index if a not in po.index]
    left = [a for a in po.index if a not in pn.index]
    check(f"d2[{v}]: recipients before - not-paid contracts paid before + new = now", len(po) - len(gone_paid) + len(came) == len(pn) and set(left) == set(gone_paid),
          f"{len(po)} - {len(gone_paid)} + {len(came)} = {len(pn)}; new: {[a[:10] for a in came]}; left besides contracts: {[a for a in left if a not in gone_paid]}")
    for k in CUR:
        before = float(po[f"{v}_{k}"].astype(float).sum())
        after = float(pn[f"{v}_{k}"].astype(float).sum())
        np_paid = sum(float(old.at[a, f"{v}_{k}"]) for a in notes.index[notes["decision"] == "not_paid"] if bool(old.at[a, f"{v}_paid"]))
        r_ = rem[f"{v}_{k}"]
        # amounts of rows that were below the threshold before or after are outside the totals: track them explicitly
        thr = 0.0
        for a in set(po.index) ^ set(pn.index):
            if a in zeroed:
                continue
            thr += (float(new.at[a, f"{v}_{k}"]) if a in pn.index else 0.0) - (float(old.at[a, f"{v}_{k}"]) if a in po.index else 0.0)
        # beneficiaries' additions that went to rows paid now, from contracts that were not flagged paid before, etc.
        added_paid = sum(exp.get((a, v, k), 0.0) for a in ben_set if a in pn.index)
        zero_paid_before = sum(float(old.at[a, f"{v}_{k}"]) for a in zeroed if bool(old.at[a, f"{v}_paid"]))
        own_new = sum((float(old.at[a, f"{v}_{k}"]) if a in old.index else 0.0) for a in ben_set if a in pn.index and a not in po.index)
        model = before - zero_paid_before + added_paid + own_new
        tot = summ["variants"][v]["totals"][k]
        ok = abs(after - model) <= 1e-6 and abs(after - tot) <= 1e-6 and abs(after - float(pt[f"{v}_total_{k}"])) <= 1e-6
        check(f"d3[{v} {k}]: sum now = before - contracts taken out + paid to beneficiaries = summary = parameters", ok,
              f"before {before:.9f} now {after:.9f} diff {after - before:+.9f} | not paid {np_paid:.9f} remainder {r_:.3e} | before - not_paid - remainder = {before - np_paid - r_:.9f} (diff to now {after - (before - np_paid - r_):+.3e})")
    w2, nat = float(pn[f"{v}_wgnk_v2"].sum()), float(pn[f"{v}_gnk_native"].sum())
    check(f"d4[{v}]: WGNK v2 / native totals = parameters = payout_form_summary", abs(w2 - float(pt[f"{v}_total_wgnk_v2"])) <= 1e-6 and abs(nat - float(pt[f"{v}_total_gnk_native"])) <= 1e-6, f"{w2:.9f} / {nat:.9f}")
    n_ = int(v[1])
    for form, col in (("WGNK v2", "wgnk_v2"), ("native GNK (burned before the attack, not delivered)", "gnk_native"), ("USDT", "usdt"), ("USDC", "usdc"), ("ETH", "eth")):
        r = pf[(pf["option"] == n_) & (pf["form"] == form)].iloc[0]
        check(f"d5[{v} {form[:10]}]: payout_form_summary", int(r["recipients"]) == int((pn[f"{v}_{col}"] > 0).sum()) and abs(float(r["total"]) - float(pn[f"{v}_{col}"].sum())) <= 1e-6, f"{int(r['recipients'])} / {float(r['total']):.6f}")
    check(f"d6[{v}]: summary before_contract_rule.recipients = paid rows of the register at 801700e", summ["before_contract_rule"][v]["recipients"] == len(po))
    check(f"d7[{v}]: summary before_contract_rule.cost_usd vs cost in the summary of 801700e", abs(summ["before_contract_rule"][v]["cost_usd"] - bsum["variants"][v]["cost_usd"]) <= 1e-6,
          f"{summ['before_contract_rule'][v]['cost_usd']:.6f} vs {bsum['variants'][v]['cost_usd']:.6f}")
check("d8: summary conservation_max_diff small", summ["contract_rule"]["conservation_max_diff"] < 1e-6, summ["contract_rule"]["conservation_max_diff"])

# ── (e) lists agree with the detailed register ──────────────────────────────
print("\n=== (e) per-option lists, register.csv, WGNK v2 + native = GNK ===")
for v in V:
    n_ = int(v[1])
    lst = pd.read_csv(f"{PKG}/registers/option_{n_}_payouts.csv", dtype={c: str for c in ("wgnk_v2_units", "usdt_units", "usdc_units", "eth_wei", "gnk_native_ngonka")}).set_index("payee_eth_address")
    pn = new[new[f"{v}_paid"]]
    ok = set(lst.index) == set(pn.index) and len(lst) == len(pn)
    mxe = 0.0
    if ok:
        for col in ("wgnk_v2", "usdt", "usdc", "eth", "gnk_native", "value_usd"):
            mxe = max(mxe, float((lst[col].astype(float) - pn.loc[lst.index, f"{v}_{col}"].astype(float)).abs().max()))
        ub = sum(int((lst[c].fillna("0") != pn.loc[lst.index, f"{v}_{c}"].fillna("0")).sum()) for c in ("wgnk_v2_units", "usdt_units", "usdc_units", "eth_wei", "gnk_native_ngonka"))
        kb = int((lst["payee_address_kind"].fillna("") != pn.loc[lst.index, "payee_address_kind"].fillna("")).sum())
    check(f"e1[{v}]: option_{n_}_payouts.csv = paid rows of the detailed register", ok and mxe <= 1e-9 and ub == 0 and kb == 0, f"{len(lst)} rows, max |diff| {mxe:.2e}, unit cells differing {ub if ok else '-'}")
    check(f"e1a[{v}]: no not-paid contract in the list; contract kinds in the list", not (set(lst.index) & set(zeroed)), lst["payee_address_kind"].value_counts().to_dict())
    bad = [(a, int(new.at[a, f"{v}_wgnk_v2_units"]), int(new.at[a, f"{v}_gnk_native_ngonka"]), int(new.at[a, f"{v}_gnk_ngonka"])) for a in new.index
           if int(new.at[a, f"{v}_wgnk_v2_units"]) + int(new.at[a, f"{v}_gnk_native_ngonka"]) != int(new.at[a, f"{v}_gnk_ngonka"])]
    check(f"e2[{v}]: WGNK v2 units + native units = GNK units for every row", not bad, f"{len(new)} rows; " + str(bad[:3]))
    mf = float((new[f"{v}_wgnk_v2"] + new[f"{v}_gnk_native"] - new[f"{v}_gnk"]).abs().max())
    check(f"e3[{v}]: the same in floats", mf <= 1e-9, f"{mf:.2e}")
simple = pd.read_csv(f"{PKG}/registers/register.csv").set_index("payee_eth_address")
anyp = new[new["v1_paid"] | new["v2_paid"] | new["v3_paid"]]
ok = set(simple.index) == set(anyp.index)
mxs = 0.0
if ok:
    for v in V:
        for k, dd in (("gnk", 6), ("usdt", 6), ("usdc", 6), ("dai", 6), ("eth", 9), ("wgnk_v2", 6), ("gnk_native", 6)):
            mxs = max(mxs, float((simple[f"option{v[1]}_{k}"] - anyp.loc[simple.index, f"{v}_{k}"].astype(float).round(dd)).abs().max()))
check("e4: register.csv = rows paid in any option, amounts rounded", ok and mxs <= 1e-9, f"{len(simple)} rows, max |diff| {mxs:.2e}")
check("e5: register.csv has no not-paid contract", not (set(simple.index) & set(zeroed)))
# values in register.csv for options where the row is not paid
leak = [(a, v) for a in simple.index for v in V if not bool(new.at[a, f"{v}_paid"]) and any(abs(float(simple.at[a, f"option{v[1]}_{k}"])) > 0 for k in ("gnk", "usdt", "usdc", "eth"))]
print("    register.csv rows with a non-zero amount in an option where the row is not flagged paid:", len(leak), leak[:5])
low = pd.read_csv(f"{PKG}/registers/below_payout_threshold.csv")
print("    below_payout_threshold.csv rows:", len(low), "| contracts of the notes in it:", sorted(set(low['payee_eth_address']) & contracts))

# ── (f) changes vs v0.2 ─────────────────────────────────────────────────────
print("\n=== (f) changes_vs_v0.2.csv ===")
v02 = pd.read_csv("/v3/00_baseline_v0.2/registers/register_detailed.csv").set_index("payee_eth_address")
ch = pd.read_csv(f"{PKG}/registers/changes_vs_v0.2.csv").rename(columns={"v0.2": "was", "v0.3": "now"})
chb = pd.read_csv(f"{OUT}/before_changes_vs_v0.2.csv").rename(columns={"v0.2": "was", "v0.3": "now"})
cells = {}
for a in sorted(set(v02.index) | set(new.index)):
    for v in V:
        for k in CUR:
            was = float(v02.at[a, f"{v}_{k}"]) if a in v02.index else 0.0
            now = float(new.at[a, f"{v}_{k}"]) if a in new.index else 0.0
            if abs(was - now) > 1e-9:
                cells[(a, int(v[1]), k.upper())] = (was, now)
listed = {(r.payee_eth_address, int(r.option), r.currency): (float(r.was), float(r.now), r.corrections, r.reason) for r in ch.itertuples(index=False)}
check("f1: my set of differing cells (|diff| > 1e-9) = the listed set", set(cells) == set(listed), f"mine {len(cells)}, listed {len(listed)}, addresses {len({k[0] for k in cells})}; only mine {sorted(set(cells) - set(listed))[:5]}; only listed {sorted(set(listed) - set(cells))[:5]}")
mxf = max(max(abs(cells[k][0] - listed[k][0]), abs(cells[k][1] - listed[k][1])) for k in set(cells) & set(listed))
check("f2: listed old/new values = the two registers", mxf <= 1e-12, f"{mxf:.2e}")
check("f3: every listed cell has corrections and a reason", bool(ch["corrections"].notna().all() and ch["reason"].notna().all() and (ch["reason"].str.len() > 20).all()))
tiny = {}
for a in sorted(set(v02.index) | set(new.index)):
    for v in V:
        for k in CUR:
            was = float(v02.at[a, f"{v}_{k}"]) if a in v02.index else 0.0
            now = float(new.at[a, f"{v}_{k}"]) if a in new.index else 0.0
            if was != now and abs(was - now) <= 1e-9:
                tiny[(a, v, k)] = now - was
print(f"    cells that differ by less than 1e-9 (float noise, not listed): {len(tiny)}; max |diff| {max(map(abs, tiny.values())) if tiny else 0:.2e}")
# base units against v0.2: are there unit cells that changed although the float cell is 'unchanged'?
unit_changed_unlisted = []
for a in sorted(set(v02.index) & set(new.index)):
    for v in V:
        for k in CUR:
            ucol, _ = UNITS[k]
            if str(v02.at[a, f"{v}_{ucol}"]) != str(new.at[a, f"{v}_{ucol}"]) and (a, int(v[1]), k.upper()) not in listed:
                unit_changed_unlisted.append((a, v, k, v02.at[a, f"{v}_{ucol}"], new.at[a, f"{v}_{ucol}"]))
check("f4: no base-unit cell differs from v0.2 without being listed", not unit_changed_unlisted, unit_changed_unlisted[:5])
print("    by corrections: cells / addresses")
print(ch.groupby("corrections").agg(cells=("change", "size"), addresses=("payee_eth_address", "nunique"), sum_change=("change", "sum")).to_string().replace("\n", "\n    "))
print("    C-21 by currency (sum of change):")
print(ch[ch["corrections"] == "C-21"].groupby(["option", "currency"]).agg(cells=("change", "size"), change=("change", "sum")).to_string().replace("\n", "\n    "))
print("    at 801700e: cells", len(chb), "addresses", chb["payee_eth_address"].nunique(), chb.groupby("corrections").agg(cells=("change", "size"), addresses=("payee_eth_address", "nunique")).to_dict())
kb = {(r.payee_eth_address, int(r.option), r.currency): (float(r.was), float(r.now), r.corrections, r.reason, r.thesis) for r in chb.itertuples(index=False)}
kn = {(r.payee_eth_address, int(r.option), r.currency): (float(r.was), float(r.now), r.corrections, r.reason, r.thesis) for r in ch.itertuples(index=False)}
gone, changed_rows = [], []
for k_, val in kb.items():
    if k_ not in kn:
        gone.append(k_)
    elif kn[k_] != val:
        changed_rows.append((k_, val[:3], kn[k_][:3]))
print("    rows of 801700e missing now:", gone)
print("    rows of 801700e whose values/correction/reason changed:", len(changed_rows))
for x in changed_rows:
    print("      ", x, "| address decision:", notes.at[x[0][0], "decision"] if x[0][0] in notes.index else ("beneficiary" if x[0][0] in ben_set else "-"))
check("f5: every row of 801700e (C-15/C-16/C-20) is still there with the same numbers and reason, except not-paid contracts/beneficiaries",
      all(k_[0] in contracts or k_[0] in ben_set for k_ in gone) and all(x[0][0] in contracts or x[0][0] in ben_set for x in changed_rows))
newrows = [k_ for k_ in kn if k_ not in kb]
print("    new rows since 801700e:", len(newrows), "| corrections:", pd.Series([kn[k_][2] for k_ in newrows]).value_counts().to_dict(), "| addresses:", len({k_[0] for k_ in newrows}))
notc21 = [k_ for k_ in newrows if k_[0] not in contracts and k_[0] not in ben_set]
check("f6: every new row belongs to a contract of the notes or to a beneficiary", not notc21, notc21[:5])
c21 = ch[ch["corrections"].str.contains("C-21")]
print("    C-21 addresses:", c21["payee_eth_address"].nunique(), "| of them contracts zeroed:", len(set(c21["payee_eth_address"]) & set(zeroed)), "| beneficiaries:", len(set(c21["payee_eth_address"]) & ben_set))
mixed = sorted(a for a in set(c21["payee_eth_address"]) if a in set(chb["payee_eth_address"]))
print("    addresses that had a change before the rule (C-15/16/20) and are now C-21:", [(a, sorted(set(chb.loc[chb['payee_eth_address'] == a, 'corrections']))) for a in mixed])
zero_not_listed = [a for a in zeroed if a not in set(ch["payee_eth_address"])]
print("    zeroed contracts not in changes_vs_v0.2 (nothing in v0.2 either?):", [(a, {f'{v}_{k}': float(v02.at[a, f'{v}_{k}']) for v in V for k in CUR if a in v02.index and float(v02.at[a, f'{v}_{k}'])}) for a in zero_not_listed])
# v0.2 value of a not-paid contract vs value at 801700e: the listed change mixes C-20 (p0) and C-21 where they differ
mix = []
for a in zeroed:
    for v in V:
        for k in CUR:
            if a in v02.index and abs(float(v02.at[a, f"{v}_{k}"]) - float(old.at[a, f"{v}_{k}"])) > 1e-9:
                mix.append((a, v, k, float(v02.at[a, f"{v}_{k}"]), float(old.at[a, f"{v}_{k}"])))
print("    zeroed contracts whose amount at 801700e differed from v0.2 (another correction is hidden under C-21):", mix)

print("\nFAILED:", ko if ko else "none")
