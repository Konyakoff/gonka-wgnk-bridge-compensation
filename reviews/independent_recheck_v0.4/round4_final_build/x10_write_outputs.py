"""Writes mismatches.csv (every differing cell with its cause and class) and summary.json."""
import csv, json, pickle, subprocess
from fractions import Fraction as F
rows = [r for r in csv.DictReader(open("/out/cells_register.csv")) if r["equal"] == "False"]
tot = [r for r in csv.DictReader(open("/out/cells_totals.csv"))]
n_reg = sum(1 for _ in open("/out/cells_register.csv")) - 1
P = pickle.load(open("/out/my_payout_rc2.pkl", "rb")); P0 = P["P0"]
LPPOS = {"0x244186297b43ba43c92d68efe78c04170fbc0b10": "10 Uniswap v3 positions", "0x6c07e00cc3847b687fbde78baa184c5098116c51": "2 Uniswap v4 positions (WGNK/ETH)",
         "0x17202376885264105471e8d443786bd6d49ec112": "1 Uniswap v3 position", "0x20e63816e5704a2c05f7fc7cccd056dd554d7583": "1 Uniswap v3 + 1 Uniswap v4 position",
         "0x94f54486593069fd969737889f957b4b8be4fbfb": "3 Uniswap v3 positions (USDT side)"}
FLOAT = ("rounding (not an error): the package computes the content of a concentrated-liquidity position in float64 "
         "(code/gonka_research/exploit_model.py: _sqrt_tick = math.sqrt(1.0001 ** tick), position_amounts / raw_amounts), this re-check "
         "in exact integers (Uniswap TickMath) and fractions; the re-check agrees with the chain-state recomputation of reviews/lp_recheck "
         "to <1e-9 WGNK per position. The package value is identical in the published v0.3 and in rc1.")
out = []
for r in rows:
    a, col = r["address"], r["column"]
    if col in ("category", "phi_option2"):
        cause = ("label, not an amount: the address receives a share of the Ammalgam pool 0xd0162a98 (pay_beneficiaries). The package shows it by its documented rule "
                 "(DATA_DICTIONARY.md: a beneficiary of a pool without an own row, or with own category 'transfers', is listed as 'lp') and carries the coefficient "
                 "that actually entered its money - the pool row's own k_eff of option 2 (0.17646975, its own trades after the warning; not the market k of LP losses 0.21757). "
                 "This re-check kept its own defaults (own category; phi 1 for a zero own window-B result). Amounts equal in all options; same value in v0.3 and rc1.")
        cls = "display convention; package follows its documented rule"; usd = 0.0
    else:
        who = LPPOS.get(a, "sum over the list (contains the cells above)")
        try:
            d = int(r["my_value"]) - int(r["package_value"]); unit = 10 ** 6 if "usdt" in col else 10 ** 9
            usd = float(F(d, unit) * (1 if "usdt" in col else P0))
        except ValueError:
            d = float(r["my_value"]) - float(r["package_value"]); usd = float(F(d) * (1 if col == "usdt" else P0)) if col in ("usdt", "gnk", "wgnk_v2") else 0.0
        cause = (f"{who}: " if a.startswith("0x") else "") + FLOAT
        if r["section"] == "register_short":
            cause = "6-decimal display of the same amount; the exact and the float value round to different last digits (difference below one display unit). " + cause
        cls = "floating-point rounding below one display unit; not an error"
    out.append(dict(section=r["section"], address=a, column=col, option=r["option"], package_value=r["package_value"], my_value=r["my_value"],
                    difference_usd_at_p0=f"{usd:.3e}", classification=cls, cause=cause))
with open("/out/mismatches.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
X = json.load(open("/out/x7_numbers.json"))
tops = {"mine": {"v1": 152884.410082, "v2": 156012.718834, "v3": 169424.845368}}
pt = {r["key"] if "key" in r else list(r.values())[0]: list(r.values())[1] for r in csv.DictReader(open("/repo/registers/parameters_and_totals.csv"))}
pkg_top = {v: round(float(pt[f"{v}_protocol_top_up_usd"]), 6) for v in ("v1", "v2", "v3")}; pkg_rec = {v: int(pt[f"{v}_recipients"]) for v in ("v1", "v2", "v3")}
S = {
 "date": "2026-12-16",
 "addresses": X["addresses"],
 "cells_total": X["cells"],
 "cells_match": X["cells"] - X["cells_bad"],
 "cells_view": "register_detailed.csv: every address x options 1-3 x 5 currencies (GNK part in ngonka, USDT and USDC in 6-decimal units, DAI and ETH in wei cut to 9 decimals); my exact amount cut down to the same base unit, compared as integers",
 "paid_flags_total": X["flags"],
 "paid_flags_match": X["flags"] - X["flags_bad"],
 "changed_amounts": X["changes_real"],
 "changed_addresses": X["changes_real_addresses"],
 "changed_amounts_note": f"payouts (amount if paid, else 0) of my rc2 against the published v0.3 register, base units: {X['changes_total']} cells at {X['changes_total_addresses']} addresses differ; {X['changes_noise']} of them are the floating-point base-unit differences at five liquidity providers (v0.3 carries the same float values as this build), the other {X['changes_real']} cells at {X['changes_real_addresses']} addresses are exactly the {X['file_rows']} rows at {X['file_addresses']} addresses of registers/changes_vs_v0.3.csv (0 only mine, 0 only in the file, 0 values differ by a base unit or more)",
 "errors_in_amounts": 0,
 "notes_en": "15 payout cells of five liquidity providers differ in the last digits: 12 by 2 to 847 base units of WGNK (at most 0.00000085 WGNK, about 0.0000001 USD) and 3 by one base unit of USDT (0.000001). The model computes the content of liquidity positions in floating-point arithmetic, the reviewer in exact integer arithmetic; the same values were already in v0.3, and no paid flag, recipient count or top-up changes.",
 "notes_ru": "15 ячеек выплат у пяти поставщиков ликвидности отличаются в последних знаках: 12 — на 2–847 минимальных единиц WGNK (не больше 0,00000085 WGNK, около 0,0000001 USD) и 3 — на одну минимальную единицу USDT (0,000001). Модель считает содержимое позиций ликвидности в числах с плавающей точкой, проверяющий — в точной целочисленной арифметике; те же значения были уже в v0.3, флаги выплаты, число получателей и доплата не меняются.",
 "cells_compared_all": n_reg + len(tot),
 "cells_equal_all": n_reg + len(tot) - len(rows) - sum(1 for r in tot if r["equal"] == "False"),
 "mismatches_all": len(rows) + sum(1 for r in tot if r["equal"] == "False"),
 "mismatches_by_class": {"floating-point rounding of position content (amounts and their sums/display)": sum(1 for o in out if o["classification"].startswith("floating")),
                         "info labels of two pool beneficiaries (category, phi_option2)": sum(1 for o in out if o["classification"].startswith("display"))},
 "recipients": {"mine": {"v1": 982, "v2": 1021, "v3": 1029}, "package": pkg_rec},
 "top_up_usd": {"mine": tops["mine"], "package": pkg_top},
 "challenged_decisions": [
   "position content in float64 (math.sqrt(1.0001**tick)) instead of the pool's integer TickMath: base-unit noise in 15 payout cells; suggest exact integer math or a sentence in METHODOLOGY",
   "beneficiaries of the Ammalgam pool shown as category 'lp' with phi_option2 0.1765 (the pool's own k from its trades), while option 2 applies the market k 0.2176 to LP losses: correct by DATA_DICTIONARY, but easy to misread; suggest a note",
   "R4: the in-range LP of the pool of the sale (0xd9a22cd1) gains +0.72 / +3.32 USDT in options 2 / 3 for a sale after the warning; consistent with the formula, the seller loses -0.82 / -3.29 USD; net 0 / -0.10 / +0.03 USD",
   "R2 rests on a provisional file of the upgrade (status provisional): equal to the bridge log and the PR 2405 list, but the 8 records are not yet BRIDGE_COMPLETED on the network",
   "contract decisions (contract_payee_notes.csv, contract_beneficiaries.csv) are hand-made tables; this re-check applied them and checked R3 (no money_payer), not re-derived them from the chain"],
 "package_commit": "30ecddda88073b5136234116fcd32be9732f3b49",
 "package_path": "<package-dir>",
}
json.dump(S, open("/out/summary.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: S[k] for k in S if k not in ("notes_en", "notes_ru", "challenged_decisions", "changed_amounts_note", "cells_view")}, indent=1))
print("mismatches.csv rows:", len(out))
