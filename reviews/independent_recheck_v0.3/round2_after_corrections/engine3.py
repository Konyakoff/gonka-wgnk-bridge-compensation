"""v0.3 recheck: the v0.2 reviewer engine (r3_engine.py, kept as r3_engine_orig.py) + rule C-16 added by the v0.3 re-checker.
Round 3: fully independent recomputation. Own ledger (lib.Data) -> own attribution/valuation (rules agreed in rounds 1-2,
written here from scratch) -> own formula -> payout per address with NO grouping (only private pool + creator pairs).
Inputs not recomputed here: liquidity-position amounts (lp_positions: numerically identical to v0.1, checked) and raw data."""
import sys, os, json, collections; sys.path.insert(0, "/out")
import pandas as pd
from lib3 import *
C16 = os.environ.get("C16", "1") == "1"      # v0.3 rule C-16 on/off (off reproduces the v0.2 rules)
C16_STRICT_W = os.environ.get("C16_STRICT_W", "1") == "1"   # sender WGNK change must be exactly zero (else: below 1 WGNK)
ZERO = "0x0000000000000000000000000000000000000000"
NPM_V3 = "0xc36442b4a4522e871399cd717abdd847ab11fe88"; POSM_V4 = "0xbd216513d74c8cf14cf4747e6aaa6420ff64ee9e"
INFRA = {ZERO, WGNK, PM, NPM_V3, POSM_V4, WETH, "0x000000000022d473030f116ddee9f6b43ac78ba3", "0x66a9893cc07d91d95644aedd05d03f95e1dba8af", "0x3fc91a3afd70395cd496c647d5a6cc9d4b2b7fad",
         "0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45", "0xe592427a0aece92de3edee1f18e0157c05861564", "0x111111125421ca6dc452d289314280a0f8842a65", "0x9008d19f58aabd9ed0d60971565aa8510560ab41",
         "0x881d40237659c251811cec9c364ef91dc08d300c", "0xdef1c0ded9bec7f1a1670819833240f027b25eff", "0x6131b5fae19ea4f9d964eac0408e4408b66337b5", "0x00000011f84b9aa48e5f8aa8b9897600006289be",
         "0x23617e59a5925b2a4bf75d73ff6711cd0b29de85", "0x0000000071727de22e5e9d8baf0edac6f37da032", "0x4337084d9e255ff0702461cf8895ce9e3b5ff108"}
ENTRY_POINTS = {"0x0000000071727de22e5e9d8baf0edac6f37da032", "0x4337084d9e255ff0702461cf8895ce9e3b5ff108"}
BUILDERS = {"0x4838b106fce9647bdf1e7877bf73ce8b0bad5f97", "0x95222290dd7278aa3ddd389cc1e1d165cc4bafe5", "0xdafea492d9c6733ae3d56b7ed1adb60692c98bc5",
            "0x1f9090aae28b8a3dceadf281b0f12828e676c326", "0x388c818ca8b9251b393131c08a736a67ccb19297", "0xdf1fb1568b77207524d6f0cffff7a269d0aa9cc1"}
ROUTE_HOPS = {"0xf6e72db5454dd049d0788e411b06cfaf16853042", "0x37305b1cd40574e4c5ce33f8e8306be057fd7341", "0xef87f4608e601e8564800265aee1c1ffadf73283", "0xa250cc729bb3323e7933022a67b52200fe354767",
              "0x7c280dbdef569e96c7919251bd2b0edf0734c5a8", "0xe0a80d35bb6618cba260120b279d357978c42bce", "0x0492560fa7cfd6a85e50d8be3f77318994f8f429"}
OWN_POOLS = {"0xf7c99bdbdbde5a179d78b0fb9c72932348ccfb68": "0xb2423de403f9944cde3799daff8ed2f6d78f8e76", "0x115d27453a4f8283ac18100aed0ca694fada1717": "0x437a7520c38d794cf9d5fbe01ae4ea99d04d55d8",
             # third pair (found in round 3 of the v0.2 recheck, in the published v0.2 since then; both payouts are 0 either way)
             "0xeba0c31afa192c7921320598c8cc4506c0cfe6d1": "0xcc2ba2b5e06f9d938546b8ceaf2c5f81be704907"}
HACKERS = {"0x6650a1cb0c3b970a0e4ced26984fe06db7844d80", "0xde356f654e9b6ebcc7e3af869e5168885293434a"}
MONEYK = ("USDT", "USDC", "DAI", "WETH", "ETH"); AL = {"WETH": "ETH", "ETH": "ETH", "USDT": "USDT", "USDC": "USDC", "DAI": "DAI"}
CRUMB = 0.10

def engine(D):
    lp = pd.read_parquet(R + "db/lp_events.parquet"); v4m = pd.read_parquet(R + "eth/v4_modify.parquet")
    lp_tx = set(lp[(lp.block_number >= KEY_BLOCK) & (lp.pool_version == "v3")].tx_hash.str.lower()) | set(v4m[v4m.block_number >= KEY_BLOCK].tx_hash)
    pools = set(D.v3pools) | {PM}; miners = set(D.miner.values())
    out = []
    for h in D.txs:
        b = D.block(h)
        if b < KEY_BLOCK: continue
        px = D.price(b); fee_rcpt = D.miner.get(str(b))
        tok = collections.defaultdict(lambda: collections.defaultdict(float)); dw = collections.defaultdict(float)
        other_out, other_in, touch = set(), set(), set(); ep_in = collections.defaultdict(float)
        for kind, t, f, to, amt, li in D.ledger(h):
            if t == "WGNK":
                dw[f] -= amt; dw[to] += amt
            elif t in MONEYK:
                tok[f][t] -= amt; tok[to][t] += amt
                if kind == "internal" and f in ENTRY_POINTS: ep_in[to] += amt * px
            else:
                other_out.add(f); other_in.add(to)
            if kind == "erc20" and (t == "WGNK" or t in ("USDT", "USDC", "DAI", "WETH")):
                if f in pools: touch.add(to)
                if to in pools: touch.add(f)
        other_tok = other_out | other_in
        usd = lambda a: sum(v * (px if k in ("ETH", "WETH") else 1.0) for k, v in tok[a].items())
        dm = {a: usd(a) for a in list(tok)}
        movers = sorted(a for a, v in dw.items() if abs(v) >= 1.0 and a not in INFRA and a not in pools)
        cand = sorted(set(movers) | ({a for a in touch if a not in INFRA and a not in pools} if h in lp_tx else set()))
        # ---- v0.3, C-16 (written from TZ-16, not from the model code): liquidity added / removed through a service.
        # The transaction sender is a party if: not a party by the old rules; his WGNK did not change; he only paid money
        # (>= 0.01 USD) and a position NFT (Uniswap v3 NPM / v4 PositionManager) minted or moved in this transaction is his at
        # its end. Mirror: he only received money and a position NFT was his before the transaction (it left him here).
        # The address that took the sender's money directly (gave it to him directly) is then not a party of this transaction.
        svc = {}
        if C16 and h in lp_tx:
            snd = (D.txs[h].get("from") or "").lower()
            w_ok = (abs(dw.get(snd, 0.0)) < 1e-12) if C16_STRICT_W else (abs(dw.get(snd, 0.0)) < 1.0)
            if snd not in cand and snd not in INFRA and snd not in pools and w_ok and abs(dm.get(snd, 0.0)) >= 0.01:
                vals = [v for k, v in tok[snd].items() if k in ("USDT", "USDC", "DAI")] + [tok[snd].get("ETH", 0.0) + tok[snd].get("WETH", 0.0)]
                vals = [v for v in vals if abs(v) > 1e-9]
                nft_first, nft_last = {}, {}
                for lg in sorted(D.rcs[h]["logs"], key=lambda z: hx(z.get("logIndex"))):
                    tp = lg["topics"]
                    if tp and tp[0] == T_TR and len(tp) == 4 and lg["address"] in (NPM_V3, POSM_V4):
                        key = (lg["address"], tp[3]); nft_first.setdefault(key, "0x" + tp[1][-40:]); nft_last[key] = "0x" + tp[2][-40:]
                pays = bool(vals) and all(v < 0 for v in vals) and snd in set(nft_last.values())
                gets = bool(vals) and all(v > 0 for v in vals) and snd in set(nft_first.values())
                if pays or gets:
                    hops = set()
                    for kind, t, f, to, amt, li in D.ledger(h):
                        if t not in MONEYK or kind not in ("erc20", "value", "internal"): continue
                        if pays and f == snd: hops.add(to)
                        if gets and to == snd: hops.add(f)
                    cand = sorted((set(cand) - hops) | {snd}); svc[snd] = ";".join(sorted(hops))
        res = {a: {k: v for k, v in tok[a].items()} for a in cand}
        via, how = {}, {}
        if h not in lp_tx and movers:
            nm0 = {a for a in movers if abs(dm.get(a, 0.0)) < 0.01}
            def one_sided(x):
                vals = [v for k, v in tok[x].items() if k in ("USDT", "USDC", "DAI")] + [tok[x].get("ETH", 0.0) + tok[x].get("WETH", 0.0)]
                vals = [v for v in vals if abs(v) > 1e-9]
                return bool(vals) and (all(v > 0 for v in vals) or all(v < 0 for v in vals))
            only_eth = lambda x: {AL[k] for k, v in tok[x].items() if abs(v) > 1e-12} == {"ETH"}
            tips = sum(dm[f] for f in ({fee_rcpt} | (BUILDERS & miners)) - {None} if dm.get(f, 0.0) > 0)
            pure0 = [x for x, v in dm.items() if x not in INFRA and x not in pools and x not in other_tok and x not in BUILDERS and abs(dw.get(x, 0.0)) < 1.0 and abs(v) >= 0.01 and one_sided(x)]
            excl = set()
            for x in pure0:
                if x == fee_rcpt or x in ROUTE_HOPS: excl.add(x)
                elif dm[x] > 0 and ep_in.get(x, 0.0) > 0 and dm[x] - ep_in[x] < 0.01: excl.add(x)                 # gas refund to a bundler
                elif dm[x] < 0 and tips > 0 and only_eth(x) and tips >= 0.99 * abs(dm[x]): excl.add(x)            # paid only a builder tip
            pure = [x for x in pure0 if x not in excl]
            sg = lambda a: 1 if dw[a] > 0 else -1
            side_w = {1: sum(dw[a] for a in movers if dw[a] > 0), -1: sum(-dw[a] for a in movers if dw[a] < 0)}
            crumb = {a for a in movers if abs(dw[a]) < CRUMB * side_w[sg(a)]}
            vadd = {}
            cur = {a: dict(res[a]) for a in movers}; cdm = dict(dm)
            for sign in (1, -1):
                others = [x for x in pure if (dm[x] < 0) == (sign > 0)]
                ms = [a for a in movers if a in nm0 and sg(a) == sign and a not in crumb]
                if not ms or not others: continue
                if sign < 0 and len(ms) == 1 and len(others) > 1: others = [max(others, key=lambda x: abs(dm[x]))]
                tw = sum(abs(dw[a]) for a in ms)
                for a in ms:
                    sh = abs(dw[a]) / tw; add = collections.defaultdict(float)
                    for x in others:
                        for k, v in tok[x].items(): add[k] += v * sh
                    for k, v in add.items(): cur[a][k] = cur[a].get(k, 0.0) + v
                    u = sum(dm[x] for x in others) * sh; cdm[a] = cdm.get(a, 0.0) + u
                    vadd[a] = (dict(add), u); via[a] = ";".join(sorted(others))
            legs = {1: [0.0, 0.0], -1: [0.0, 0.0]}
            for l in D.pool_legs(h):
                if l["usd"] is None: continue
                s_ = 1 if l["wgnk"] < 0 else -1; legs[s_][0] += l["usd"]; legs[s_][1] += abs(l["wgnk"])
            fee_set = ({fee_rcpt} | BUILDERS) - {None}
            def recv():
                return [x for x, v in cdm.items() if v >= 0.01 and x not in INFRA and x not in pools and x not in fee_set and x not in ROUTE_HOPS and x not in excl
                        and abs(dw.get(x, 0.0)) < 1.0 and x not in movers and one_sided(x)]
            comp_of = lambda x: {AL[k]: abs(v) for k, v in tok[x].items() if abs(v) > 1e-12}
            def comp_sum(x):
                c = collections.defaultdict(float)
                for k, v in tok[x].items():
                    if abs(v) > 1e-12: c[AL[k]] += abs(v)
                return dict(c)
            for sign in (1, -1):
                same = [a for a in movers if sg(a) == sign]; mains = [a for a in same if a not in crumb]
                if not mains: continue
                opp = [a for a in movers if sg(a) != sign and a not in crumb]
                top_main = max(mains, key=lambda z: abs(dw[z])); crumbs_w = sum(abs(dw[x]) for x in same if x in crumb and x in nm0)
                any_tok = bool(other_out) if sign > 0 else bool(other_in); L_usd, L_w = legs[sign]
                for a in mains:
                    if a not in nm0: continue
                    w_eff = abs(dw[a]) + (crumbs_w if a == top_main else 0.0)
                    own_tok = (a in other_out) if sign > 0 else (a in other_in)
                    clean = all(x in nm0 and x not in via for x in same if x != a) and not any((x in other_out or x in other_in) for x in same if x != a)
                    val = comp = hw = None
                    if L_w > 0:
                        third = any_tok and clean and a == top_main and w_eff >= 0.5 * L_w and not own_tok
                        if own_tok or third:
                            sh = min(1.0, w_eff / L_w)
                            if a == top_main and len(mains) == 1 and sh >= 0.9: sh = 1.0
                            val = L_usd * sh; comp, hw = {"USDT": val}, "pool_leg"
                            if sign < 0:
                                rc = [x for x in recv() if x in other_tok]
                                if rc:
                                    tr = max(rc, key=lambda x: cdm[x])
                                    if cdm[tr] >= 0.5 * val: val, hw, comp = cdm[tr] * (sh if len(mains) > 1 else 1.0), "route_leg", comp_sum(tr)
                                    else: val = max(0.0, val - sum(cdm[x] for x in rc) * sh); comp = {"USDT": val}
                    elif a == top_main and len(mains) == 1 and len(opp) == 1 and abs(side_w[sign] - side_w[-sign]) <= 0.02 * side_w[-sign]:
                        o = opp[0]
                        if sign > 0 and o not in nm0 and o not in via and cdm[o] > 0 and (own_tok or (any_tok and clean)): val, hw, comp = abs(cdm[o]), "counterparty", comp_sum(o)
                        elif own_tok:
                            rc = recv()
                            if rc:
                                tr = max(rc, key=lambda x: cdm[x]); val, hw, comp = cdm[tr], "route_leg", comp_sum(tr)
                    if val is None or val < 0.01: continue
                    if a in via:
                        if abs(vadd[a][1]) * 4 > val: continue
                        for k, v in vadd[a][0].items(): cur[a][k] -= v
                        cdm[a] -= vadd[a][1]; via.pop(a)
                    base_usd = sum(v * (px if k == "ETH" else 1.0) for k, v in comp.items())
                    sc = val / base_usd if base_usd > 0 else 1.0
                    for k, v in comp.items():
                        kk = "USDT" if hw == "pool_leg" else k
                        cur[a][kk] = cur[a].get(kk, 0.0) + (-sign) * v * (1.0 if hw == "pool_leg" else sc)
                    cdm[a] = cdm.get(a, 0.0) - sign * val; how[a] = hw
            for a in movers: res[a] = cur[a]
        for a in cand:
            t = collections.defaultdict(float)
            for k, v in res[a].items(): t[AL[k]] += round(v, 9)
            out.append(dict(tx=h, block=b, address=a, d_wgnk=dw.get(a, 0.0), tok={k: v for k, v in t.items() if abs(v) > 1e-12}, eth_usd=px, ts=float(D.bts[str(b)]), via=via.get(a), how=how.get(a), is_lp=h in lp_tx, svc=svc.get(a)))
    return out
