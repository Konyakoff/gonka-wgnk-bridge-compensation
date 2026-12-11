"""Item 6: what must not have changed, the payout-form split and consistency of the derived register files."""
import pandas as pd, json, collections, math, hashlib
from decimal import Decimal, ROUND_DOWN
W = "/data/v0.3_corrections/02_work_v0.3/"; B = "/data/v0.3_corrections/00_baseline_v0.2/"
V = ("v1", "v2", "v3"); PAY = ("gnk", "usdt", "usdc", "dai", "eth")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
print("changes_vs_v0.1.csv byte-identical:", sha(W + "registers/changes_vs_v0.1.csv") == sha(B + "registers/changes_vs_v0.1.csv"), "| change_reasons.csv byte-identical:", sha(W + "registers/change_reasons.csv") == sha(B + "registers/change_reasons.csv"))
b = pd.read_csv(B + "registers/register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address"); n = pd.read_csv(W + "registers/register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
ch = pd.read_csv(W + "registers/changes_vs_v0.2.csv"); listed = {(r.payee_eth_address, f"v{r.option}_{r.currency.lower()}") for r in ch.itertuples()}; la = set(ch.payee_eth_address)
cells = [(a, f"{v}_{k}") for a in n.index for v in V for k in PAY]
dtext = [(a, c, b.at[a, c], n.at[a, c]) for a, c in cells if (a, c) not in listed and b.at[a, c] != n.at[a, c]]
print("payout values not listed in changes_vs_v0.2.csv:", len(cells) - len(listed), "| not identical to v0.2 (as text):", len(dtext), [(a, c, x, y, float(y) - float(x)) for a, c, x, y in dtext])
ucols = [f"{v}_{u}" for v in V for u in ("gnk_ngonka", "usdt_units", "usdc_units", "dai_wei", "eth_wei", "gnk_native_ngonka", "wgnk_v2_units")]
du = [(a, c) for a in n.index for c in ucols if b.at[a, c] != n.at[a, c]]
print("minimal-unit cells changed:", len(du), "| at addresses outside the 19:", sorted({a for a, c in du} - la), "| unit cells changed whose decimal cell is not listed:", [(a, c) for a, c in du if a not in la])
p0n, p0o = 0.1427372322301924, 0.1428805236181846
mx = 0; cnt = 0
for a in n.index:
    if a in la: continue
    for v in V:
        if b.at[a, f"{v}_value_usd"] != n.at[a, f"{v}_value_usd"]:
            cnt += 1; mx = max(mx, abs((float(n.at[a, f"{v}_value_usd"]) - float(b.at[a, f"{v}_value_usd"])) - float(n.at[a, f"{v}_gnk"]) * (p0n - p0o)))
print("value_usd cells changed outside the 19 addresses:", cnt, "| max |change - gnk*(p0_new - p0_old)|:", mx)
same_cols = [c for c in n.columns if c in b.columns and (b[c].reindex(n.index) == n[c]).all()]
print("columns identical for all 1350 rows:", len(same_cols), "of", len(n.columns), "| changed:", [c for c in n.columns if c not in same_cols])
print("  descriptive columns changed:", {c: [(a, b.at[a, c], n.at[a, c]) for a in n.index if b.at[a, c] != n.at[a, c]] for c in ("net_a_usd", "net_b_usd", "phi_option2", "category", "payee_address_kind", "payee_is_contract", "traded_after_warning", "honest_wgnk", "b0_wallet_wgnk", "b0_pending_burn_wgnk", "lp_wgnk_before", "gonka_address", "gnk_native_gonka_address") if c not in same_cols})
# ---- payout form split in minimal units
bad = []; rule_bad = []; nn = 0
def bu(x, dec=9, keep=9):
    s = (Decimal(repr(float(x))) * 10 ** keep); u = int(s.to_integral_value(rounding=ROUND_DOWN)); noise = 4096 * math.ulp(float(x)) * 10 ** keep
    if noise < 0.01 and float(u + 1 - s) <= noise: u += 1
    return u * 10 ** (dec - keep)
for a in n.index:
    pend = int(bu(n.at[a, "b0_pending_burn_wgnk"])); held = int(bu(n.at[a, "b0_wallet_wgnk"])) + int(bu(n.at[a, "lp_wgnk_before"]))
    for v in V:
        tot, w2, nat = int(n.at[a, f"{v}_gnk_ngonka"]), int(n.at[a, f"{v}_wgnk_v2_units"]), int(n.at[a, f"{v}_gnk_native_ngonka"]); nn += 1
        if w2 + nat != tot or w2 < 0 or nat < 0: bad.append((a, v, tot, w2, nat))
        # rule P-2: only held -> all WGNK v2; only pending -> all native; both -> split by composition (native part cut down)
        if pend == 0 and nat != 0: rule_bad.append((a, v, "native without a pending burn"))
        elif pend > 0 and held == 0 and w2 != 0: rule_bad.append((a, v, "WGNK v2 although nothing was held"))
        elif pend > 0 and held > 0 and tot > 0:
            exp = tot * pend // (pend + held)
            if abs(nat - exp) > 1: rule_bad.append((a, v, f"split {nat} vs expected {exp}"))
        if abs(float(n.at[a, f"{v}_wgnk_v2"]) + float(n.at[a, f"{v}_gnk_native"]) - float(n.at[a, f"{v}_gnk"])) > 1e-9: rule_bad.append((a, v, "decimal columns do not add up"))
print("payout form split WGNK v2 + native GNK = GNK total in minimal units: rows x options checked:", nn, "| broken:", len(bad), bad[:3], "| rule deviations:", len(rule_bad), rule_bad[:5])
print("  rows with a native part:", {v: int((n[f"{v}_gnk_native_ngonka"].map(int) > 0).sum()) for v in V}, "| native totals (ngonka):", {v: sum(n[f"{v}_gnk_native_ngonka"].map(int)) for v in V}, "| paid rows only:", {v: sum(n.loc[n[f"{v}_paid"] == "True", f"{v}_gnk_native_ngonka"].map(int)) for v in V})
# units vs decimal columns (rounded down, the package's own noise rule re-implemented)
ub = []
for a in n.index:
    for v in V:
        for k, u, dec, keep in (("eth", "eth_wei", 18, 9), ("dai", "dai_wei", 18, 9), ("usdc", "usdc_units", 6, 6), ("usdt", "usdt_units", 6, 6), ("gnk", "gnk_ngonka", 9, 9)):
            x = float(n.at[a, f"{v}_{k}"]); un = int(n.at[a, f"{v}_{u}"]); fl = int((Decimal(repr(x)) * 10 ** keep).to_integral_value(rounding=ROUND_DOWN)) * 10 ** (dec - keep)
            if un not in (fl, fl + 10 ** (dec - keep)) or un != bu(x, dec, keep): ub.append((a, v, k, x, un, fl))
print("unit cells vs decimal cells (floor, or one unit up for binary noise):", 1350 * 15, "| inconsistent:", len(ub), ub[:3])
# ---- derived files
for v in V:
    o = pd.read_csv(W + f"registers/option_{v[1]}_payouts.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address"); x = n[n[f"{v}_paid"] == "True"]
    okset = set(o.index) == set(x.index); m = 0
    for col, rc in (("wgnk_v2_units", f"{v}_wgnk_v2_units"), ("usdt_units", f"{v}_usdt_units"), ("usdc_units", f"{v}_usdc_units"), ("eth_wei", f"{v}_eth_wei"), ("gnk_native_ngonka", f"{v}_gnk_native_ngonka"), ("wgnk_v2", f"{v}_wgnk_v2"), ("usdt", f"{v}_usdt"), ("usdc", f"{v}_usdc"), ("eth", f"{v}_eth"), ("gnk_native", f"{v}_gnk_native"), ("value_usd", f"{v}_value_usd")):
        m += int((o[col] != x.loc[o.index, rc]).sum()) if okset else -1
    ob = pd.read_csv(B + f"registers/option_{v[1]}_payouts.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
    cc = [c for c in o.columns if c not in ("rank", "value_usd")]; chg = {a for a in set(o.index) & set(ob.index) if any(o.at[a, c] != ob.at[a, c] for c in cc)}
    print(f"option_{v[1]}_payouts.csv: rows {len(o)} == paid rows {len(x)}: {okset} | cells differing from register_detailed: {m} | vs baseline: added {sorted(set(o.index) - set(ob.index))} removed {sorted(set(ob.index) - set(o.index))} changed (not counting rank/value_usd) {len(chg)} of them outside the 19: {sorted(chg - la)} | no attacker: {not (set(o.index) & {'0x6650a1cb0c3b970a0e4ced26984fe06db7844d80', '0xde356f654e9b6ebcc7e3af869e5168885293434a'})} | dai column absent or zero: {'dai' not in o.columns or (o.dai.astype(float) == 0).all()}")
r = pd.read_csv(W + "registers/register.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address"); rb = pd.read_csv(B + "registers/register.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
m = max(abs(float(r.at[a, f"option{v[1]}_{k}"]) - float(n.at[a, f"{v}_{k}"])) for a in r.index for v in V for k in PAY + ("wgnk_v2", "gnk_native"))
chg = {a for a in r.index if a in rb.index and any(r.at[a, c] != rb.at[a, c] for c in r.columns)}
print("register.csv: rows", len(r), "| same addresses as register_detailed:", set(r.index) == set(n.index), "| max |value - register_detailed| (rounded file):", m, "| rows changed vs baseline:", len(chg), "outside the 19:", sorted(chg - la))
lo = pd.read_csv(W + "registers/below_payout_threshold.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address"); lob = pd.read_csv(B + "registers/below_payout_threshold.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
unpaid_pos = {a for a in n.index if not any(n.at[a, f"{v}_paid"] == "True" for v in V) and any(float(n.at[a, f"{v}_{k}"]) > 0 for v in V for k in PAY)}
print("below_payout_threshold.csv:", len(lob), "->", len(lo), "| added:", sorted(set(lo.index) - set(lob.index)), "removed:", sorted(set(lob.index) - set(lo.index)), "| equals 'not paid in any option but a non-zero amount' from the register:", set(lo.index) == unpaid_pos, len(unpaid_pos), "| total value v3 USD:", round(sum(float(x) for x in lo.v3_value_usd), 4), "| rows changed besides value:", sorted(a for a in set(lo.index) & set(lob.index) if any(lo.at[a, c] != lob.at[a, c] for c in lo.columns if c != "v3_value_usd")))
cn = pd.read_csv(W + "registers/contract_payee_notes.csv", dtype=str, keep_default_na=False); cb = pd.read_csv(B + "registers/contract_payee_notes.csv", dtype=str, keep_default_na=False)
lines_n = open(W + "registers/contract_payee_notes.csv").read().splitlines(); lines_b = open(B + "registers/contract_payee_notes.csv").read().splitlines()
rem = [l for l in lines_b if l not in lines_n]; add = [l for l in lines_n if l not in lines_b]
print("contract_payee_notes.csv:", len(cb), "->", len(cn), "rows | removed lines:", len(rem), [l.split(",")[0] for l in rem], "| added lines:", len(add), "| order of the rest kept:", [l for l in lines_b if l in lines_n] == lines_n)
contracts_paid = {a for a in n.index if n.at[a, "payee_is_contract"] == "True" and any(n.at[a, f"{v}_paid"] == "True" for v in V)}
print("  contract payees paid in any option (register):", len(contracts_paid), "| equal to the notes list:", contracts_paid == set(cn.payee_eth_address), "| payee_is_contract filled for every paid row:", all(n.at[a, "payee_is_contract"] in ("True", "False") for a in n.index if any(n.at[a, f"{v}_paid"] == "True" for v in V)),
      "| rows with empty kind:", int((n.payee_address_kind == "").sum()), "all unpaid:", all(not any(n.at[a, f"{v}_paid"] == "True" for v in V) for a in n.index[n.payee_address_kind == ""]), "| baseline empty kind:", int((b.payee_address_kind == "").sum()))
cpm = pd.read_csv(W + "model/critique/contract_payees.csv", dtype=str, keep_default_na=False); print("  model/critique/contract_payees.csv rows:", len(cpm), "| same set as notes:", set(cpm.payee_eth_address) == set(cn.payee_eth_address))
# model tables vs register
pt = pd.read_csv(W + "model/payees.csv").set_index("entity"); vt = pd.read_csv(W + "model/variants.csv").set_index("entity")
m1 = max(abs(float(pt.at[a, f"{v}_pay_{k}"]) - float(n.at[a, f"{v}_{k}"])) for a in n.index for v in V for k in PAY)
print("model/payees.csv: rows", len(pt), "| same addresses:", set(pt.index) == set(n.index), "| max |pay - register|:", m1, "| model/variants.csv rows (owners):", len(vt), "| sum over owners == sum over payees (v3 gnk):", abs(vt.v3_pay_gnk.sum() - pt.v3_pay_gnk.sum()) < 1e-6)
S = json.load(open(W + "model/summary_three_options.json")); print("summary counts:", S["counts"], "| checks:", {k: (v if not isinstance(v, (dict, list)) else "…") for k, v in S["checks"].items()})
