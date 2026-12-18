import json, gzip, collections, pandas as pd
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40); pd.set_option("display.max_colwidth", 90)
R="/repo/data/raw/"
g=json.load(gzip.open(R+"gonka/gonka.json.gz"))
print(g["bridge_transactions"][0]); print(g["escrow"]); print(g["community_pool"])
me=json.load(gzip.open(R+"eth/wgnk_mint_events.json.gz")); print(me["logs"][0], len(me["logs"]))
rq=pd.read_parquet(R+"db/bridge_requests_status.parquet"); print(rq.success.value_counts())
be=pd.read_parquet(R+"db/bridge_events.parquet"); print(be.kind.value_counts()); print(be[be.kind=="burn"].tail(3).to_string())
pend=[x for x in g["bridge_transactions"] if x["status"]=="BRIDGE_PENDING"]
for x in sorted(pend, key=lambda z:int(z["blockNumber"]))[:20]: print(x["id"], x["chainId"], x["contractAddress"], x["ownerAddress"], x["amount"], x["blockNumber"], x["receiptIndex"], x["epochIndex"])
reg=pd.read_csv("/repo/registers/register_detailed.csv", keep_default_na=False)
print(len(reg), reg.group_size.value_counts().to_dict(), reg.category.value_counts().to_dict())
print(reg[reg.group_size>1][["payee_eth_address","owner_group","all_addresses","v1_gnk","v3_usdt"]].to_string())
print(reg[reg.bridge_delivered_gnk.astype(float)>0][["payee_eth_address","b0_wallet_wgnk","b0_pending_burn_wgnk","honest_wgnk","net_a_usd","net_b_usd","v1_gnk","v1_gnk_native","gnk_native_gonka_address","bridge_delivered_gnk","v1_paid","gonka_address"]].to_string())
print(reg[reg.category=="hacker"][["payee_eth_address","b0_wallet_wgnk","honest_wgnk","v1_gnk","bridge_delivered_gnk"]].to_string())
print(reg[reg.contract_decision!=""][["payee_eth_address","contract_decision","via_contract_wgnk","v1_gnk","v3_usdt","v3_eth","v1_paid","v3_paid","payee_address_kind"]].to_string())
print(reg[reg.via_contract_wgnk.astype(float)>0][["payee_eth_address","contract_decision","via_contract_wgnk","v1_gnk","v3_usdt","v1_paid","payee_address_kind"]].to_string())
