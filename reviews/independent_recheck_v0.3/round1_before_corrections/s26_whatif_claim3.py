"""Что если (претензия 3): в операциях с ликвидностью через посредника (NFT позиции выпущен посреднику и в той же транзакции передан
пользователю) стороной считается конечный получатель NFT, а не посредник. Код модели не меняется: обёртка над tx_deltas правит строки."""
import sys, json
sys.path.insert(0, "/v3/01_external_review/independent_review")
from lib_whatif import *
from lib_ledger import ledger, usd as usd_of, price, NPM, POSM
from gonka_research.exploit_model import entity_of
orig = exploit_model.tx_deltas
log = []

def patched(d, pool_addrs):
    df = orig(d, pool_addrs)
    dd = {"txs": d["txs"], "rcs": d["rcs"], "ints": d["ints"], "px": d["eth_usd"]}
    add, drop = [], []
    lp_hashes = sorted(set(df.loc[df.is_lp_tx, "tx_hash"]))
    led = {h: ledger(dd, h) for h in lp_hashes}
    Z = "0x" + "0" * 40
    # посредник — адрес, который хотя бы раз получил только что выпущенный NFT позиции и в той же транзакции передал его дальше
    inter = set()
    for h, L in led.items():
        minted = {(c, i) for c, i, f, t in L["nft"] if c in (NPM, POSM) and f == Z}
        inter |= {f for c, i, f, t in L["nft"] if (c, i) in minted and f != Z}
    for h, L in led.items():
        minted = {(c, i) for c, i, f, t in L["nft"] if c in (NPM, POSM) and f == Z}
        final = {}
        for c, i, f, t in L["nft"]:
            if (c, i) in minted:
                final[(c, i)] = t
        final = set(final.values()) - inter
        g = df[df.tx_hash == h]
        if not (set(g.address) & inter):
            continue
        px = float(g.eth_usd.iloc[0])
        for p in set(g.address) & inter:
            for idx, r in g[g.address == p].iterrows():
                drop.append(idx); log.append({"tx": h, "action": "drop_intermediary", "address": p, "d_wgnk": r.d_wgnk, "d_usd": r.d_usd})
        for f in final:
            t = L["tok"].get(f, {})
            u = sum(v * (px if k in ("ETH", "WETH") else 1.0) for k, v in t.items())
            if f not in set(g.address) and abs(u) >= 0.01:
                r0 = g.iloc[0].to_dict()
                r0.update({"address": f, "entity": entity_of(f), "d_wgnk": L["dw"].get(f, 0.0), "d_usd": u, "valued_by_pool_leg": False,
                           "tokens": json.dumps({k: round(v, 9) for k, v in t.items()}), "via_third_party": None, "via_detail": None, "valued_how": None})
                add.append(r0); log.append({"tx": h, "action": "add_final_nft_holder", "address": f, "d_wgnk": r0["d_wgnk"], "d_usd": u})
    print("intermediaries:", inter)
    df = pd.concat([df.drop(index=drop), pd.DataFrame(add)], ignore_index=True)
    return df

exploit_model.tx_deltas = patched
w, s = run("work_c3")
pd.DataFrame(log).to_csv(R / "s26_claim3_row_changes.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.float_format", lambda v: f"{v:.6f}")
print(pd.DataFrame(log).to_string())
d = diff(w, s, "s26_claim3")
print(d.to_string())
pt = pd.read_parquet(w / "model" / "parquet" / "payees.parquet").set_index("entity")
u = "0xa9dc7d2ea9387b9bdfc1852c298a6e35a61089af"
print({c: float(pt.at[u, c]) for c in ("net_a_usd", "net_b_usd", "v1_m_usd", "v2_m_usd", "v3_m_usd", "v1_pay_gnk", "v3_pay_usdt")})
