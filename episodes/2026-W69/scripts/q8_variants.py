"""Q8：指数 vs 常数——哪一档进步才能改变 2048 位。

核心：log10 L = c * (ln N)^a * (ln ln N)^(1-a) / ln 10
      固定 N=2^2048，扫描 a 与 c。
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

BITS = 2048
FEASIBLE = 1e20          # "能跑"的操作数量级
GOLD, RED, GREEN, BLUE = "#d4a017", "#e8604a", "#7fb069", "#569cd6"


def coeff(bits: int = BITS, alpha: float = 1 / 3) -> float:
    """log10 L 中与 c 相乘的系数。"""
    n = bits * math.log(2)
    return n ** alpha * math.log(n) ** (1 - alpha) / math.log(10)


def log10L(bits: float, alpha: float, c: float) -> float:
    return c * coeff(bits, alpha)


def c_for_target(bits: float, alpha: float, target: float = FEASIBLE) -> float:
    """target 是操作数；系数算的是 log10，所以要取 log10(target)。"""
    return math.log10(target) / coeff(bits, alpha)


def main() -> int:
    rows = []
    for a in (1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 6):
        f = coeff(BITS, a)
        rows.append({"alpha": round(a, 4), "coeff": round(f, 2),
                     "log10_at_1_92": round(1.92 * f, 1),
                     "c_needed": round(c_for_target(BITS, a), 2)})

    # 常数优化的边际收益
    f13 = coeff(BITS, 1 / 3)
    gain_const = 1.92 * f13 - 1.728 * f13        # 1.92 → 1.728（-10%）
    gain_alpha = 1.92 * f13 - 1.92 * coeff(BITS, 1 / 4)

    fig, ax = plt.subplots(1, 2, figsize=(14, 5.4), dpi=160)
    for a_ in ax:
        a_.set_facecolor("#0a1524")
    fig.patch.set_facecolor("#03060c")

    alphas = np.linspace(1 / 6, 0.6, 400)
    ys = [log10L(BITS, a, 1.92) for a in alphas]
    ax[0].plot(alphas, ys, color=GREEN, lw=3.2, label="GNFS 常数 c=1.92")
    ax[0].axhline(20, color=RED, ls="--", lw=2.4)
    ax[0].text(0.575, 22, "可行线：10$^{20}$ 次操作", color=RED, fontsize=11)
    for a, lab, col in ((1/3, "1/3", GOLD), (1/4, "1/4", BLUE), (1/5, "1/5", "#8fa3bb")):
        v = log10L(BITS, a, 1.92)
        ax[0].plot([a], [v], "o", ms=11, color=col)
        ax[0].annotate(f"α={lab}\n10^{v:.1f}", (a, v), textcoords="offset points",
                       xytext=(8, 10), fontsize=10, color=col)
    ax[0].axvspan(1/6, 1/5, color=GREEN, alpha=.10)
    ax[0].text(0.205, 60, "进入可行域", color=GREEN, fontsize=10, rotation=90)
    ax[0].set_xlabel("指数 α（越小越快）", color="#a8b6c8")
    ax[0].set_ylabel("log10 L（2048 位所需操作数）", color="#a8b6c8")
    ax[0].set_title("α 决定一切：1/3 远不可行，1/5 才进可行域", fontsize=13, color="#eef2f8")
    ax[0].invert_xaxis()
    ax[0].set_ylim(0, 95)
    ax[0].grid(alpha=.25)
    ax[0].tick_params(colors="#8fa3bb")
    for sp_ in ax[0].spines.values():
        sp_.set_color("#2a3a50")
    lg = ax[0].legend(frameon=False, fontsize=10, loc="upper left")
    for t in lg.get_texts():
        t.set_color("#dfe8f4")

    # 右：柱状——常数优化 10% vs 指数降一档
    labels = ["常数 −10%\n(1.92→1.73)", "指数降一档\n(1/3→1/4)"]
    vals = [gain_const, gain_alpha]
    ax[1].bar(labels, vals, color=[GOLD, RED], width=.5)
    for i, v in enumerate(vals):
        ax[1].text(i, v + 0.4, f"{v:.1f} 个\n数量级", ha="center",
                   color="#eef2f8", fontsize=14, weight="bold")
    ax[1].set_ylabel("2048 位下的改善（数量级）", color="#a8b6c8")
    ax[1].set_title("指数比常数值钱 3.5 倍", fontsize=13, color="#eef2f8")
    ax[1].grid(alpha=.25, axis="y")
    ax[1].tick_params(colors="#8fa3bb")
    for s in ax[1].spines.values():
        s.set_color("#2a3a50")

    fig.tight_layout()
    p = FIGS / "q8_variants.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)

    out = {"bits": BITS, "rows": rows,
           "gain_const_10pct": round(gain_const, 1),
           "gain_alpha_third_to_quarter": round(gain_alpha, 1),
           "ratio": round(gain_alpha / gain_const, 2),
           "note": "log10 L = c·(ln N)^α·(ln ln N)^(1−α)/ln10；目标 10^20 次操作"}
    (RES / "q8_variants.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                         encoding="utf-8")

    print("α     系数     c=1.92 时    破 RSA 所需 c")
    for r in rows:
        print(f"{r['alpha']:.3f}  {r['coeff']:6.2f}   10^{r['log10_at_1_92']:8.1f}     {r['c_needed']:5.2f}")
    print(f"\n常数 −10%：改善 {gain_const:.1f} 个数量级")
    print(f"指数 1/3→1/4：改善 {gain_alpha:.1f} 个数量级（{out['ratio']} 倍）")
    print(f"[图] {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
