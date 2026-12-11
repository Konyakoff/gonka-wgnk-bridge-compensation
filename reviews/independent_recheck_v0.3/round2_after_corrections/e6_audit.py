"""Item 5: self-audit tables proceeds_returned.csv and unattributed_money.csv recomputed from raw data with my own ledger."""
import sys, os, json, gzip, collections, pickle, random; sys.path.insert(0, "/out")
import pandas as pd
from lib3 import *
from engine3 import INFRA, BUILDERS, ROUTE_HOPS, ENTRY_POINTS, HACKERS, NPM_V3, POSM_V4, ZERO, OWN_POOLS
TAG = os.environ.get("TAG", "v03")
D = Data(); rows = pickle.load(open(f"/out/rows_{TAG}.pkl", "rb"))
J = pd.read_csv(WORKDIR + "/model/tx_deltas_windows.csv", dtype=str, keep_default_na=False)
C = json.load(open(WORKDIR + "/model/critique.json"))["checks"]
reg = pd.read_csv(WORKDIR + "/registers/register_detailed.csv").set_index("payee_eth_address")
lp = pd.read_parquet(R + "db/lp_events.parquet"); v4m = pd.read_parquet(R + "eth/v4_modify.parquet")
lp_tx = set(lp[(lp.block_number >= KEY_BLOCK) & (lp.pool_version == "v3")].tx_hash.str.lower()) | set(v4m[v4m.block_number >= KEY_BLOCK].tx_hash)
pools = set(D.v3pools) | {PM}
if "proceeds_returned" in C:
    print("== A. proceeds_returned")
    pr = pd.read_csv(WORKDIR + "/model/critique/proceeds_returned.csv"); c = C["proceeds_returned"]
    hit = pr[(pr[["v1_payout_less_if_counted", "v2_payout_less_if_counted", "v3_payout_less_if_counted"]].sum(axis=1) > 0)]
    mine_s = dict(payments=len(pr), pairs=len(pr[["wgnk_sender", "wgnk_receiver"]].drop_duplicates()), exact_return_of_proceeds=int(pr.return_equals_proceeds.sum()), pairs_with_a_payout=len(hit[["wgnk_sender", "wgnk_receiver"]].drop_duplicates()),
                  payout_less_if_counted={v: float(hit[f"{v}_payout_less_if_counted"].sum()) for v in ("v1", "v2", "v3")}, addresses_with_a_payout=sorted(set(hit.wgnk_sender)))
    print("summary recomputed from csv == critique.json:", all(mine_s[k] == c[k] for k in mine_s), mine_s)
    # own search: plain WGNK transfers (no money in the tx) a -> b after T0; b sold WGNK; b paid a not more than the proceeds, same currency
    tr = pd.read_parquet(R + "eth/wgnk_transfers.parquet"); tr = tr[(tr.block_number >= KEY_BLOCK) & (tr.block_number <= END_BLOCK)]
    sent = collections.defaultdict(list)
    for h, g in tr.groupby("tx_hash"):
        if (set(g.from_addr) | set(g.to_addr)) & (INFRA | pools): continue
        if h not in D.txs: continue
        if any(t in ("USDT", "USDC", "DAI", "WETH", "ETH") for _, t, *_ in D.ledger(h)): continue
        for r in g.itertuples():
            if r.from_addr != r.to_addr: sent[(r.from_addr, r.to_addr)].append((int(r.block_number), int(r.value_raw) / 1e9))
    sales = collections.defaultdict(list)
    for r in rows:
        usd_ = sum(v * (r["eth_usd"] if k == "ETH" else 1.0) for k, v in r["tok"].items())
        if r["d_wgnk"] < 0 and usd_ > 0.005:
            for k, v in r["tok"].items():
                if v > 0: sales[r["address"]].append((r["block"], k, v))
    hist = json.load(gzip.open(R + "eth/otc_history.json.gz"))["history"]; SYMA = {USDT: ("USDT", 6), USDC: ("USDC", 6), DAI: ("DAI", 18), WETH: ("ETH", 18)}
    def pays(a, b):
        out, seen = [], set()
        for o in (a, b):
            for act in ("tokentx", "txlist", "txlistinternal"):
                for x in (hist.get(o) or {}).get(act) or []:
                    f, t = (x.get("from") or "").lower(), (x.get("to") or "").lower()
                    if (f, t) != (b, a) or str(x.get("isError") or "0") == "1": continue
                    if act == "tokentx":
                        ca = (x.get("contractAddress") or "").lower()
                        if ca not in SYMA: continue
                        sym, dec = SYMA[ca]
                    else: sym, dec = "ETH", 18
                    amt = int(x.get("value") or 0) / 10 ** dec; key = (x.get("hash"), act, sym, x.get("value"))
                    if amt > 0 and key not in seen: seen.add(key); out.append((int(x["blockNumber"]), x["hash"], sym, amt))
        return out
    found = []
    for (a, b), t in sorted(sent.items()):
        if a in HACKERS or b in HACKERS: continue
        first = min(x[0] for x in t)
        for blk, h, sym, amt in sorted(pays(a, b)):
            if blk < first: continue
            s_ = [v for bl, k, v in sales[b] if first <= bl <= blk and k == sym]
            if s_ and amt <= sum(s_) + 1e-9: found.append((a, b, sym, amt, h, blk, sum(s_), sum(w for bl, w in t if bl <= blk), first, any(abs(v - amt) < 1e-9 for v in s_) or abs(sum(s_) - amt) < 1e-9))
    print("plain-transfer pairs:", len(sent), "| addresses with money history:", len(hist), "| pairs where proceeds came back (mine):", len(found))
    for f in found:
        m = pr[(pr.wgnk_sender == f[0]) & (pr.wgnk_receiver == f[1]) & (pr.return_tx == f[4])]
        ok = len(m) == 1 and abs(m.iloc[0].returned - f[3]) < 1e-9 and abs(m.iloc[0].receiver_sold_for - f[6]) < 1e-9 and abs(m.iloc[0].wgnk_sent - f[7]) < 1e-9 and int(m.iloc[0].first_transfer_block) == f[8] and bool(m.iloc[0].return_equals_proceeds) == f[9] and m.iloc[0].token == f[2]
        po = [float(reg.at[f[0], f"{v}_{f[2].lower()}"]) for v in ("v1", "v2", "v3")]
        ok2 = len(m) == 1 and all(abs(m.iloc[0][f"{v}_payout_of_sender_in_token"] - p) < 1e-9 and abs(m.iloc[0][f"{v}_payout_less_if_counted"] - min(p, f[3])) < 1e-9 for v, p in zip(("v1", "v2", "v3"), po))
        print(f"  {f[0]} -> {f[1]}: sent {f[7]} WGNK from block {f[8]}; receiver sold for {f[6]} {f[2]}; returned {f[3]} {f[2]} in {f[4][:14]} block {f[5]}; exact {f[9]} | row in csv and equal: {ok} | payout columns equal to the register: {ok2} {po}")
    print("  rows of the csv not found by me:", len(pr) - sum(1 for f in found if len(pr[(pr.wgnk_sender == f[0]) & (pr.wgnk_receiver == f[1]) & (pr.return_tx == f[4])]) == 1))
print("== B. unattributed_money")
have_csv = os.path.exists(WORKDIR + "/model/critique/unattributed_money.csv")
rows_of = collections.defaultdict(set); used_of = collections.defaultdict(set)
for r in J.itertuples():
    rows_of[r.tx_hash].add(r.address)
    for col in ("via_third_party", "lp_via_service"):
        x = getattr(r, col, "") or ""
        if x: used_of[r.tx_hash].update(x.split(";"))
    if r.via_detail:
        vd = json.loads(r.via_detail)
        for key in ("used", "opposite", "excluded"): used_of[r.tx_hash].update(x[0] for x in vd.get(key) or [])
my_rows_of = collections.defaultdict(set)
for r in rows: my_rows_of[r["tx"]].add(r["address"])
skip = INFRA | pools | BUILDERS | ROUTE_HOPS | ENTRY_POINTS | set(D.miner.values()) | {WETH, ZERO, WGNK}
mine = {}; strict = []; loose = []; n_tx = 0
for h in D.txs:
    b = D.block(h)
    if b < KEY_BLOCK or D.rcs[h].get("status") != "0x1": continue
    n_tx += 1; px = D.price(b); snd = D.txs[h]["from"].lower()
    tok = collections.defaultdict(lambda: collections.defaultdict(float)); dw = collections.defaultdict(float); other = set()
    for kind, t, f, to, amt, li in D.ledger(h):
        if t == "WGNK": dw[f] -= amt; dw[to] += amt
        elif t in ("USDT", "USDC", "DAI", "WETH", "ETH"): tok[f][t] -= amt; tok[to][t] += amt
        else: other.add(f); other.add(to)
    nft_first, nft_last, nft_any_to = {}, {}, set()
    for lg in sorted(D.rcs[h]["logs"], key=lambda z: hx(z.get("logIndex"))):
        tp = lg["topics"]
        if tp and tp[0] == T_TR and len(tp) == 4 and lg["address"] in (NPM_V3, POSM_V4):
            key = (lg["address"], tp[3]); nft_first.setdefault(key, "0x" + tp[1][-40:]); nft_last[key] = "0x" + tp[2][-40:]; nft_any_to.add("0x" + tp[2][-40:])
    for a in tok:
        m = sum(v * (px if k in ("ETH", "WETH") else 1.0) for k, v in tok[a].items())
        if abs(m) < 0.01: continue
        role = "tx_sender" if a == snd else ("nft_recipient" if a in nft_any_to else ("nft_sender" if a in set(nft_first.values()) else "other"))
        if h in lp_tx and role != "other" and a not in rows_of[h]:
            loose.append((h, b, a, role, round(m, 6), round(dw.get(a, 0.0), 9), a in skip, a in used_of[h], a in my_rows_of[h]))
        if abs(dw.get(a, 0.0)) >= 1.0 or a in skip or a in rows_of[h]: continue
        vals = [x for x in tok[a].values() if abs(x) > 1e-9]; one = bool(vals) and (all(x > 0 for x in vals) or all(x < 0 for x in vals))
        role2 = "tx_sender" if a == snd else ("nft_recipient" if a in nft_any_to else "other")
        if h in lp_tx and role2 != "other": kind = "liquidity operation: sender or NFT recipient without a row"
        elif a in other: kind = "moved tokens outside the currency list"
        elif not one: kind = "money in both directions"
        elif m > 0: kind = "only received money"
        elif role2 == "tx_sender": kind = "transaction sender, only paid"
        else: kind = "other payer"
        mine[(h, a)] = dict(block=b, window="A" if b <= T1_BLOCK else "B", is_lp_tx=h in lp_tx, role=role2, kind=kind, d_usd=round(m, 6), tokens={k: round(x, 9) for k, x in sorted(tok[a].items()) if abs(x) > 1e-12}, used=a in used_of[h])
        if kind.startswith("liquidity") and a not in used_of[h]: strict.append((h, b, a, role2, round(m, 6)))
unused = {k: v for k, v in mine.items() if not v["used"]}
print(f"transactions scanned: {n_tx} | my cases (no journal row, money >= 0.01 USD, WGNK change < 1, not infrastructure): {len(mine)} | of them used by a rule of the model (third-party payer / service): {len(mine) - len(unused)} | left: {len(unused)} in {len({k[0] for k in unused})} txs, {len({k[1] for k in unused})} addresses")
print("STRICT (liquidity tx: sender or NFT recipient with a money change and no row, not used by a rule):", len(strict), strict[:5])
print("LOOSE (liquidity tx: sender / NFT recipient / NFT sender with money change >= 0.01 and no row; no other filter):", len(loose))
for x in loose: print("   tx %s block %d addr %s role %s d_usd %s d_wgnk %s infra %s used_by_rule %s row_in_my_engine %s" % x)
if have_csv:
    U = pd.read_csv(WORKDIR + "/model/critique/unattributed_money.csv", keep_default_na=False); c = C["unattributed_money"]
    uk = {(r.tx_hash, r.address): r for r in U.itertuples()}
    print("csv rows:", len(U), "| only in csv:", len(set(uk) - set(unused)), sorted(set(uk) - set(unused))[:3], "| only mine:", len(set(unused) - set(uk)), sorted(set(unused) - set(uk))[:3])
    bad = [k for k in set(uk) & set(unused) if abs(uk[k].d_usd - unused[k]["d_usd"]) > 2e-6 or uk[k].kind != unused[k]["kind"] or uk[k].role != unused[k]["role"] or uk[k].window != unused[k]["window"] or bool(uk[k].is_lp_tx) != unused[k]["is_lp_tx"] or int(uk[k].block) != unused[k]["block"]
           or any(abs(json.loads(uk[k].tokens).get(t, 0.0) - unused[k]["tokens"].get(t, 0.0)) > 2e-9 for t in set(json.loads(uk[k].tokens)) | set(unused[k]["tokens"]))]
    print("rows compared:", len(set(uk) & set(unused)), "| differing in block/window/lp flag/role/kind/d_usd/tokens:", len(bad), bad[:3])
    paid = set(reg.index[reg.v1_paid | reg.v2_paid | reg.v3_paid]); ent = lambda a: OWN_POOLS.get(a, a)
    s = dict(cases=len(U), txs=U.tx_hash.nunique(), addresses=U.address.nunique(), by_kind={k: int(v) for k, v in sorted(U.kind.value_counts().items())}, lp_sender_or_nft_recipient_without_row=int(U.kind.str.startswith("liquidity operation").sum()),
             addresses_in_register=len(set(U.address) & set(reg.index)), addresses_with_a_payout=len({a for a in set(U.address) & set(reg.index) if a in paid or ent(a) in paid}))
    print("summary recomputed from csv:", s); print("  equal to critique.json:", {k: s[k] == c[k] for k in s}, "| lp_cases in json:", c["lp_cases"])
    print("  by window:", U.window.value_counts().to_dict(), "| lp-tx rows:", int((U.is_lp_tx.astype(str) == "True").sum()), "roles in lp-tx rows:", U[U.is_lp_tx.astype(str) == "True"].role.value_counts().to_dict(), "| sum |d_usd| by kind:", U.assign(a=U.d_usd.abs()).groupby("kind").a.sum().round(2).to_dict())
    # ---- 5 random rows of each kind, re-derived straight from the raw receipt (second decoder, not lib3.ledger)
    random.seed(20261211); MON = {USDT: ("USDT", 6), USDC: ("USDC", 6), DAI: ("DAI", 18), WETH: ("WETH", 18)}; nbad = 0; lines = []
    for kind in sorted(U.kind.unique()):
        idx = sorted(random.sample(list(U.index[U.kind == kind]), 5))
        for i in idx:
            r = U.loc[i]; h, a = r.tx_hash, r.address; rc, tx = D.rcs[h], D.txs[h]; px = D.price(int(tx["blockNumber"], 16)); t = collections.defaultdict(float); w = 0; oth = False; mv = []
            for lg in rc["logs"]:
                tp = lg["topics"]
                if not tp: continue
                if tp[0] == T_TR and len(tp) == 3:
                    f, to = "0x" + tp[1][-40:], "0x" + tp[2][-40:]; v = int(lg["data"], 16) if lg["data"] not in ("0x", "") else 0
                    if a not in (f, to) or f == to: continue
                    sg = (1 if to == a else -1)
                    if lg["address"] == WGNK: w += sg * v
                    elif lg["address"] in MON: sym, dec = MON[lg["address"]]; t[sym] += sg * v / 10 ** dec; mv.append(f"{'+' if sg > 0 else '-'}{v / 10 ** dec:.6f} {sym} {'from ' + f[:10] if sg > 0 else 'to ' + to[:10]}")
                    else: oth = True
                elif lg["address"] == WETH and tp[0] in (T_DEP, T_WD) and len(tp) == 2 and "0x" + tp[1][-40:] == a:
                    v = int(lg["data"], 16) / 1e18; sg = 1 if tp[0] == T_DEP else -1; t["WETH"] += sg * v; mv.append(f"{'+' if sg > 0 else '-'}{v:.9f} WETH {'wrap' if sg > 0 else 'unwrap'}")
            val = int(tx.get("value") or "0x0", 16) / 1e18
            if val and tx["from"].lower() == a: t["ETH"] -= val; mv.append(f"-{val:.9f} ETH tx value to {(tx.get('to') or '')[:10]}")
            if val and (tx.get("to") or "").lower() == a: t["ETH"] += val; mv.append(f"+{val:.9f} ETH tx value")
            for it in D.ints.get(h) or []:
                if it.get("isError") not in (None, "0"): continue
                v = int(it["value"]) / 1e18
                if v and it["from"] == a: t["ETH"] -= v; mv.append(f"-{v:.9f} ETH internal to {it['to'][:10]}")
                if v and it["to"] == a: t["ETH"] += v; mv.append(f"+{v:.9f} ETH internal from {it['from'][:10]}")
            usd = sum(v * (px if k in ("ETH", "WETH") else 1.0) for k, v in t.items()); ct = json.loads(r.tokens)
            vals = [x for x in t.values() if abs(x) > 1e-9]; one = bool(vals) and (all(x > 0 for x in vals) or all(x < 0 for x in vals)); is_s = tx["from"].lower() == a
            k2 = "moved tokens outside the currency list" if oth else ("money in both directions" if not one else ("only received money" if usd > 0 else ("transaction sender, only paid" if is_s else "other payer")))
            ok = abs(usd - r.d_usd) < 2e-6 and all(abs(ct.get(k, 0.0) - t.get(k, 0.0)) < 2e-9 for k in set(ct) | set(t)) and w == 0 and a not in rows_of[h] and (r.role == "tx_sender") == is_s and (k2 == kind or bool(r.is_lp_tx))
            nbad += (not ok); lines.append(f"  [{'ok' if ok else 'BAD'}] {kind} | tx {h} | {a} | role {r.role} | csv d_usd {r.d_usd} | mine {usd:.6f} | WGNK change {w} | journal row: {a in rows_of[h]} | " + "; ".join(mv[:6]) + (" …" if len(mv) > 6 else ""))
    print("sample check, 5 random rows of each kind (seed 20261211):", len(lines), "rows | not confirmed:", nbad)
    open(f"/out/audit_sample_{TAG}.txt", "w").write("\n".join(lines) + "\n")
    for l in lines: print(l[:330])
