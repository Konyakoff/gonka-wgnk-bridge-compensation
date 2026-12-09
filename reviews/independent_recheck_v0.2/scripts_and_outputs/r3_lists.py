import sys, json; sys.path.insert(0, "/v/01_external_review/independent_review"); sys.path.insert(0, "/v/02_work_v0.2/tools")
import pandas as pd
from decimal import Decimal
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 80)
REG = "/v/02_work_v0.2/registers/"
det = pd.read_csv(REG + "register_detailed.csv", dtype=str).set_index("payee_eth_address"); detf = pd.read_csv(REG + "register_detailed.csv").set_index("payee_eth_address")
mine = pd.read_csv("/out/r3_my_register.csv").set_index("address")
pm = pd.read_csv(REG + "parameters_and_totals.csv").set_index("parameter").value; s = json.load(open("/v/02_work_v0.2/model/summary_three_options.json")); s2 = json.load(open("/work/f1/model/comp3.json"))
print("summary json in repo == work dir:", s == s2)
HACK = {"0x6650a1cb0c3b970a0e4ced26984fe06db7844d80", "0xde356f654e9b6ebcc7e3af869e5168885293434a"}
try:
    from Crypto.Hash import keccak
    def kck(b): return keccak.new(digest_bits=256, data=b).hexdigest()
    src = "pycryptodome"
except Exception:
    kck = None; src = None
from eip55 import checksum_address
vec = ["0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed", "0xfB6916095ca1df60bB79Ce92cE3Ea74c37c5d359", "0xdbF03B407c01E7cD3CBea99509d93f8DDDC8C6FB", "0xD1220A0cf47c7B9Be7A2E6BA89F429762e7b9aDb"]
print("EIP-55 spec vectors reproduced by tools/eip55.py:", all(checksum_address(v.lower()) == v for v in vec), "| independent keccak available:", src)
def my_cs(a):
    h = a[2:]; k = kck(h.encode())
    return "0x" + "".join(c.upper() if c in "abcdef" and int(k[i], 16) >= 8 else c for i, c in enumerate(h))
for n, v in ((1, "v1"), (2, "v2"), (3, "v3")):
    o = pd.read_csv(REG + f"option_{n}_payouts.csv", dtype=str); of = pd.read_csv(REG + f"option_{n}_payouts.csv")
    paid_reg = set(detf[detf[f"{v}_paid"]].index); paid_mine = set(mine[mine[f"{v}_paid"]].index)
    res = {"rows": len(o), "paid in register": len(paid_reg), "paid by my recompute": len(paid_mine), "rows == paid set": set(o.payee_eth_address) == paid_reg == paid_mine,
           "duplicates": int(o.payee_eth_address.duplicated().sum()), "attacker rows": len(set(o.payee_eth_address) & HACK), "has dai column": "dai" in o.columns,
           "rank ok": list(of["rank"]) == list(range(1, len(o) + 1)), "sorted by value": bool((of.value_usd.diff().dropna() <= 1e-9).all())}
    tot = {}
    for k in ("gnk", "usdt", "usdc", "eth"):
        a_ = float(of[k].sum()); b_ = float(pm[f"{v}_total_{k}"]); c_ = float(s["variants"][v]["totals"][k]); m_ = float(mine.loc[mine[f"{v}_paid"], f"{v}_{k}"].sum())
        tot[k] = (round(a_, 9), abs(a_ - b_) < 1e-6, abs(a_ - c_) < 1e-6, abs(a_ - m_) < 1e-6)
    res["totals (list sum, ==parameters, ==summary, ==mine)"] = tot
    res["dai total in parameters/summary"] = (float(pm[f"{v}_total_dai"]), s["variants"][v]["totals"]["dai"], float(detf.loc[detf[f"{v}_paid"], f"{v}_dai"].sum()))
    res["recipients parameters/summary"] = (int(float(pm[f"{v}_recipients"])), s["variants"][v]["recipients"])
    # row content equals the detailed register; unit columns are the exact floor of the decimal columns
    bad = 0; ubad = 0; zero_rows = 0; cs_bad = 0
    for r in o.itertuples(index=False):
        a = r.payee_eth_address
        for k, uc, dec, keep in (("gnk", "gnk_ngonka", 9, 9), ("usdt", "usdt_units", 6, 6), ("usdc", "usdc_units", 6, 6), ("eth", "eth_wei", 18, 9)):
            if Decimal(getattr(r, k)) != Decimal(det.at[a, f"{v}_{k}"]) or getattr(r, uc) != det.at[a, f"{v}_{uc}"]: bad += 1
            x = Decimal(getattr(r, k)); u = int(getattr(r, uc)); fl = int(x.scaleb(keep)) * 10 ** (dec - keep)
            if abs(u - fl) > 10 ** (dec - keep): ubad += 1
        if all(int(getattr(r, uc)) == 0 for uc in ("gnk_ngonka", "usdt_units", "usdc_units", "eth_wei")): zero_rows += 1
        if r.gonka_address != det.at[a, "gonka_address"] and not (pd.isna(r.gonka_address) and pd.isna(det.at[a, "gonka_address"])): bad += 1
        if r.category != det.at[a, "category"]: bad += 1
        if kck and my_cs(a) != r.payee_eth_address_checksum: cs_bad += 1
        if r.payee_eth_address_checksum.lower() != a: cs_bad += 1
    res.update({"cells differing from detailed register": bad, "unit cells off by more than one unit from the decimal": ubad, "rows with all unit amounts zero": zero_rows, "checksum errors": cs_bad})
    print(f"option {n}:", json.dumps(res, default=str))
# the dust rows: paid although every unit amount is zero? and unit sums
for n, v in ((1, "v1"), (2, "v2"), (3, "v3")):
    of = pd.read_csv(REG + f"option_{n}_payouts.csv", dtype=str)
    print(f"option {n} unit sums:", {uc: sum(int(x) for x in of[uc]) for uc in ("gnk_ngonka", "usdt_units", "usdc_units", "eth_wei")})
# below threshold list
low = pd.read_csv(REG + "below_payout_threshold.csv")
anyamt = lambda v: (mine[f"{v}_gnk"] > 0) | (mine[f"{v}_usdt"] > 0) | (mine[f"{v}_usdc"] > 0) | (mine[f"{v}_dai"] > 0) | (mine[f"{v}_eth"] > 0)
mylow = mine[~(mine.v1_paid | mine.v2_paid | mine.v3_paid) & (anyamt("v1") | anyamt("v2") | anyamt("v3")) & (~mine.is_hacker)]
print("below-threshold list:", len(low), "| by my recompute:", len(mylow), "| same set:", set(low.payee_eth_address) == set(mylow.index), "| max v3 value:", low.v3_value_usd.max(), "| sum v3 value:", low.v3_value_usd.sum(), "| overlap with paid lists:", len(set(low.payee_eth_address) & set(detf[detf.v1_paid | detf.v2_paid | detf.v3_paid].index)))
# simple register
sr = pd.read_csv(REG + "register.csv"); print("register.csv rows:", len(sr), "== paid in any option:", set(sr.payee_eth_address) == set(detf[detf.v1_paid | detf.v2_paid | detf.v3_paid].index))
# detailed register: checksum column, attacker rows
print("detailed: checksum col lower == address:", (det.payee_eth_address_checksum.str.lower() == det.index).all(), "| attacker rows:", detf.loc[list(HACK & set(detf.index)), ["category", "v3_gnk", "v3_usdt", "v3_eth", "v3_paid"]].to_dict("index"))
if kck: print("detailed: checksum mismatches vs independent keccak:", sum(my_cs(a) != det.at[a, "payee_eth_address_checksum"] for a in det.index))
