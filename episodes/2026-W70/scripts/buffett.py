"""W70 核心计算：复利曲线、财富年龄分布、现金规模、事件窗口。"""
from __future__ import annotations

import math


def compound(v0: float, r: float, years: float) -> float:
    return v0 * (1 + r) ** years


def cagr(v0: float, vt: float, years: float) -> float:
    return (vt / v0) ** (1 / years) - 1


# ---------------------------------------------------------------- 事实（①）
BERKSHIRE_CAGR = 0.199
BERKSHIRE_TOTAL = 5_502_284.0        # %，1965–2024
SP500_CAGR = 0.104
SP500_TOTAL = 39_054.0               # %
YEARS = 60

CASH_M = 40.7e9                      # 现金（美元）
TBILL_M = 336.7e9                    # 短期美债
UNSETTLED = 20.49e9
TBILL_RATE = 0.04


def main() -> int:
    print("== 一、复利曲线 ==")
    print("年化    30年        50年        60年")
    for r in (0.10, 0.15, BERKSHIRE_CAGR):
        print(f"{r:.1%}  {compound(1,r,30):9.1f}  {compound(1,r,50):10.1f}"
              f"  {compound(1,r,60):12.0f}")
    ratio = compound(1, BERKSHIRE_CAGR, 60) / compound(1, 0.10, 60)
    print(f"\n60 年：19.9% 是 10% 的 {ratio:.0f} 倍")
    print(f"核对：1.199^60 = {compound(1,0.199,60):,.0f}；"
          f"致股东信累计 5,502,284% ≈ {5_502_284/100+1:,.0f} 倍")

    print("\n== 二、财富按年龄的分布（假设 30 岁起步 1，年化 19.9%）==")
    vals = {}
    for age in (50, 60, 70, 80, 86, 96):
        v = compound(1, BERKSHIRE_CAGR, age - 30)
        vals[age] = v
        print(f"  {age:2d} 岁：{v:>14,.0f} 倍")
    last10 = (vals[96] - vals[86]) / vals[96]
    print(f"\n86→96 这十年贡献 {(vals[96]-vals[86])/vals[96]:.1%}")
    for a in (70, 80):
        print(f"  {a} 岁以后贡献：{(vals[96]-vals[a])/vals[96]:.1%}")

    print("\n== 三、现金 ==")
    gross = CASH_M + TBILL_M                     # 报表口径 377.4B
    net = gross - UNSETTLED                      # 扣未结算 356.9B
    print(f"  报表口径：现金 {CASH_M/1e9:.1f}B + 短债 {TBILL_M/1e9:.1f}B = {gross/1e9:.1f}B")
    print(f"  扣未结算 {UNSETTLED/1e9:.2f}B 后：{net/1e9:.1f}B")
    print(f"  按 {TBILL_RATE:.0%} 计息：{gross*TBILL_RATE/1e9:.1f}B 美元/年（毛口径）")
    total = gross

    out = {
        "berkshire_cagr": BERKSHIRE_CAGR,
        "sp500_cagr": SP500_CAGR,
        "mult_60y_199": round(compound(1, BERKSHIRE_CAGR, 60), 0),
        "mult_60y_10": round(compound(1, 0.10, 60), 0),
        "ratio_60y": round(ratio, 1),
        "wealth_by_age": {str(k): round(v, 1) for k, v in vals.items()},
        "last10_share": round(last10 * 100, 1),
        "cash_gross_b": round(gross / 1e9, 1),
        "cash_net_b": round(net / 1e9, 1),
        "interest_b_per_year": round(gross * TBILL_RATE / 1e9, 1),
    }
    print("\n", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
