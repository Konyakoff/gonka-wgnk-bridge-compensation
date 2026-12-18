"""Step 2 (R4, part a): liquidity positions at the three blocks (snapshot 26,443,612; T1 26,445,519; end 26,476,573)
recomputed from the raw files only: lp_fees (liquidity, owed tokens + uncollected fees), lp_extra / v4_extra (slot0, owners),
tick ranges from the event logs (lp_events.parquet, lp_extra.npm_events, v4_modify.parquet). Own integer TickMath and
exact fractions. The model code is not imported; model/lp_positions.csv is read only at the end, for the comparison."""
import json, gzip, collections, sys
from fractions import Fraction as F
import pandas as pd
R = "/repo/data/raw/"
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
SYM = {"0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6), "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6),
       "0x0000000000000000000000000000000000000000": ("ETH", 18), "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": ("ETH", 18),
       "0x6b175474e89094c44da98b954eedeac495271d0f": ("DAI", 18)}
NPM = "0xc36442b4a4522e871399cd717abdd847ab11fe88"
j = lambda p: json.load(gzip.open(R + p))
le, lf, v4 = j("eth/lp_extra.json.gz"), j("eth/lp_fees.json.gz"), j("eth/v4_extra.json.gz")
Q96 = 1 << 96

def sqrt_ratio_at_tick(tick):
    """Uniswap TickMath.getSqrtRatioAtTick, integer arithmetic (Q64.96)."""
    a = abs(tick); assert a <= 887272
    r = 0xfffcb933bd6fad37aa2d162d1a594001 if a & 1 else 1 << 128
    for bit, c in ((0x2, 0xfff97272373d413259a46990580e213a), (0x4, 0xfff2e50f5f656932ef12357cf3c7fdcc), (0x8, 0xffe5caca7e10e4e61c3624eaa0941cd0),
                   (0x10, 0xffcb9843d60f6159c9db58835c926644), (0x20, 0xff973b41fa98c081472e6896dfb254c0), (0x40, 0xff2ea16466c96a3843ec78b326b52861),
                   (0x80, 0xfe5dee046a99a2a811c461f1969c3053), (0x100, 0xfcbe86c7900a88aedcffc83b479aa3a4), (0x200, 0xf987a7253ac413176f2b074cf7815e54),
                   (0x400, 0xf3392b0822b70005940c7a398e4b70f3), (0x800, 0xe7159475a2c29b7443b29c7fa6e889d9), (0x1000, 0xd097f3bdfd2022b8845ad8f792aa5825),
                   (0x2000, 0xa9f746462d870fdf8a65dc1f90e061e5), (0x4000, 0x70d869a156d2a1b890bb3df62baf32f7), (0x8000, 0x31be135f97d08fd981231505542fcfa6),
                   (0x10000, 0x9aa508b5b7a84e1c677de54f3e99bc9), (0x20000, 0x5d6af8dedb81196699c329225ee604), (0x40000, 0x2216e584f5fa1ea926041bedfe98),
                   (0x80000, 0x48a170391f7dc42444e8fa2)):
        if a & bit: r = (r * c) >> 128
    if tick > 0: r = ((1 << 256) - 1) // r
    return (r >> 32) + (1 if r % (1 << 32) else 0)
assert sqrt_ratio_at_tick(-887272) == 4295128739 and sqrt_ratio_at_tick(887272) == 1461446703485210103287273052203988822378723970342
assert sqrt_ratio_at_tick(0) == Q96

def amounts(L, sp, tl, tu):
    """token0 and token1 held by liquidity L in [tl, tu) at sqrt price sp (raw units, exact fractions)."""
    sa, sb = sqrt_ratio_at_tick(tl), sqrt_ratio_at_tick(tu)
    if L == 0: return F(0), F(0)
    if sp <= sa: return F(L * (sb - sa) * Q96, sa * sb), F(0)
    if sp >= sb: return F(0), F(L * (sb - sa), Q96)
    return F(L * (sb - sp) * Q96, sp * sb), F(L * (sp - sa), Q96)

pools = pd.read_parquet(R + "db/pools.parquet")
v3pool = {r.pool_id.lower(): (r.token0.lower(), r.token1.lower()) for r in pools[pools.version == "v3"].itertuples()}
v4pool = {p["pool_id"]: (p["currency0"], p["currency1"]) for p in v4["pools"]}
slot0 = dict(le["slot0"]); slot0.update(v4["slot0"])
lpev = pd.read_parquet(R + "db/lp_events.parquet"); vm = pd.read_parquet(R + "eth/v4_modify.parquet")
# ---- tick ranges
# v3 NFT: the pool Mint (owner = NPM) that precedes the NPM IncreaseLiquidity event of the token in the same transaction
mints = lpev[(lpev.event == "mint") & (lpev.pool_version == "v3")]
nft_range = {}
for e in le["npm_events"]:
    if e["kind"] != "increase": continue
    c = mints[(mints.tx_hash.str.lower() == e["tx_hash"]) & (mints.log_index < e["log_index"]) & (mints.owner.str.lower() == NPM)]
    if not len(c): print("  no pool mint for NPM increase", e["tx_hash"], e["token_id"]); continue
    m = c.sort_values("log_index").iloc[-1]
    rng = (m.pool_id.lower(), int(m.tick_lower), int(m.tick_upper))
    if nft_range.setdefault(e["token_id"], rng) != rng: print("  CONFLICT range for token", e["token_id"], nft_range[e["token_id"]], rng)
v4_range = {}
for r in vm.itertuples():
    k = (r.pool_id, int(r.salt, 16)); rng = (int(r.tick_lower), int(r.tick_upper))
    if v4_range.setdefault(k, rng) != rng: print("  CONFLICT v4 range", k)
# liquidity from the logs (cross-check of lp_fees 'liq'): running sums up to each block
BLK = {"snap": 26443612, "t1": 26445519, "end": 26476573}
rows = []; liq_bad = 0
def add(pos, ver, pool, tl, tu, state, L, x0, x1, owner):
    t0, t1 = (v3pool if ver == "v3" else v4pool)[pool]
    z0 = slot0[pool].get(state)
    if not z0 or not z0.get("sqrt_price_x96") or int(z0["sqrt_price_x96"]) == 0:      # the pool did not exist at this block
        assert L == 0 and x0 == 0 and x1 == 0, (pos, state); sp = sqrt_ratio_at_tick(tl)
    else: sp = int(z0["sqrt_price_x96"])
    a0, a1 = amounts(L, sp, tl, tu); a0 += x0; a1 += x1
    w, o, ot = (a0, a1, t1) if t0 == WGNK else (a1, a0, t0)
    sym, dec = SYM.get(ot, (ot, 18))
    rows.append(dict(pos=pos, version=ver, pool_id=pool, tick_lower=tl, tick_upper=tu, state=state, liquidity=L, owner=owner or "",
                     wgnk=w / 10 ** 9, money_token=sym, money_amount=o / 10 ** dec, priced=ot in SYM, in_range=sqrt_ratio_at_tick(tl) < sp < sqrt_ratio_at_tick(tu)))
for key, st in lf["v3own"].items():
    _, pool, owner, tl, tu = key.split(":")
    for s in BLK: add(key, "v3", pool, int(tl), int(tu), s, int(st[s]["liq"]), int(st[s]["extra0"]), int(st[s]["extra1"]), owner)
for key, st in lf["v3nft"].items():
    tid = int(key.split(":")[1])
    if tid not in nft_range:
        if any(int(st[s]["liq"]) or int(st[s]["extra0"]) or int(st[s]["extra1"]) for s in BLK): print("  NFT with value and no range", key)
        continue
    pool, tl, tu = nft_range[tid]
    for s in BLK:
        z = st.get(s) or {"liq": "0", "extra0": "0", "extra1": "0", "pool": pool}     # a token minted after the block has no state there
        assert z["pool"] == pool, key
        add(key, "v3", pool, tl, tu, s, int(z["liq"]), int(z["extra0"]), int(z["extra1"]), le["owners"].get(key, {}).get(s))
for key, st in lf["v4"].items():
    pool, tk = key.split("|"); tid = int(tk.split(":")[1]); tl, tu = v4_range[(pool, tid)]
    for s in BLK: add(tk, "v4", pool, tl, tu, s, int(st[s]["liq"]), int(st[s]["extra0"]), int(st[s]["extra1"]), v4["owners"].get(tk, {}).get(s))
# ---- liquidity of every position from the event logs up to each block (independent of lp_fees 'liq')
ev_liq = collections.defaultdict(lambda: collections.defaultdict(int))
for r in lpev[lpev.pool_version == "v3"].itertuples():
    if r.event not in ("mint", "burn") or r.owner.lower() == NPM: continue
    k = f"own:{r.pool_id.lower()}:{r.owner.lower()}:{int(r.tick_lower)}:{int(r.tick_upper)}"
    for s, b in BLK.items():
        if r.block_number <= b: ev_liq[k][s] += abs(int(r.liquidity_delta)) * (1 if r.event == "mint" else -1)
for r in vm.itertuples():
    k = f"v4:{int(r.salt, 16)}"
    for s, b in BLK.items():
        if r.block_number <= b: ev_liq[k][s] += int(r.liquidity_delta)
# NFT liquidity from the NPM events (IncreaseLiquidity / DecreaseLiquidity carry the liquidity in the first data word)
txblk = {r.tx_hash.lower(): int(r.block_number) for r in lpev.itertuples()}
for e in le["npm_events"]:
    if e["kind"] not in ("increase", "decrease"): continue
    b = txblk.get(e["tx_hash"]); L = int(e["data"][2:66], 16)
    if b is None: print("  NPM event in a transaction without a pool event", e["tx_hash"]); continue
    for s, bb in BLK.items():
        if b <= bb: ev_liq[f"v3:{e['token_id']}"][s] += L if e["kind"] == "increase" else -L
have = {x["pos"] for x in rows}
for k in sorted(set(ev_liq) - have): print("  position in the event logs, not in lp_fees:", k, dict(ev_liq[k]))
nl = 0
for x in rows:
    if True:
        nl += 1
        if ev_liq[x["pos"]][x["state"]] != x["liquidity"]: liq_bad += 1; print("  LIQ from logs differs", x["pos"], x["state"], ev_liq[x["pos"]][x["state"]], x["liquidity"])
print("positions:", len(rows) // 3, "| rows:", len(rows), "| liquidity cross-checked against the event logs (direct v3, v3 NFT, v4):", nl, "rows, differences", liq_bad)
mine = pd.DataFrame(rows)
out = mine.copy(); out["wgnk"] = out.wgnk.map(float); out["money_amount"] = out.money_amount.map(float); out.to_csv("/out/my_lp_positions.csv", index=False)
import pickle; pickle.dump(rows, open("/out/my_lp_positions.pkl", "wb"))
# ---- pool totals against the pool balances (v3 pools)
for pool, (t0, t1) in v3pool.items():
    for s in BLK:
        m = mine[(mine.pool_id == pool) & (mine.state == s)]
        bw = le["pool_balances"][pool][s][WGNK] / 1e9; bu = le["pool_balances"][pool][s][t1 if t0 == WGNK else t0] / 1e6
        print(f"  pool {pool[:10]} {s}: positions WGNK {float(sum(m.wgnk)):.6f} vs balance {bw:.6f} (gap {bw - float(sum(m.wgnk)):.6f}); USDT {float(sum(m.money_amount)):.6f} vs balance {bu:.6f} (gap {bu - float(sum(m.money_amount)):.6f})")
# ---- comparison with the package table (diagnostic)
pk = pd.read_csv("/repo/model/lp_positions.csv", keep_default_na=False)
pk = pk[~pk.pos.str.startswith("npm?")]
pm = {(r.pos, r.state): r for r in pk.itertuples()}; mm = {(r["pos"], r["state"]): r for r in rows}
print("package rows (without empty npm? placeholders):", len(pm), "| mine:", len(mm), "| only package:", sorted(set(pm) - set(mm))[:5], "| only mine:", sorted(set(mm) - set(pm))[:5])
bad = 0; mxw = mxm = 0.0
for k in sorted(set(pm) & set(mm)):
    p, m = pm[k], mm[k]
    dw = abs(float(p.wgnk) - float(m["wgnk"])); dmn = abs(float(p.money_amount) - float(m["money_amount"])); mxw = max(mxw, dw); mxm = max(mxm, dmn)
    oth = (int(p.liquidity) != m["liquidity"]) or (p.owner or "") != m["owner"] or int(p.tick_lower) != m["tick_lower"] or int(p.tick_upper) != m["tick_upper"] or p.money_token != (m["money_token"] if m["priced"] else p.money_token)
    if dw > 1e-6 or dmn > 1e-6 or oth:
        bad += 1; print("  DIFF", k, "wgnk", p.wgnk, float(m["wgnk"]), "money", p.money_token, p.money_amount, float(m["money_amount"]), "liq", p.liquidity, m["liquidity"], "owner", p.owner, m["owner"])
print("rows compared:", len(set(pm) & set(mm)), "| differing (>1e-6 or liquidity/owner/ticks):", bad, "| max diff WGNK %.3e, money %.3e" % (mxw, mxm))
ch = mine[mine.state.isin(["t1", "end"])].pivot_table(index="pos", columns="state", values=["wgnk", "money_amount", "liquidity"], aggfunc="first")
print("positions whose content differs between T1 and the end block:", int(((ch["wgnk"]["t1"] != ch["wgnk"]["end"]) | (ch["money_amount"]["t1"] != ch["money_amount"]["end"])).sum()))
