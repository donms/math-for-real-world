"""L 记号下的整数分解复杂度：新定理 vs 旧界 vs 实用算法。"""
from __future__ import annotations

import math

LN2 = math.log(2.0)


def log_L(bits: float, alpha: float, c: float) -> float:
    """返回 log10 L_N[alpha, c]，N = 2^bits。用对数算，避免溢出。"""
    n = bits * LN2                     # ln N
    exponent = c * n ** alpha * math.log(n) ** (1 - alpha)
    return exponent / math.log(10.0)


def L(bits: float, alpha: float, c: float) -> float:
    """数值版（小尺寸可用）。"""
    return 10.0 ** log_L(bits, alpha, c)


# 三个界
GNFS = (1 / 3, 1.92)        # 实用最快，启发式，未证明
NEW = (1 / 3, 105.0)        # Cogentic 2026，已证明
OLD = (1 / 2, 1.0)          # Lenstra-Pomerance 1992，已证明


def crossover(alpha1: float, c1: float, alpha2: float, c2: float) -> float:
    """求 N（以及与 N 等价的位数）使 L[alpha1,c1] = L[alpha2,c2]。

    仅当两个 alpha 不同时才有唯一解（数值求根）。
    """
    lo, hi = 8.0, 1e18           # 位数范围（交叉点可能极远）
    def f(b: float) -> float:
        return log_L(b, alpha1, c1) - log_L(b, alpha2, c2)
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        return float("nan")
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = f(mid)
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    b = (lo + hi) / 2
    return b


def bits_to_N(bits: float) -> float:
    try:
        return 2.0 ** bits
    except OverflowError:
        return float("inf")


if __name__ == "__main__":
    print("位数    log10 GNFS   log10 新定理   log10 旧界")
    for b in (256, 512, 829, 1024, 2048, 4096):
        print(f"{b:5d}   {log_L(b,*GNFS):10.1f}   {log_L(b,*NEW):10.1f}"
              f"   {log_L(b,*OLD):9.1f}")

    bc = crossover(*NEW, *OLD)
    print(f"\n新定理 vs 旧界 交叉点：约 {bc:.3e} 位（天文尺度）")
    bc2 = crossover(*GNFS, *OLD)
    print(f"GNFS   vs 旧界 交叉点：约 {bc2:.1f} 位")

    b = 2048
    print(f"\n2048 位：新定理比旧界差 10^{log_L(b,*NEW)-log_L(b,*OLD):.0f} 倍")
    print(f"2048 位：新定理比 GNFS 差 10^{log_L(b,*NEW)-log_L(b,*GNFS):.0f} 倍")
