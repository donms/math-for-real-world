"""W73 美联储：泰勒规则、自然利率反推、敏感性。"""
from __future__ import annotations

import math

# ------------------------------------------------------------ 事实（①）
I_MID = 4.125          # 目标区间 4.00–4.25 的中值，%
CORE_PCE = 3.3         # 核心 PCE 同比，%
HEAD_PCE = 3.8         # 整体 PCE 同比，%
TARGET = 2.0           # 通胀目标，%
DOT_2027 = 4.6         # 点阵图 2027 年末中值，%
PROJ_GDP = 2.5         # 2027 GDP 预测，%
PROJ_CORE = 2.7        # 2027 核心 PCE 预测，%
BREADTH_NOW = 52.0     # 199 个分项中涨幅超 3% 的比例，%
BREADTH_PRE = 32.0     # 疫情前二十年均值，%


# ------------------------------------------------------------ 泰勒规则
def taylor(r_star: float, pi: float = CORE_PCE, pi_target: float = TARGET,
           y: float = 0.0, a: float = 0.5, b: float = 0.5) -> float:
    """标准泰勒规则：i = r* + π + a(π−π*) + b·y。"""
    return r_star + pi + a * (pi - pi_target) + b * y


def implied_r_star(i0: float, pi: float = CORE_PCE,
                   pi_target: float = TARGET, y: float = 0.0,
                   a: float = 0.5, b: float = 0.5) -> float:
    """给定实际利率，反推自然利率。"""
    return i0 - pi - a * (pi - pi_target) - b * y


def gap(i0: float, r_star: float, y: float = 0.0) -> float:
    """实际值 − 规则值。负值表示低于规则建议。"""
    return i0 - taylor(r_star, y=y)


# ------------------------------------------------------------ 通胀广度
def breadth_ratio() -> float:
    return BREADTH_NOW / BREADTH_PRE


if __name__ == "__main__":
    print("== 参数 ==")
    print(f"  实际利率（中值） {I_MID}%")
    print(f"  核心 PCE {CORE_PCE}%  目标 {TARGET}%")
    print(f"  规则简式 i = r* + {CORE_PCE + 0.5*(CORE_PCE-TARGET):.2f} + 0.5y")

    print("\n== 规则曲面：r* × 产出缺口 → 建议利率 ==")
    print("          y=0.0    y=0.5    y=1.0")
    for rs in (0.5, 1.0, 1.5, 2.0):
        row = "  ".join(f"{taylor(rs, y=y):6.2f}" for y in (0.0, 0.5, 1.0))
        print(f"  r*={rs:3.1f}%   {row}")

    print("\n== 与实际 4.125% 的差距 ==")
    for rs in (0.5, 1.0, 1.5, 2.0):
        for y in (0.0, 0.5):
            g = gap(I_MID, rs, y)
            print(f"  r*={rs:3.1f}% y={y:3.1f} → 规则 {taylor(rs,y=y):5.2f}%，"
                  f"差距 {g:+5.2f} 个百分点")

    print("\n== 反推：要justify 4.125%，r* 得多低 ==")
    for y in (0.0, 0.5, 1.0):
        print(f"  y={y:3.1f} → r* = {implied_r_star(I_MID, y=y):6.2f}%")

    print("\n== 用美联储自己的预测反推 ==")
    # 2027：核心 PCE 2.7%，点阵图中值 4.6%
    for y in (0.0, 0.5, 1.0):
        rs = implied_r_star(DOT_2027, pi=PROJ_CORE, y=y)
        print(f"  y={y:3.1f} → 隐含 r* = {rs:6.2f}%")

    print("\n== 通胀广度 ==")
    print(f"  现在 {BREADTH_NOW}% / 疫情前 {BREADTH_PRE}% = {breadth_ratio():.2f} 倍")
