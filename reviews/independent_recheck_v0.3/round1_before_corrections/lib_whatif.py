"""Запуск копии модели (baseline_copy) с правками «что если» и сравнение выплат с базой (work_base)."""
import sys, shutil, warnings, json
from pathlib import Path
R = Path("/v3/01_external_review/independent_review")
sys.path.insert(0, str(R / "baseline_copy" / "code"))
warnings.filterwarnings("ignore")
import pandas as pd
from gonka_research import comp_variants, exploit_model  # noqa
from gonka_research.lite import Paths
PAY = ("gnk", "usdt", "usdc", "dai", "eth")


def run(name: str):
    work = R / name
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    (work / "raw").symlink_to(R / "work_base" / "raw", target_is_directory=True)
    p = Paths(work)
    exploit_model.build(p)
    s = comp_variants.compute(p)
    return work, s


def diff(work, s, label, base="work_base"):
    a = pd.read_parquet(R / base / "model" / "parquet" / "payees.parquet").set_index("entity")
    b = pd.read_parquet(work / "model" / "parquet" / "payees.parquet").set_index("entity")
    sb = json.load(open(R / base / "model" / "comp3.json"))
    p0, px = s["p0"], s["eth_usd_now"]
    usd = {"gnk": p0, "usdt": 1.0, "usdc": 1.0, "dai": 1.0, "eth": px}
    rows = []
    for x in sorted(set(a.index) | set(b.index)):
        r = {"address": x}
        ch = False
        for v in ("v1", "v2", "v3"):
            tot = 0.0
            for k in PAY:
                was = float(a.at[x, f"{v}_pay_{k}"]) if x in a.index else 0.0
                now = float(b.at[x, f"{v}_pay_{k}"]) if x in b.index else 0.0
                if abs(now - was) > 1e-9:
                    r[f"{v}_{k}_was"], r[f"{v}_{k}_now"] = was, now
                    ch = True
                tot += (now - was) * usd[k]
            r[f"{v}_change_usd"] = tot
        if ch:
            rows.append(r)
    d = pd.DataFrame(rows)
    d.to_csv(R / f"{label}_payout_diff.csv", index=False)
    print(f"[{label}] changed addresses: {len(d)}")
    for v in ("v1", "v2", "v3"):
        x, y = s["variants"][v], sb["variants"][v]
        print(f"  option {v[1]}: recipients {y['recipients']} -> {x['recipients']}; payouts change {d[f'{v}_change_usd'].sum() if len(d) else 0:+.6f} USD; top-up {y['cost_usd']:.2f} -> {x['cost_usd']:.2f} ({x['cost_usd'] - y['cost_usd']:+.4f})")
    return d
