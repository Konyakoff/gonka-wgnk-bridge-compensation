"""Печать чека из сети: движения WGNK/денег, события пулов v3/v4, прочие токены."""
import datetime
from lib_rpc import receipt, tx, block, h2i, addr
TT = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
WG = "0x972a7a92d92796a98801a8818bcf91f1648f2f68"
TOK = {WG: ("WGNK", 9), "0xdac17f958d2ee523a2206206994597c13d831ec7": ("USDT", 6),
       "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": ("USDC", 6), "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": ("WETH", 18),
       "0x6b175474e89094c44da98b954eedeac495271d0f": ("DAI", 18)}
EV = {"0x40e9cecb9f5f1f1c5b9c97dec2917b7ee92e57ba5563708daca94dd84ad7112f": "v4.Swap", "0xf208f4912782fd25c7f114ca3723a2d5dd6f3bcc3ac8db5af63baa85f711d5ec": "v4.ModifyLiquidity",
      "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67": "v3.Swap", "0x7a53080ba414158be7ec69b987b5fb7d07dee101fe85488f0853ae16239d0bde": "v3.Mint",
      "0x0c396cd989a39f4459b5fa1aed6a9a8dcdbc45908acfd67e028cd568da98982c": "v3.Burn", "0x70935338e69775456a85ddef226c395fb668b63fa0115f5f20610b388e6ca9c0": "v3.Collect",
      "0x3067048beee31b25b2f1681f88dac838c8bba36af25bfb2b7cf7473a5847e35f": "NPM.Increase", "0x26f6a048ee9138f2c0ce266f322cb99228e8d619ae2bff30c67f8dcf9d2377b4": "NPM.Decrease",
      "0x40d0efd1a53d60ecbf40971b9daf7dc90178c3aadc7aab1765632738fa8b8f01": "NPM.Collect",
      "0xe1fffcc4923d04b559f4d29a8bfc6cda04eb5b0d3c460751c2402c5c5cc9109c": "WETH.Deposit", "0x7fcf532c15f0a6db0bd6d0e038bea71d30d808c7d98cb3bf7268a95bf5081b65": "WETH.Withdrawal"}
s256 = lambda x: (int(x, 16) - (1 << 256)) if int(x, 16) >> 255 else int(x, 16)


def dump(h, quiet=False):
    rc, t = receipt(h), tx(h)
    b = block(h2i(rc["blockNumber"]))
    ts = datetime.datetime.fromtimestamp(h2i(b["timestamp"]), datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    lines = [f"\n{h}\n block {h2i(rc['blockNumber'])} {ts}Z status {rc['status']} from {t['from']} to {t['to']} value {h2i(t['value'])/1e18} sel {t['input'][:10]}"]
    for lg in rc["logs"]:
        a = lg["address"].lower(); t0 = lg["topics"][0] if lg["topics"] else None; li = h2i(lg["logIndex"])
        if t0 == TT and len(lg["topics"]) == 3 and a in TOK:
            s, d = TOK[a]
            lines.append(f"   {li:>4} {s:<5}{h2i(lg['data']) / 10 ** d:>22.9f} {addr(lg['topics'][1])} -> {addr(lg['topics'][2])}")
        elif t0 == TT and len(lg["topics"]) == 3:
            lines.append(f"   {li:>4} token {a} raw {h2i(lg['data']) if lg['data'] != '0x' else 0} {addr(lg['topics'][1])} -> {addr(lg['topics'][2])}")
        elif t0 == TT and len(lg["topics"]) == 4:
            lines.append(f"   {li:>4} NFT {a} id {h2i(lg['topics'][3])} {addr(lg['topics'][1])} -> {addr(lg['topics'][2])}")
        elif t0 in EV:
            n = EV[t0]; dd = lg["data"][2:]
            if n == "v4.Swap":
                lines.append(f"   {li:>4} v4.Swap pool {lg['topics'][1][:12]} sender {addr(lg['topics'][2])} amount0 {s256(dd[0:64])} amount1 {s256(dd[64:128])}")
            elif n == "v4.ModifyLiquidity":
                lines.append(f"   {li:>4} v4.Modify pool {lg['topics'][1][:12]} sender {addr(lg['topics'][2])} ticks {s256(dd[0:64])},{s256(dd[64:128])} dLiq {s256(dd[128:192])} salt {int(dd[192:256],16)}")
            elif n == "v3.Swap":
                lines.append(f"   {li:>4} v3.Swap pool {a} sender {addr(lg['topics'][1])} rcpt {addr(lg['topics'][2])} amount0 {s256(dd[0:64])} amount1 {s256(dd[64:128])}")
            elif n.startswith("v3."):
                lines.append(f"   {li:>4} {n} pool {a} owner/topic1 {addr(lg['topics'][1])} data {[s256(dd[i:i+64]) for i in range(0, len(dd), 64)]}")
            elif n.startswith("NPM."):
                lines.append(f"   {li:>4} {n} contract {a} tokenId {h2i(lg['topics'][1])} data {[s256(dd[i:i+64]) for i in range(0, len(dd), 64)]}")
            else:
                lines.append(f"   {li:>4} {n} {addr(lg['topics'][1])} {h2i(lg['data'])/1e18}")
        else:
            lines.append(f"   {li:>4} event {a} t0 {str(t0)[:12]} ntopics {len(lg['topics'])}")
    if not quiet:
        print("\n".join(lines))
    return rc, t, lines
