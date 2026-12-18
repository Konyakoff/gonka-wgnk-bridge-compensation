"""Independent raw ledger (does not import the model code). Copy of lib3.py of the published re-check of v0.3 (reviews/independent_recheck_v0.3/round2_after_corrections); changed here: default WORKDIR and END_BLOCK (window B ends at block 26,476,573, R4)."""
import json, gzip, os, collections, pandas as pd
WORKDIR = os.environ.get("WORKDIR", "/repo")
R = WORKDIR + "/data/raw/"
WGNK = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
USDT = "0xdac17f958d2ee523a2206206994597c13d831ec7"; USDC = "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48"
WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"; DAI = "0x6b175474e89094c44da98b954eedeac495271d0f"
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
SYM = {WGNK: ("WGNK", 9), USDT: ("USDT", 6), USDC: ("USDC", 6), WETH: ("WETH", 18), DAI: ("DAI", 18)}
T_TR = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
T_DEP = "0xe1fffcc4923d04b559f4d29a8bfc6cda04eb5b0d3c460751c2402c5c5cc9109c"
T_WD = "0x7fcf532c15f0a6db0bd6d0e038bea71d30d808c7d98cb3bf7268a95bf5081b65"
T_V3SWAP = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
T_V4SWAP = "0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f"
T1_BLOCK = 26445519; KEY_BLOCK = 26443607; END_BLOCK = 26476573
hx = lambda x: int(x, 16) if isinstance(x, str) else int(x or 0)
def s256(x):
    v = int(x, 16); return v - (1 << 256) if v >> 255 else v

class Data:
    def __init__(self):
        j = lambda p: json.load(gzip.open(R + p + ".gz")) if os.path.exists(R + p + ".gz") else json.load(open(R + p))
        self.txs, self.rcs, self.ints = j("eth/post_txs.json"), j("eth/post_receipts.json"), j("eth/post_internal.json")
        self.px = {int(k): v for k, v in j("eth/eth_usd.json").items()}
        self.miner = j("eth/block_miner.json"); self.bts = j("eth/block_ts.json")
        self.meta = j("meta.json")
        self.v4pools = {p["pool_id"]: p for p in j("eth/v4_extra.json")["pools"]}
        self.pools = pd.read_parquet(R + "db/pools.parquet")
        self.v3pools = set(self.pools[self.pools.version == "v3"].pool_id.str.lower())
    def price(self, block):
        b = block // 25 * 25
        if b in self.px: return self.px[b]
        return self.px[min(self.px, key=lambda k: abs(k - b))]
    def block(self, h): return hx(self.txs[h]["blockNumber"])
    def ledger(self, h):
        """list of movements: (kind, token, from, to, amount, logIndex)"""
        rc, tx = self.rcs[h], self.txs[h]
        mv = []
        for lg in rc["logs"]:
            a = lg["address"]; t0 = lg["topics"][0] if lg["topics"] else None
            li = hx(lg.get("logIndex"))
            if t0 == T_TR and len(lg["topics"]) == 3:
                f, to = "0x" + lg["topics"][1][-40:], "0x" + lg["topics"][2][-40:]
                v = hx(lg["data"]) if lg["data"] not in ("0x", "") else 0
                if a in SYM:
                    s, dec = SYM[a]; mv.append(("erc20", s, f, to, v / 10 ** dec, li))
                else:
                    mv.append(("erc20", a, f, to, v, li))
            elif a == WETH and t0 in (T_DEP, T_WD) and len(lg["topics"]) == 2:
                who = "0x" + lg["topics"][1][-40:]; v = hx(lg["data"]) / 1e18
                if t0 == T_DEP: mv.append(("wrap", "WETH", WETH, who, v, li))
                else: mv.append(("unwrap", "WETH", who, WETH, v, li))
        val = hx(tx.get("value")) / 1e18
        if val: mv.append(("value", "ETH", tx["from"].lower(), (tx.get("to") or "").lower(), val, -1))
        for it in self.ints.get(h) or []:
            if it.get("isError") not in (None, "0"): continue
            v = int(it["value"]) / 1e18
            if v: mv.append(("internal", "ETH", it["from"], it["to"], v, -1))
        return mv
    def nets(self, h):
        """address -> token -> net. ETH and WETH kept separate + 'OTHER:<addr>' for untracked tokens (raw units)"""
        n = collections.defaultdict(lambda: collections.defaultdict(float))
        for kind, tokn, f, to, v, li in self.ledger(h):
            n[f][tokn] -= v; n[to][tokn] += v
        return n
    def pool_legs(self, h):
        """WGNK pool swap legs of the tx: list of dict(version,pool,wgnk (pool's delta, + = pool received WGNK), other token, other amount(pool's delta), usd)"""
        out = []; px = self.price(self.block(h))
        for lg in self.rcs[h]["logs"]:
            t0 = lg["topics"][0] if lg["topics"] else None
            if t0 == T_V3SWAP and lg["address"] in self.v3pools:
                a0, a1 = s256(lg["data"][2:66]), s256(lg["data"][66:130])
                p = self.pools[self.pools.pool_id == lg["address"]].iloc[0]
                w, o, ot = (a0, a1, p.token1) if p.token0 == WGNK else (a1, a0, p.token0)
                out.append(dict(ver="v3", pool=lg["address"], wgnk=w / 1e9, other=ot, amt=o, usd=self._usd(ot, o, px), li=hx(lg["logIndex"])))
            elif t0 == T_V4SWAP and lg["address"] == PM and lg["topics"][1] in self.v4pools:
                p = self.v4pools[lg["topics"][1]]
                a0, a1 = s256(lg["data"][2:66]), s256(lg["data"][66:130])
                # v4: amounts are from swapper's perspective (negative = swapper pays) -> pool delta = -amount
                w, o, ot = (a0, a1, p["currency1"]) if p["currency0"] == WGNK else (a1, a0, p["currency0"])
                out.append(dict(ver="v4", pool=lg["topics"][1], wgnk=-w / 1e9, other=ot, amt=-o, usd=self._usd(ot, o, px), li=hx(lg["logIndex"])))
        return out
    def _usd(self, tok, raw, px):
        if tok in (USDT, USDC): return abs(raw) / 1e6
        if tok == DAI: return abs(raw) / 1e18
        if tok in (WETH, "0x0000000000000000000000000000000000000000"): return abs(raw) / 1e18 * px
        return None
    def money_usd(self, toks, px):
        return sum(v * (px if k in ("ETH", "WETH") else 1.0) for k, v in toks.items() if k in ("USDT", "USDC", "DAI", "ETH", "WETH"))

def dump(D, h, focus=None, show_other=True):
    tx = D.txs[h]; b = D.block(h)
    print(f"\n=== {h} block {b} win {'A' if b <= T1_BLOCK else 'B'} from {tx['from']} to {tx.get('to')} px {D.price(b)} miner {D.miner.get(str(b))}")
    for kind, tokn, f, to, v, li in sorted(D.ledger(h), key=lambda m: m[5]):
        if not show_other and tokn.startswith("0x"): continue
        print(f"  {li:>4} {kind:<8} {tokn[:12]:<12} {v:>24.9f} {f} -> {to}")
    for l in D.pool_legs(h): print("  POOL", l)
    n = D.nets(h)
    print("  nets:")
    for a, d in sorted(n.items()):
        s = {k[:12]: round(v, 9) for k, v in d.items() if abs(v) > 1e-12}
        if s: print(f"   {'*' if focus and a == focus else ' '} {a} {s}")
