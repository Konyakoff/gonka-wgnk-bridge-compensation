"""Item 2: changes v0.2 -> v0.3, computed from the two registers and from my own recomputations; reasons checked per address."""
import pandas as pd, json, collections
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 46); pd.set_option("display.max_rows", 200)
W = "/data/v0.3_corrections/02_work_v0.3/"; B = "/data/v0.3_corrections/00_baseline_v0.2/"
PAY = ("gnk", "usdt", "usdc", "dai", "eth"); V = ("v1", "v2", "v3")
b = pd.read_csv(B + "registers/register_detailed.csv").set_index("payee_eth_address"); n = pd.read_csv(W + "registers/register_detailed.csv").set_index("payee_eth_address")
print("address sets identical:", set(b.index) == set(n.index), len(n), "| same order:", list(b.index) == list(n.index))
def cells(x, y, eps=0.0):
    return {(a, int(v[1]), k.upper()): (float(x.at[a, f"{v}_{k}"]), float(y.at[a, f"{v}_{k}"])) for a in y.index for v in V for k in PAY if abs(float(x.at[a, f"{v}_{k}"]) - float(y.at[a, f"{v}_{k}"])) > eps}
reg = cells(b, n); reg9 = cells(b, n, 1e-9)
ch = pd.read_csv(W + "registers/changes_vs_v0.2.csv"); why = pd.read_csv(W + "registers/change_reasons_v0.3.csv").set_index("address")
chk = {(r.payee_eth_address, int(r.option), r.currency): r for r in ch.itertuples()}
print(f"changed values between the two registers: {len(reg)} (>1e-9: {len(reg9)}) at {len({k[0] for k in reg})} addresses | changes_vs_v0.2.csv: {len(ch)} values at {ch.payee_eth_address.nunique()} addresses")
print("  in registers but not in csv:", sorted(set(reg) - set(chk)), "| in csv but not in registers:", sorted(set(chk) - set(reg)))
bad = [(k, reg[k], chk[k][4], chk[k][5]) for k in set(reg) & set(chk) if abs(reg[k][0] - chk[k][4]) > 1e-12 or abs(reg[k][1] - chk[k][5]) > 1e-12 or abs(chk[k][5] - chk[k][4] - chk[k].change) > 1e-12]
print("  was/now/change columns wrong:", len(bad), bad[:5])
print("  addresses without reason:", sorted({k[0] for k in reg} - set(why.index)), "| reasons for unchanged addresses:", sorted(set(why.index) - {k[0] for k in reg}), "| empty thesis/corrections/reason:", int(ch[["thesis", "corrections", "reason"]].isna().sum().sum() + why.isna().sum().sum()))
print("  corrections in csv:", ch.groupby("corrections").agg(values=("change", "size"), addresses=("payee_eth_address", "nunique")).to_dict("index"), "| csv vs reasons file consistent:", all(why.at[r.payee_eth_address, "corrections"] == r.corrections and why.at[r.payee_eth_address, "thesis"] == r.thesis and why.at[r.payee_eth_address, "reason"] == r.reason for r in ch.itertuples()))
# other (non-payout) columns that changed
oc = [c for c in n.columns if c in b.columns and not any(c == f"{v}_{k}" for v in V for k in PAY)]
dif = collections.Counter(); difa = collections.defaultdict(set)
for c in oc:
    x, y = b[c].reindex(n.index), n[c]
    m = ~((x == y) | (x.isna() & y.isna()))
    if m.any(): dif[c] = int(m.sum()); difa[c] = set(n.index[m])
print("other columns changed (column: rows):", dict(dif)); alla = set().union(*difa.values()) if difa else set()
print("  addresses with other-column changes not among the 19:", sorted(alla - {k[0] for k in reg}))
# my own recomputation: v0.2 vs v0.3 and the isolating scenarios
my = {t: pd.read_csv(f"/out/my_register_{t}.csv").set_index("address") for t in ("v02", "v03", "s_c15", "s_c16", "s_c15c16", "s_c20")}
mine = cells(my["v02"], my["v03"].loc[my["v02"].index.intersection(my["v03"].index)], 1e-9)
mine = {k: v for k, v in mine.items() if k[0] in n.index}
print(f"MY v0.2 -> MY v0.3: {len(mine)} values at {len({k[0] for k in mine})} addresses | same set as the registers: {set(mine) == set(reg9)} | max |my change - csv change|:", max(abs((mine[k][1] - mine[k][0]) - chk[k].change) for k in mine if k in chk))
sc = {t: {k for k in cells(my["v02"], my[t].loc[my[t].index.intersection(n.index)], 1e-9)} for t in ("s_c15", "s_c16", "s_c15c16", "s_c20")}
print("  scenario cells/addresses:", {t: (len(s), len({k[0] for k in s})) for t, s in sc.items()})
print("  C-15-only cells:", sorted(sc["s_c15"])); print("  C-16-only cells:", sorted(sc["s_c16"]))
print("  union of single-correction scenarios == all changes:", (sc["s_c15"] | sc["s_c16"] | sc["s_c20"]) == set(mine), "| overlaps:", len(sc["s_c15"] & sc["s_c20"]), len(sc["s_c16"] & sc["s_c20"]), len(sc["s_c15"] & sc["s_c16"]))
cause = {}
for k in reg:
    cause[k] = "+".join(c for c, t in (("C-15", "s_c15"), ("C-16", "s_c16"), ("C-20", "s_c20")) if k in sc[t])
wrong = [(k, cause[k], chk[k].corrections) for k in reg if k in chk and cause[k] != chk[k].corrections]
print("  cells whose stated correction differs from the cause found by my scenarios:", len(wrong), wrong[:10])
# ---- per-address analytic checks
P = {t: json.load(open(f"/out/my_params_{t}.json")) for t in ("v02", "v03")}; p_old, p_new = P["v02"]["p0"], P["v03"]["p0"]; k_old, k_new = P["v02"]["kpool"], P["v03"]["kpool"]
print(f"p0 {p_old!r} -> {p_new!r}; k_pool {k_old!r} -> {k_new!r}")
rows = []
for a in why.index:
    cs = sorted(k for k in reg if k[0] == a); corr = why.at[a, "corrections"]; note = ""; ok = None
    if corr == "C-20":
        only_gnk = all(k[2] == "GNK" for k in cs); errs = []
        for v in V:
            # formula for an address without a money loss: GNK = max(0, honest + m/p0 - credited), then not below the previous option
            def gnk(reg_, p0):
                prev = 0.0; out = {}
                for vv in V:
                    m = reg_.at[a, "m_" + vv]; g = max(0.0, reg_.at[a, "honest"] - reg_.at[a, "credited"]) if m > 0.005 else max(0.0, reg_.at[a, "honest"] + m / p0 - reg_.at[a, "credited"])
                    prev = max(prev, g); out[vv] = prev
                return out
            exp_old, exp_new = gnk(my["v02"], p_old)[v], gnk(my["v03"], p_new)[v]
            errs.append(abs((exp_new - exp_old) - (float(n.at[a, f"{v}_gnk"]) - float(b.at[a, f"{v}_gnk"]))))
        same_m = all(abs(my["v02"].at[a, "m_" + v] - my["v03"].at[a, "m_" + v]) < 1e-9 for v in V)
        ok = only_gnk and max(errs) < 1e-6 and same_m; note = f"only GNK: {only_gnk}; money balance unchanged: {same_m}; max |formula - register change| {max(errs):.1e}; m_v1 {my['v03'].at[a, 'm_v1']:.6f}"
    elif corr == "C-15":
        only = [k[1:] for k in cs] == [(2, "USDT")]; loss = my["v03"].at[a, "lp_b_loss"]
        d_reg = float(n.at[a, "v2_usdt"]) - float(b.at[a, "v2_usdt"]); phi_o, phi_n = float(b.at[a, "phi_option2"]), float(n.at[a, "phi_option2"])
        # the option-2 payout is linear in phi for a one-currency address: change = (phi_new - phi_old) * (v3 - v1)
        lin = (phi_n - phi_o) * (float(n.at[a, "v3_usdt"]) - float(n.at[a, "v1_usdt"]))
        ok = only and abs(d_reg - lin) < 1e-9 and abs(my["v02"].at[a, "lp_b_loss"] - loss) < 1e-9
        note = f"only v2 USDT: {only}; phi {phi_o:.10f} -> {phi_n:.10f} (k_pool {k_old:.10f} -> {k_new:.10f}); LP loss after warning {loss:.6f} USD unchanged; change {d_reg:.9f} vs dphi*(v3-v1) {lin:.9f}"
    elif corr == "C-16":
        lost = {k[1:]: reg[k] for k in cs}; ok = set(lost) == {(2, "USDT"), (3, "USDT")} and all(v[1] == 0.0 for v in lost.values()) and all(float(n.at[a, f"{v}_{k}"]) == 0 for v in V for k in PAY)
        note = f"lost: {lost}; net_b {float(b.at[a, 'net_b_usd']):.6f} -> {float(n.at[a, 'net_b_usd']):.6f}; all payouts now 0: {all(float(n.at[a, f'{v}_{k}']) == 0 for v in V for k in PAY)}"
    rows.append(dict(address=a, stated=corr, thesis=why.at[a, "thesis"], n_values=len(cs), cells=" ".join(f"v{k[1]}{k[2]}" for k in cs), explained=ok, note=note,
                     paid_before="/".join(str(int(bool(b.at[a, f"{v}_paid"]))) for v in V), paid_after="/".join(str(int(bool(n.at[a, f"{v}_paid"]))) for v in V),
                     d_v1=float(n.at[a, "v1_gnk"]) - float(b.at[a, "v1_gnk"]), d_v2=float(n.at[a, "v2_gnk"]) - float(b.at[a, "v2_gnk"]), d_v3=float(n.at[a, "v3_gnk"]) - float(b.at[a, "v3_gnk"])))
t = pd.DataFrame(rows); t.to_csv("/out/changes_explained.csv", index=False)
print(t[["address", "stated", "n_values", "cells", "explained", "paid_before", "paid_after", "d_v1", "d_v2", "d_v3"]].to_string())
for r in t.itertuples(): print(" ", r.address[:12], r.note)
print("UNEXPLAINED addresses:", list(t[t.explained != True].address))
c20 = t[t.stated == "C-20"]; print("C-20: addresses", len(c20), "values", int(c20.n_values.sum()), "| paid in v1/v2/v3 among them:", [int(sum(x.split('/')[i] == '1' for x in c20.paid_after)) for i in range(3)],
      "| decreased v1/v2/v3:", [int((c20[c] < -1e-9).sum()) for c in ("d_v1", "d_v2", "d_v3")], "| GNK sum change:", [round(float(c20[c].sum()), 4) for c in ("d_v1", "d_v2", "d_v3")])
# the user of the service: accounting only
u = "0xa9dc7d2ea9387b9bdfc1852c298a6e35a61089af"
print("service user", u, "net_b", float(b.at[u, "net_b_usd"]), "->", float(n.at[u, "net_b_usd"]), "| net_a", float(b.at[u, "net_a_usd"]), float(n.at[u, "net_a_usd"]), "| payouts all zero before/after:", all(float(x.at[u, f"{v}_{k}"]) == 0 for x in (b, n) for v in V for k in PAY), "| category", b.at[u, "category"], n.at[u, "category"])
# totals and recipients
for v in V:
    pb, pn = b[b[f"{v}_paid"]], n[n[f"{v}_paid"]]
    print(v, "recipients", len(pb), "->", len(pn), "| GNK", round(pb[f"{v}_gnk"].sum(), 6), "->", round(pn[f"{v}_gnk"].sum(), 6), "| USDT", round(pb[f"{v}_usdt"].sum(), 6), "->", round(pn[f"{v}_usdt"].sum(), 6), "| USDC same:", pb[f"{v}_usdc"].sum() == pn[f"{v}_usdc"].sum(), "| ETH same:", pb[f"{v}_eth"].sum() == pn[f"{v}_eth"].sum(), "| DAI:", pn[f"{v}_dai"].sum())
