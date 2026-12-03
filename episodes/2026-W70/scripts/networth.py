"""W70：巴菲特真实财富路径 vs 假设复利曲线。

数据来源：Forbes 历年净资产（经 Dividend.com / Yahoo Finance / 福布斯印度等转引）。
不同来源存在出入，本文取主流口径，并在结果中标注区间。
"""
from __future__ import annotations

import math

# (年龄, 年份, 净资产/美元)
NET_WORTH = [
    (14, 1944, 5e3),
    (21, 1951, 2e4),
    (26, 1956, 1.4e5),
    (30, 1960, 1e6),
    (39, 1969, 2.5e7),
    (43, 1973, 3.4e7),
    (47, 1977, 6.7e7),
    (48, 1978, 1e8),
    (52, 1982, 2.5e8),
    (53, 1983, 6.2e8),
    (56, 1986, 1.4e9),
    (58, 1988, 2.3e9),
    (59, 1989, 3.6e9),
    (66, 1996, 1.7e10),
    (69, 1999, 3.6e10),
    (78, 2008, 6.2e10),
    (79, 2009, 3.7e10),
    (83, 2013, 5.85e10),
    (87, 2017, 8.66e10),
    (88, 2018, 8.4e10),
    (90, 2020, 9.6e10),
    (94, 2024, 1.34e11),
    (95, 2025, 1.54e11),
    (96, 2026, 1.50e11),   # 去世时，来源区间 1430–1580 亿
]

BERKSHIRE_CAGR = 0.199


def cagr(v0: float, v1: float, years: float) -> float:
    return (v1 / v0) ** (1 / years) - 1


def at(age: int) -> float:
    """取某一年的净资产（线性插值）。"""
    for i in range(len(NET_WORTH) - 1):
        a0, _, v0 = NET_WORTH[i]
        a1, _, v1 = NET_WORTH[i + 1]
        if a0 <= age <= a1:
            if a0 == a1:
                return v0
            w = (age - a0) / (a1 - a0)
            return math.exp(math.log(v0) + w * (math.log(v1) - math.log(v0)))
    return NET_WORTH[-1][2]


def main() -> int:
    v30, v50, v96 = at(30), at(50), at(96)
    print("== 真实路径（Forbes 口径）==")
    for age in (14, 21, 30, 40, 50, 60, 70, 80, 90, 96):
        print(f"  {age:2d} 岁：{at(age):>16,.0f}")
    print(f"\n  30→50 岁年化：{cagr(v30, v50, 20):.1%}")
    print(f"  50→96 岁年化：{cagr(v50, v96, 46):.1%}")
    print(f"  30→96 岁年化：{cagr(v30, v96, 66):.1%}")

    print("\n== 假设 19.9% 连乘 66 年 ==")
    hyp96 = v30 * (1 + BERKSHIRE_CAGR) ** 66
    print(f"  假设 96 岁：{hyp96:,.0f}（真实 {v96:,.0f}，相差 {hyp96/v96:.2f} 倍）")

    print("\n== 最后十年贡献 ==")
    real_last10 = (at(96) - at(86)) / at(96)
    hyp_last10 = (hyp96 - v30 * (1 + BERKSHIRE_CAGR) ** 56) / hyp96
    print(f"  真实：{(at(96)-at(86))/at(96):.1%}")
    print(f"  假设：{hyp_last10:.1%}")
    for a in (50, 60, 70, 80):
        print(f"  {a} 岁以后（真实）：{(v96-at(a))/v96:.1%}")

    print("\n== 回撤 ==")
    for i in range(1, len(NET_WORTH)):
        a0, y0, v0 = NET_WORTH[i - 1]
        a1, y1, v1 = NET_WORTH[i]
        if v1 < v0:
            print(f"  {y0}→{y1}：{v0:,.0f} → {v1:,.0f}（{(v1/v0-1):.0%}）")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
