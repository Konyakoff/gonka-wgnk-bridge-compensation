import pandas as pd, json
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 50); pd.set_option("display.max_colwidth", 80)
R = "/work/cand/raw/"
ids = json.load(open(R + "gonka/bridge_request_ids.json")); print(type(ids), len(ids)); k = next(iter(ids)); print(k, json.dumps(ids[k])[:1500])
rq = pd.read_parquet(R + "db/bridge_requests_status.parquet"); print(rq.shape); print(rq.head(3).T); print(rq.success.value_counts())
be = pd.read_parquet(R + "db/bridge_events.parquet"); print(be.shape); print(be.kind.value_counts()); print(be[be.kind == "mint"].head(3).T)
me = json.load(open(R + "eth/wgnk_mint_events.json")); print(me.keys() if isinstance(me, dict) else type(me)); print({k: (v if not isinstance(v, list) else len(v)) for k, v in me.items()}); print(json.dumps(me["logs"][0])[:1200])
for p in ("/v/02_work_v0.2/registers/bridge_requests_in_flight.csv", "/v/00_baseline_v0.1/registers/bridge_requests_in_flight.csv"):
    f = pd.read_csv(p); print(p, f.shape, f.gnk.sum(), f.gonka_sender.nunique()); print(f.head(3).T)
