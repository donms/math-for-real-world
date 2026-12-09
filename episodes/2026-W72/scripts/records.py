"""W72 寒潮：纪录统计、分布变宽、降温速率、模拟反推（修正口径）。"""
from __future__ import annotations

import math

import numpy as np

GAMMA = 0.5772156649
M_STATIONS = 2400      # 国家级气象站约数（①）


# ------------------------------------------------------------ 纪录统计
def harmonic(N: int) -> float:
    return sum(1.0 / k for k in range(1, N + 1))


def expected_records(N: int) -> float:
    """N 个观测里的期望纪录数 = H_N ≈ ln N + γ。"""
    return harmonic(N)


def record_prob(n: int) -> float:
    """第 n 个观测成为新纪录的概率。"""
    return 1.0 / n


def z_score(p: float) -> float:
    """标准正态 p 分位数（Acklam 近似）。"""
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00]
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00]
    plow, phigh = 0.02425, 1 - 0.02425
    if p < plow:
        q = math.sqrt(-2 * math.log(p))
        return (((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
               ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    if p > phigh:
        q = math.sqrt(-2 * math.log(1 - p))
        return -(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5]) / \
                ((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)
    q = p - 0.5
    r = q * q
    return (((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q / \
           (((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)


def quantile(mu: float, sigma: float, p: float) -> float:
    return mu + z_score(p) * sigma


# ------------------------------------------------------------ 模拟（逐日同期口径）
def sim_window(M: int, N: int, D: int = 4, trend: float = 0.0,
               sigma_ratio: float = 1.0, seed: int = 0) -> int:
    """模拟 M 站 × N 年 × D 天，统计最后一年中「任一日期破同期纪录」的站数。

    口径：对每个站、每个日期 d，把 N 年的观测排成序列，
    判断最后一年的值是否超过此前所有年份同一天的值。
    """
    rng = np.random.default_rng(seed)
    base = rng.normal(0, 1, (M, 1, 1))                 # 站间基准差异
    sig = np.linspace(1.0, sigma_ratio, N)[None, :, None]
    z = rng.normal(0, 1, (M, N, D))
    t = np.arange(N, dtype=float)[None, :, None]
    x = base + trend * t + z * sig                      # (M, N, D)
    last = x[:, -1, :]                                  # 最后一年
    prev_max = x[:, :-1, :].max(axis=1)                 # 此前各年同一天的最大值
    return int(np.sum((last > prev_max).any(axis=1)))


def theoretical_window(N: int, D: int, M: int = M_STATIONS) -> float:
    """平稳假设下，D 天窗口内期望破纪录站数。"""
    p_one = 1.0 - (1.0 - 1.0 / N) ** D
    return M * p_one


# ------------------------------------------------------------ 降温速率
def cooling_rate(delta_c: float, hours: float) -> float:
    return delta_c / hours


if __name__ == "__main__":
    print("== 纪录统计 ==")
    for N in (10, 30, 60, 100, 200):
        print(f"  N={N:4d}  E[纪录]={expected_records(N):6.2f}  ln N+γ={math.log(N)+GAMMA:6.2f}")

    print("\n== 第 n 年破纪录的概率 ==")
    for n in (2, 10, 50, 100, 1000):
        print(f"  n={n:5d}  P={record_prob(n):.4f}")

    print("\n== 分布变宽：分位数敏感度 ==")
    for p in (0.5, 0.9, 0.99):
        z = z_score(p)
        print(f"  p={p:5.2f}  z={z:6.3f}  σ+20% → +{z*0.2:6.3f}σ")

    print("\n== 平稳假设下的期望（2400 站，4 天）==")
    for N in (30, 60, 100):
        print(f"  N={N:4d} 年 → 期望 {theoretical_window(N, 4):6.1f} 站")

    print("\n== 模拟校验（N=60）==")
    for tr in (0.0, 0.01, 0.02, 0.03):
        v = np.mean([sim_window(M_STATIONS, 60, 4, tr, 1.0, s) for s in range(4)])
        print(f"  趋势={tr:5.3f}σ/年 → {v:6.1f} 站")

    print("\n== 方差变大（N=60，均值不变）==")
    for sr in (1.0, 1.15, 1.3, 1.5):
        v = np.mean([sim_window(M_STATIONS, 60, 4, 0.0, sr, s) for s in range(4)])
        print(f"  σ 终值={sr:4.2f}× → {v:6.1f} 站")

    print("\n== 降温速率 ==")
    for dd, h in ((18, 48), (14, 48), (10, 48)):
        print(f"  {dd}℃ / {h}h = {cooling_rate(dd,h):.3f} ℃/h")
