"""数论工具：ψ(x)、零点、显式公式。

全部自算，不引用不可核对的二手数字。
"""
from __future__ import annotations

import math

import numpy as np


def primes_upto(n: int) -> np.ndarray:
    """埃氏筛。"""
    sieve = np.ones(n + 1, dtype=bool)
    sieve[:2] = False
    for i in range(2, int(n ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = False
    return np.nonzero(sieve)[0]


def von_mangoldt(n: int) -> np.ndarray:
    """Λ(k)：k 是素数幂 p^m 时为 log p，否则 0。"""
    lam = np.zeros(n + 1)
    for p in primes_upto(n):
        lp = math.log(float(p))
        q = int(p)
        while q <= n:
            lam[q] = lp
            q *= int(p)
    return lam


def chebyshev_psi(n: int) -> np.ndarray:
    """ψ(x) 的前缀和数组（下标即 x）。"""
    return np.cumsum(von_mangoldt(n))


def chebyshev_range(psi: np.ndarray, lo: int = 100):
    """ψ(x)/x 在 [lo, N] 上的最小/最大值。"""
    xs = np.arange(lo, len(psi))
    r = psi[lo:] / xs
    return float(r.min()), float(r.max()), xs, r


def zero_free_bound(t: float, c: float = 1.0) -> float:
    """经典零点自由区下界 σ > 1 - c/log t。"""
    if t <= math.e:
        return 0.0
    return 1.0 - c / math.log(t)


def rh_relative_error(x: float) -> float:
    """RH 允许的相对误差量级 ~ √x·log²x / x。"""
    return math.sqrt(x) * math.log(x) ** 2 / x


def zeros(n: int, dps: int = 25) -> list[complex]:
    """前 n 个非平凡零点（用 mpmath，慢但可靠）。"""
    import mpmath as mp
    mp.mp.dps = dps
    return [complex(mp.zetazero(k)) for k in range(1, n + 1)]


def psi_explicit(x: float, gammas: list[float], n_terms: int | None = None) -> float:
    """显式公式：ψ(x) ≈ x - 2√x Σ Re[x^{iγ}/(1/2+iγ)] - log2π - ½log(1-x^-2)"""
    k = n_terms if n_terms is not None else len(gammas)
    # ★ x^ρ 本身已含 √x，不能再乘 √x
    s = 0.0
    for g in gammas[:k]:
        rho = complex(0.5, g)
        s += (complex(x) ** rho / rho).real
    return x - 2 * s - math.log(2 * math.pi) - 0.5 * math.log(1 - x ** -2)


class GUE:
    """零点间距的 GUE 预测（按平均间距归一化）。"""

    @staticmethod
    def spacing_density(s: float) -> float:
        """Wigner surmise 近似：p(s) = (32/π²) s² exp(-4s²/π)。"""
        return (32 / math.pi ** 2) * s ** 2 * math.exp(-4 * s * s / math.pi)


if __name__ == "__main__":
    N = 2_000_000
    psi = chebyshev_psi(N)
    print(f"ψ(100)={psi[100]:.2f}  ψ(1000)={psi[1000]:.1f}  ψ(10^6)={psi[10**6]:.1f}")
    for lo in (100, 1000, 10000):
        mn, mx, _, _ = chebyshev_range(psi, lo)
        print(f"  x≥{lo}: ψ/x ∈ [{mn:.4f}, {mx:.4f}]")
    z = zeros(5)
    print("前 5 个零点:", [f"{x.real:.3f}+{x.imag:.4f}i" for x in z])
    g = [x.imag for x in zeros(30)]
    print(f"用 30 个零点重建 ψ(100) = {psi_explicit(100, g):.3f}（真值 {psi[100]:.3f}）")
