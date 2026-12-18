"""Finishing step: (1) the payout-cell view (address x option x 5 currencies, base units) and the paid flags;
(2) amounts changed against the published v0.3, by my own computation, against registers/changes_vs_v0.3.csv;
(3) R4 and R3 effects at the addresses concerned (rc1 -> my rc2); (4) the two info columns; (5) USD value of the
base-unit differences. Reads only my pickles and the registers (no model code)."""
import pickle, json, collections
from fractions import Fraction as F
import pandas as pd
mine = pickle.load(open("/out/my_register.pkl", "rb")); P = pickle.load(open("/out/my_payout_rc2.pkl", "rb")); P0 = P["P0"]; ETH = P["ETH_NOW"]
REG = "/repo/registers/"; V03 = "<v0.3-dir>/registers/"; RC1 = "<earlier-build-dir>/registers/"
OPT = ("v1", "v2", "v3"); CUR = (("GNK", "gnk", "gnk_ngonka", 9), ("USDT", "USDT", "usdt_units", 6), ("USDC", "USDC", "usdc_units", 6), ("DAI", "DAI", "dai_wei", 18), ("ETH", "ETH", "eth_wei", 18))
rd = lambda p: pd.read_csv(p + "register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
pkg, v03, rc1 = rd(REG), rd(V03), rd(RC1)
# ---- (1) payout-cell view
bad = []; nflag = badflag = 0
for a in pkg.index:
    for v in OPT:
        for name, k, col, dec in CUR:
            x, y = int(pkg.loc[a, f"{v}_{col}"]), mine[a]["calc"][v]["units"][k]
            if x != y: bad.append((a, v, name, x, y, (y - x) / 10 ** dec))
        nflag += 1; badflag += pkg.loc[a, f"{v}_paid"] != str(mine[a]["calc"][v]["paid"])
print("payout-cell view: addresses", len(pkg), "| cells", len(pkg) * 15, "| differing", len(bad), "| paid flags", nflag, "differing", badflag)
usd = collections.defaultdict(F)
for a, v, name, x, y, d in bad:
    u = F(y - x, 10 ** 9) * P0 if name == "GNK" else F(y - x, 10 ** 6)
    usd[v] += u; print(f"   {a} {v} {name}: package {x} mine {y} diff {float(d):+.9f} = {float(u):+.9f} USD")
print("   sum of differences per option, USD (GNK part at p0):", {v: float(u) for v, u in usd.items()})
mx = max(abs(d) for *_, name, x, y, d in bad if name == "GNK"); print("   largest GNK difference:", float(mx), "WGNK =", float(F(mx) * P0), "USD at p0")
# ---- (2) changes against v0.3 (payouts: amount if paid, else 0; base units)
def pay(t, a, v, col, src):
    if src == "mine":
        d = mine.get(a); return d["calc"][v]["units"][col] if d and d["active"] and d["calc"][v]["paid"] else 0
    if a not in t.index or t.loc[a, f"{v}_paid"] != "True": return 0
    return int(t.loc[a, f"{v}_{col}"])
addrs = sorted(set(v03.index) | {a for a, d in mine.items() if d["active"]})
ch = {}
for a in addrs:
    for i, v in enumerate(OPT, 1):
        for name, k, col, dec in CUR:
            o = pay(v03, a, v, col, "v03"); n = pay(None, a, v, k, "mine")
            if o != n: ch[(a, str(i), name)] = (o, n, dec)
cf = pd.read_csv(REG + "changes_vs_v0.3.csv", dtype=str, keep_default_na=False)
fk = {(r.payee_eth_address, r.option, r.currency): r for r in cf.itertuples()}
LPF = {"0x17202376885264105471e8d443786bd6d49ec112", "0x20e63816e5704a2c05f7fc7cccd056dd554d7583", "0x244186297b43ba43c92d68efe78c04170fbc0b10", "0x6c07e00cc3847b687fbde78baa184c5098116c51", "0x94f54486593069fd969737889f957b4b8be4fbfb"}
noise = {key for key in ch if key[0] in LPF and abs(ch[key][1] - ch[key][0]) <= 1000}
real = set(ch) - noise
print("changes vs v0.3, mine (base units):", len(ch), "cells at", len({k[0] for k in ch}), "addresses | of them base-unit noise at the five liquidity providers:", len(noise), "| others:", len(real), "at", len({k[0] for k in real}), "addresses")
print("   package file:", len(fk), "rows at", len({k[0] for k in fk}), "addresses | only mine (not noise):", sorted(real - set(fk)), "| only in the file:", sorted(set(fk) - set(ch)))
vb = 0
for key in sorted(real & set(fk)):
    o, n, dec = ch[key]; r = fk[key]
    if abs(float(r[4]) - o / 10 ** dec) >= 10 ** -min(dec, 9) or abs(float(r[5]) - n / 10 ** dec) >= 10 ** -min(dec, 9): vb += 1; print("   value differs", key, r[4], r[5], o, n)
print("   values of the common rows (the file keeps full decimals, the units are floored; tolerance below one base unit): differing", vb)
print("   currencies changed:", dict(collections.Counter(k[2] for k in real)), "| corrections in the file:", dict(collections.Counter(r.corrections for r in cf.itertuples())))
# ---- (3) R4 and R3 effects (rc1 -> my rc2), money in USD at the ETH price of the valuation
def money(t, a, v):
    if t is None:
        d = mine[a]["calc"][v]; return float(d["money"]), float(d["pay"]["gnk"]), d["paid"]
    if a not in t.index: return 0.0, 0.0, False
    r = t.loc[a]; return float(r[f"{v}_usdt"]) + float(r[f"{v}_usdc"]) + float(r[f"{v}_dai"]) + float(r[f"{v}_eth"]) * float(ETH), float(r[f"{v}_gnk"]), r[f"{v}_paid"] == "True"
for lab, a in (("seller of 264.27 WGNK", "0x1e215ecf2a1237796cf0bf04ac7382d088ad0275"), ("LP in range of the pool of the sale", "0xd9a22cd1c6f1520e51340e0a9505b9640d97fa3d"),
               ("LP of the pool of the sale, out of range", "0x30d87c1cea2d9fe92e80b66b636985ad339abf83"), ("LP 0x17202376", "0x17202376885264105471e8d443786bd6d49ec112"), ("LP 0x20e63816", "0x20e63816e5704a2c05f7fc7cccd056dd554d7583"),
               ("sender of 5 WGNK", "0x24e5085cd1e003e3282ff528e33b4e2236dc18f6"), ("receiver of 5 WGNK", "0xab089864088fa535008955228f5300ac3debcd28"),
               ("R3 contract", "0x0faeb60e1b406c2f84454f169a2512a5792e1aa8"), ("R3 multisig", "0xffc41198cac84a5dc43aa5b641f9105ee98bf56c"), ("R3 contract", "0xead01808c8b8271f0a150cafee9a9e65dc79d4f1"), ("R3 key", "0xa45a2e929c6d07419ac2b52fa656528f132fe613")):
    print(f"  {lab:42} {a[:10]}", " | ".join(f"{v}: money rc1 {money(rc1, a, v)[0]:.6f} -> mine {money(None, a, v)[0] if a in mine else 0:.6f} (pkg {money(pkg, a, v)[0]:.6f}), GNK rc1 {money(rc1, a, v)[1]:.9f} -> mine {money(None, a, v)[1] if a in mine else 0:.9f}, paid {money(None, a, v)[2] if a in mine else None}" for v in OPT))
    if a in mine: print(f"      category {mine[a]['category']} phi2 {float(mine[a]['phi2']):.6f} net_b {float(mine[a]['net_b']):.6f} | rc1 phi2 {rc1.loc[a, 'phi_option2'] if a in rc1.index else '-'} pkg phi2 {pkg.loc[a, 'phi_option2'] if a in pkg.index else '-'}")
# total effect R4 per option (rc1 -> mine, all addresses, money + GNK at p0) over the R4 addresses only is in the report; overall by option:
for v in OPT:
    tot = 0.0
    for a in ("0x1e215ecf2a1237796cf0bf04ac7382d088ad0275", "0xd9a22cd1c6f1520e51340e0a9505b9640d97fa3d", "0x30d87c1cea2d9fe92e80b66b636985ad339abf83", "0x17202376885264105471e8d443786bd6d49ec112", "0x20e63816e5704a2c05f7fc7cccd056dd554d7583"):
        tot += money(None, a, v)[0] - money(rc1, a, v)[0]
    print("  R4 money change at the five addresses,", v, round(tot, 6), "USD")
# ---- (4) info columns: the pool row and its two beneficiaries
c = "0xd0162a989355b507f696feec3b835f073fe092d3"; d = P["out"][c]
print("pool row 0xd0162a98 in my computation: category", d["category"], "| phi2", float(d["phi2"]), "| net_b", float(d["net_b"]), "| has_b", d["has_b"], "| k_pool of option 2", float(P["kpool"]) if not isinstance(P["kpool"], dict) else {k: float(x) for k, x in P["kpool"].items()})
for b in ("0x57fb054732068abc075e72b26b8ace60c1d28dcf", "0x74eb970cb623634168904a92ca4c54d2d25a6e64"):
    m = mine[b]; print("  ", b[:10], "own row:", not m.get("new_by_rule", False), "| my category", m["category"], "| pkg", pkg.loc[b, "category"], "| amounts equal in all options:", all(int(pkg.loc[b, f"{v}_{col}"]) == m["calc"][v]["units"][k] for v in OPT for name, k, col, dec in CUR))
json.dump({"bad_cells": [list(map(str, x)) for x in bad], "changes_total": len(ch), "changes_noise": len(noise), "changes_real": len(real), "changes_real_addresses": len({k[0] for k in real}),
           "changes_total_addresses": len({k[0] for k in ch}), "file_rows": len(fk), "file_addresses": len({k[0] for k in fk}), "only_mine": len(real - set(fk)), "only_file": len(set(fk) - set(ch)), "value_diff": vb,
           "cells": len(pkg) * 15, "cells_bad": len(bad), "flags": nflag, "flags_bad": badflag, "addresses": len(pkg)}, open("/out/x7_numbers.json", "w"))
