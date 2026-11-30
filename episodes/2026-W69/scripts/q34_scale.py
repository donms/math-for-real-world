"""Q3/Q4：代价的四个换算 + 29 个数量级。"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

OPS = 1e35
FLOPS_WORLD = 1e19
J_PER_OP = 1e-9
WORLD_J_PER_YEAR = 6e20

GOLD, RED, GREEN, BLUE = "#d4a017", "#e8604a", "#7fb069", "#569cd6"


def main() -> int:
    years_super = OPS / FLOPS_WORLD / 3.15e7
    joules = OPS * J_PER_OP
    years_energy = joules / WORLD_J_PER_YEAR
    years_1gw = joules / 1e9 / 3.15e7
    log_gcd = 6.0

    fig, ax = plt.subplots(1, 2, figsize=(14.4, 5.2), dpi=160,
                           gridspec_kw={"width_ratios": [1.15, 1]})
    for a in ax:
        a.set_facecolor("#0a1524")
    fig.patch.set_facecolor("#03060c")

    # 左：数量级尺
    ax[0].set_xlim(0, 40)
    ax[0].set_ylim(0, 3)
    ax[0].axis("off")
    ax[0].plot([0, 40], [1, 1], color="#2a3a50", lw=6, solid_capstyle="butt")
    marks = [(log_gcd, "共享素数 gcd\n10$^6$ 次 · 微秒", GREEN, 2.25),
             (24, "RSA-250\n10$^{24}$ 次 · 2700 core-years", GOLD, 1.75),
             (35, "RSA-2048\n10$^{35}$ 次", RED, 2.25)]
    for x, lab, col, y in marks:
        ax[0].plot([x, x], [1, y], color=col, lw=2.4)
        ax[0].plot([x], [1], "o", ms=13, color=col)
        ax[0].text(x, y + 0.12, lab, ha="center", va="bottom",
                   color=col, fontsize=11)
    ax[0].annotate("", xy=(35, 1.5), xytext=(log_gcd, 1.5),
                   arrowprops=dict(arrowstyle="<->", color="#8fa3bb", lw=1.8))
    ax[0].text(20.5, 1.28, "29 个数量级", ha="center", color="#8fa3bb", fontsize=14,
               weight="bold")
    for t in range(0, 41, 5):
        ax[0].text(t, 0.72, f"10$^{t}$", ha="center", color="#5c6f88", fontsize=9)
    ax[0].set_title("同样叫「破 2048 位 RSA」", fontsize=13, color="#eef2f8", pad=14)

    # 右：四个换算
    labels = ["操作数", "全球超算\n年数", "能量\n（折合世界年耗能）", "1 吉瓦\n年数"]
    vals = [math.log10(OPS), math.log10(years_super),
            math.log10(years_energy), math.log10(years_1gw)]
    disp = ["10$^{35}$", f"{years_super:.1e} 年", f"{years_energy/1e4:.0f} 万年",
            f"{years_1gw:.1e} 年"]
    cols = [RED, GOLD, GREEN, BLUE]
    bars = ax[1].barh(labels, vals, color=cols, height=.55)
    for i, (v, d) in enumerate(zip(vals, disp)):
        ax[1].text(v - 1.2, i, d, va="center", ha="right",
                   color="#0a1524", fontsize=12, weight="bold")
    ax[1].set_xlabel("log$_{10}$（数值大小）", color="#a8b6c8")
    ax[1].set_title("分解一把 2048 位密钥的代价", fontsize=13, color="#eef2f8")
    ax[1].set_xlim(0, 36)
    ax[1].grid(alpha=.22, axis="x")
    ax[1].tick_params(colors="#8fa3bb", labelsize=10)
    for s in ax[1].spines.values():
        s.set_color("#2a3a50")
    ax[1].invert_yaxis()

    fig.tight_layout()
    p = FIGS / "q34_scale.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)

    out = {"ops": OPS,
           "years_world_super": years_super,
           "joules": joules,
           "world_energy_years": years_energy,
           "years_1gw": years_1gw,
           "gap_orders": 35 - log_gcd}
    (RES / "q34_scale.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    print(f"全球超算 {years_super:.1e} 年；能量 {joules:.0e} J = "
          f"世界 {years_energy/1e4:.0f} 万年；1GW {years_1gw:.1e} 年")
    print(f"[图] {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
