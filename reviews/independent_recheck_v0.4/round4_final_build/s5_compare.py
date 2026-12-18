"""Step 5: my register (s4_payout.py) against the package registers, cell by cell -> cells_register.csv (+ pickle of my table).
Base units are compared as integers; decimal columns within 1e-6; flags and labels exactly."""
import sys, os, json, gzip, collections, pickle, csv, math; sys.path.insert(0, "/out")
from fractions import Fraction as F
from decimal import Decimal
import pandas as pd
P = pickle.load(open("/out/my_payout_rc2.pkl", "rb")); out, P0, ETH_NOW, notes = P["out"], P["P0"], P["ETH_NOW"], P["notes"]
REG = "/repo/registers/"
OPT = ("v1", "v2", "v3"); CUR = ("USDT", "USDC", "DAI", "ETH")
UNIT = {"gnk": ("gnk_ngonka", 9, 9), "USDT": ("usdt_units", 6, 6), "USDC": ("usdc_units", 6, 6), "DAI": ("dai_wei", 18, 9), "ETH": ("eth_wei", 18, 9)}
def units(x, dec, keep): return int(x * 10 ** keep) * 10 ** (dec - keep) if x > 0 else 0
cells = []
def cell(section, key, column, option, pkg, mine, equal, note=""):
    cells.append(dict(section=section, address=key, column=column, option=option, package_value=pkg, my_value=mine, equal=bool(equal), note=note))
def num_eq(a, b, tol=1e-6): return abs(float(a) - float(b)) <= tol
# ---------------- my table
mine = {}
for a, d in out.items():
    r = dict(d); r["calc"] = {}
    for v in OPT:
        pay = d["pay"][v]; money = sum((pay[k] * (ETH_NOW if k == "ETH" else 1) for k in CUR), F(0))
        paid = (not d["is_hacker"]) and (pay["gnk"] * P0 >= F(1, 100) or money > F(1, 100))
        pend_open = max(F(0), d["pending"] - d["G_upgrade"]); held = d["b0_wallet"] + d["lp_w"] + d["via_wgnk"]
        share = (pend_open / (pend_open + held)) if (pend_open > 0 and held > 0) else (F(1) if pend_open > 0 else F(0))
        u = {k: units(pay[k], UNIT[k][1], UNIT[k][2]) for k in pay}
        nat_u = units(pay["gnk"] * share, 9, 9); w2_u = u["gnk"] - nat_u
        r["calc"][v] = dict(pay=pay, money=money, paid=paid, value=pay["gnk"] * P0 + money, units=u, nat_units=nat_u, w2_units=w2_u, nat=pay["gnk"] * share, w2=pay["gnk"] * (1 - share))
    mine[a] = r
pickle.dump(mine, open("/out/my_register.pkl", "wb"))
reg = pd.read_csv(REG + "register_detailed.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
act = {a for a, d in mine.items() if d["active"]}
print("register rows:", len(reg), "| my active addresses:", len(act), "| only in the register:", sorted(set(reg.index) - act), "| only mine:", sorted(act - set(reg.index)))
for a in sorted(act - set(reg.index)):
    d = mine[a]; print("   only mine:", a, "b0", float(d["b0_wallet"]), "lp", float(d["lp_w"]), "pend", float(d["pending"]), "G", float(d["G"]), {v: {k: float(x) for k, x in d["calc"][v]["pay"].items() if x} for v in OPT})
allz = lambda d: all(x == 0 for v in OPT for x in d["calc"][v]["pay"].values())
# ---------------- register_detailed.csv
stat = collections.Counter(); maxd = 0.0
ZERO_ROW = None
for a in sorted(set(reg.index) | act):
    inreg = a in reg.index; d = mine.get(a)
    if not inreg:
        if allz(d): stat["rows only mine, all amounts zero (not a register row by the package's listing rule)"] += 1; continue
        for v in OPT:
            for k in ("gnk",) + CUR:
                cell("register_detailed", a, UNIT[k][0], v, "", d["calc"][v]["units"][k], d["calc"][v]["units"][k] == 0, "row missing in the register")
        continue
    row = reg.loc[a]
    if d is None:
        for v in OPT:
            for k in ("gnk",) + CUR: cell("register_detailed", a, UNIT[k][0], v, row[f"{v}_{UNIT[k][0]}"], "", int(row[f"{v}_{UNIT[k][0]}"]) == 0, "row missing in my table")
        continue
    for v in OPT:
        c = d["calc"][v]
        for k in ("gnk",) + CUR:
            col = f"{v}_{k.lower()}"; x = float(row[col]); y = float(c["pay"][k]); maxd = max(maxd, abs(x - y))
            cell("register_detailed", a, k.lower(), v, row[col], repr(y), num_eq(x, y))
            ucol = UNIT[k][0]; cell("register_detailed", a, ucol, v, row[f"{v}_{ucol}"], c["units"][k], int(row[f"{v}_{ucol}"]) == c["units"][k])
        cell("register_detailed", a, "wgnk_v2_units", v, row[f"{v}_wgnk_v2_units"], c["w2_units"], int(row[f"{v}_wgnk_v2_units"]) == c["w2_units"])
        cell("register_detailed", a, "gnk_native_ngonka", v, row[f"{v}_gnk_native_ngonka"], c["nat_units"], int(row[f"{v}_gnk_native_ngonka"]) == c["nat_units"])
        cell("register_detailed", a, "wgnk_v2", v, row[f"{v}_wgnk_v2"], repr(float(c["w2"])), num_eq(row[f"{v}_wgnk_v2"], c["w2"]))
        cell("register_detailed", a, "gnk_native", v, row[f"{v}_gnk_native"], repr(float(c["nat"])), num_eq(row[f"{v}_gnk_native"], c["nat"]))
        cell("register_detailed", a, "value_usd", v, row[f"{v}_value_usd"], repr(float(c["value"])), num_eq(row[f"{v}_value_usd"], c["value"]))
        cell("register_detailed", a, "paid", v, row[f"{v}_paid"], str(c["paid"]), row[f"{v}_paid"] == str(c["paid"]))
    for col, key in (("b0_wallet_wgnk", "b0_wallet"), ("b0_pending_burn_wgnk", "pending"), ("lp_wgnk_before", "lp_w"), ("honest_wgnk", "honest"), ("net_a_usd", "net_a"), ("net_b_usd", "net_b"),
                     ("phi_option2", "phi2"), ("bridge_delivered_gnk", "G"), ("via_contract_wgnk", "via_wgnk")):
        cell("register_detailed_info", a, col, "", row[col], repr(float(d[key])), num_eq(row[col], d[key]))
    cell("register_detailed_info", a, "category", "", row["category"], d["category"], row["category"] == d["category"])
    cell("register_detailed_info", a, "traded_after_warning", "", row["traded_after_warning"], str(d["has_b"]), row["traded_after_warning"] == str(d["has_b"]))
    cell("register_detailed_info", a, "owner_group", "", row["owner_group"], d["owner"], row["owner_group"] == d["owner"])
    cell("register_detailed_info", a, "group_size", "", row["group_size"], d["n_addr"], int(row["group_size"]) == d["n_addr"])
    dec = notes.get(a, {}).get("decision", "")
    cell("register_detailed_info", a, "contract_decision", "", row["contract_decision"], dec, row["contract_decision"] == dec)
    gn = row["gnk_native_gonka_address"]; cell("register_detailed_info", a, "gnk_native_gonka_address (empty when no native part)", "", gn, "", (gn == "") == all(d["calc"][v]["nat_units"] == 0 for v in OPT))
print("register_detailed: largest difference of a decimal amount:", maxd, stat)
# ---------------- payout lists
for i, v in enumerate(OPT, 1):
    pl = pd.read_csv(REG + f"option_{i}_payouts.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
    paid = {a for a, d in mine.items() if d["calc"][v]["paid"]}
    cell("payout_list", f"option {i}", "number of rows", v, len(pl), len(paid), len(pl) == len(paid))
    cell("payout_list", f"option {i}", "set of addresses (only in the list | only mine)", v, ";".join(sorted(set(pl.index) - paid)), ";".join(sorted(paid - set(pl.index))), set(pl.index) == paid)
    for a in sorted(set(pl.index) & paid):
        c = mine[a]["calc"][v]; row = pl.loc[a]
        for col, val in (("wgnk_v2_units", c["w2_units"]), ("usdt_units", c["units"]["USDT"]), ("usdc_units", c["units"]["USDC"]), ("eth_wei", c["units"]["ETH"]), ("gnk_native_ngonka", c["nat_units"])):
            cell("payout_list", a, col, v, row[col], val, int(row[col]) == val)
        for col, val in (("wgnk_v2", c["w2"]), ("usdt", c["pay"]["USDT"]), ("usdc", c["pay"]["USDC"]), ("eth", c["pay"]["ETH"]), ("gnk_native", c["nat"]), ("value_usd", c["value"])):
            cell("payout_list", a, col, v, row[col], repr(float(val)), num_eq(row[col], val))
    # order: by value, descending
    vals = [float(x) for x in pl.value_usd]; ranks = [int(x) for x in pl["rank"]]
    cell("payout_list", f"option {i}", "rank is 1..n in descending order of value_usd", v, "", "", ranks == list(range(1, len(pl) + 1)) and all(vals[j] >= vals[j + 1] - 1e-12 for j in range(len(vals) - 1)))
    sums = {col: sum(int(x) for x in pl[col]) for col in ("wgnk_v2_units", "usdt_units", "usdc_units", "eth_wei", "gnk_native_ngonka")}
    msum = {"wgnk_v2_units": sum(mine[a]["calc"][v]["w2_units"] for a in paid), "usdt_units": sum(mine[a]["calc"][v]["units"]["USDT"] for a in paid), "usdc_units": sum(mine[a]["calc"][v]["units"]["USDC"] for a in paid),
            "eth_wei": sum(mine[a]["calc"][v]["units"]["ETH"] for a in paid), "gnk_native_ngonka": sum(mine[a]["calc"][v]["nat_units"] for a in paid)}
    for col in sums: cell("payout_list", f"option {i}", f"sum of {col}", v, sums[col], msum[col], sums[col] == msum[col])
    print(f"option {i}: list rows {len(pl)}, my recipients {len(paid)}, sums of units: {sums}")
# ---------------- below_payout_threshold.csv
bt = pd.read_csv(REG + "below_payout_threshold.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
below = {a for a, d in mine.items() if not d["is_hacker"] and not any(d["calc"][v]["paid"] for v in OPT) and any(x > 0 for v in OPT for x in d["calc"][v]["pay"].values())}
cell("below_threshold", "all", "number of rows", "", len(bt), len(below), len(bt) == len(below))
cell("below_threshold", "all", "set of addresses (only in the file | only mine)", "", ";".join(sorted(set(bt.index) - below)), ";".join(sorted(below - set(bt.index))), set(bt.index) == below)
for a in sorted(set(bt.index) & below):
    d = mine[a]; row = bt.loc[a]
    for col, val in (("v1_gnk", d["calc"]["v1"]["pay"]["gnk"]), ("v2_gnk", d["calc"]["v2"]["pay"]["gnk"]), ("v3_gnk", d["calc"]["v3"]["pay"]["gnk"]), ("v3_usdt", d["calc"]["v3"]["pay"]["USDT"]),
                     ("v3_usdc", d["calc"]["v3"]["pay"]["USDC"]), ("v3_eth", d["calc"]["v3"]["pay"]["ETH"]), ("v3_value_usd", d["calc"]["v3"]["value"])):
        cell("below_threshold", a, col, col[:2], row[col], repr(float(val)), num_eq(row[col], val, 1e-9))
print("below threshold: file", len(bt), "mine", len(below), "| GNK part of these rows (option 3):", float(sum(mine[a]["calc"]["v3"]["pay"]["gnk"] for a in below)), "| largest value of a row, USD:", max(float(mine[a]["calc"]["v3"]["value"]) for a in below),
      "| rows with money:", sum(1 for a in below if mine[a]["calc"]["v3"]["money"] > 0))
# ---------------- register.csv (the short table)
rs = pd.read_csv(REG + "register.csv", dtype=str, keep_default_na=False).set_index("payee_eth_address")
anypaid = {a for a, d in mine.items() if any(d["calc"][v]["paid"] for v in OPT)}
cell("register_short", "all", "number of rows", "", len(rs), len(anypaid), len(rs) == len(anypaid))
cell("register_short", "all", "set of addresses (only in the file | only mine)", "", ";".join(sorted(set(rs.index) - anypaid)), ";".join(sorted(anypaid - set(rs.index))), set(rs.index) == anypaid)
for a in sorted(set(rs.index) & anypaid):
    row = rs.loc[a]
    for i, v in enumerate(OPT, 1):
        c = mine[a]["calc"][v]; on = c["paid"]
        for col, val, nd in (("gnk", c["pay"]["gnk"], 6), ("usdt", c["pay"]["USDT"], 6), ("usdc", c["pay"]["USDC"], 6), ("dai", c["pay"]["DAI"], 6), ("eth", c["pay"]["ETH"], 9), ("wgnk_v2", c["w2"], 6), ("gnk_native", c["nat"], 6)):
            exp = float(val) if on else 0.0
            cell("register_short", a, col, v, row[f"option{i}_{col}"], repr(round(exp, nd)), abs(float(row[f"option{i}_{col}"]) - exp) <= 0.51 * 10 ** -nd)
df = pd.DataFrame(cells); df.to_csv("/out/cells_register.csv", index=False)
print(df.groupby("section").equal.agg(["size", "sum"]).assign(mismatch=lambda t: t["size"] - t["sum"]).to_string())
bad = df[~df.equal]
print("mismatching cells:", len(bad)); print(bad.groupby(["section", "column"]).size().to_string() if len(bad) else "")
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60); pd.set_option("display.max_rows", 200)
print(bad.head(120).to_string())
