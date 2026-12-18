"""TickMath and position amounts (the same code as in s2_lp.py), in exact integers / fractions."""
from fractions import Fraction as F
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

