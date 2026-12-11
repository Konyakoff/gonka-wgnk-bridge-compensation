"""Сводка пробных пересчётов: число получателей, суммы, газ, доплата и k_pool по прогонам run0 (v0.2 как есть), run_t2, run_t3, run_all.

Без сети, нужен pandas. Пути прогонов заданы под запуск в образе: каталог с прогонами смонтирован как /s (папки /s/runs/<прогон>,
каждая — результат tools/run_model.py --work). Пишет /s/runs/trial_summary.json (копия — ../trial_summary.json).
"""
import json, pandas as pd
out={}
for run in ("run0","run_t2","run_t3","run_all"):
    s=json.load(open(f"/s/runs/{run}/model/comp3.json"))
    out[run]={"k_pool_ladder":s["k_pool"]["ladder"],"variants":{v:{k:s["variants"][v][k] for k in ("recipients","recipients_money","n_eth","n_token_transfers","gas_eth","gas_usd","cost_usd","eth_gap","gnk_gap")}|{"totals":s["variants"][v]["totals"]} for v in ("v1","v2","v3")}}
json.dump(out,open("/s/runs/trial_summary.json","w"),indent=1)
p0=pd.read_parquet("/s/runs/run0/model/parquet/payees.parquet").set_index("entity"); p1=pd.read_parquet("/s/runs/run_all/model/parquet/payees.parquet").set_index("entity")
for a in ["0x780e76c5a65a78fbeb38527ede89803b8ec917e5","0xd9a22cd1c6f1520e51340e0a9505b9640d97fa3d","0xef62df9f0452764d85d9852b12dea61b2342c7aa","0x5ec2ea4e"]:
    idx=[i for i in p0.index if i.startswith(a)]
    for i in idx:
        print(i[:12], "cat",p0.loc[i,"category"],"k_eff",p0.loc[i,"k_eff"],"→",p1.loc[i,"k_eff"],"| v2 usdt",repr(p0.loc[i,"v2_pay_usdt"]),"→",repr(p1.loc[i,"v2_pay_usdt"]),"| v2 usdc",p0.loc[i,"v2_pay_usdc"],"v2 eth",p0.loc[i,"v2_pay_eth"],"net_b",round(p0.loc[i,"net_b_usd"],4),"v2 value",round(p0.loc[i,"v2_value_usd"],4),"v3",round(p0.loc[i,"v3_value_usd"],4))
print({r:(o["k_pool_ladder"], [round(o["variants"][v]["cost_usd"],4) for v in ("v1","v2","v3")], [o["variants"][v]["recipients"] for v in ("v1","v2","v3")]) for r,o in out.items()})
