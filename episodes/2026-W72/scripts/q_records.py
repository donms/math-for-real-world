"""W72 主图：纪录统计、分布变宽、模拟对比、降温速率。"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

import records as rc

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

BG, FG, MUTED = "#0a1524", "#eef2f8", "#8fa3bb"
RED, GOLD, GREEN, BLUE = "#e8604a", "#d4a017", "#7fb069", "#569cd6"

OBSERVED = 346


def dark(ax, title=None):
    ax.set_facecolor(BG)
    ax.tick_params(colors=MUTED, labelsize=11)
    for s in ax.spines.values():
        s.set_color("#2a3a50")
    ax.grid(alpha=.22, color="#3a4a60")
    ax.xaxis.label.set_color(MUTED)
    ax.yaxis.label.set_color(MUTED)
    if title:
        ax.set_title(title, color=FG, fontsize=14, pad=12)


def fig_records() -> Path:
    fig, ax = plt.subplots(figsize=(14.4, 5.4), dpi=160)
    fig.patch.set_facecolor("#03060c")
    dark(ax, "纪录数只随 ln N 增长：记录翻倍，新纪录只多一点点")

    N = np.arange(2, 301)
    ax.plot(N, [rc.expected_records(int(n)) for n in N], color=GOLD, lw=3,
            label="期望纪录数 $H_N\\approx\\ln N+\\gamma$")
    for n0, txt in ((30, "30 年"), (60, "60 年"), (100, "100 年")):
        ax.plot([n0], [rc.expected_records(n0)], "o", ms=10, color=RED)
        ax.annotate(f"{txt}\n{rc.expected_records(n0):.1f} 次",
                    (n0, rc.expected_records(n0)), textcoords="offset points",
                    xytext=(10, -30), color=FG, fontsize=11)
    ax.set_xlabel("观测年数 N")
    ax.set_ylabel("期望纪录次数")
    ax.set_xlim(2, 300)
    ax.set_ylim(0, 7)
    lg = ax.legend(frameon=False, fontsize=12, loc="lower right")
    for t in lg.get_texts():
        t.set_color(FG)
    fig.tight_layout()
    p = FIGS / "q2_records.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_tails() -> Path:
    fig, ax = plt.subplots(1, 2, figsize=(14.4, 5.4), dpi=160)
    fig.patch.set_facecolor("#03060c")
    for a in ax:
        a.set_facecolor(BG)

    dark(ax[0], "均值不动、方差变大：两端一起变极端")
    x = np.linspace(-6, 6, 600)
    for s, col, lab in ((1.0, BLUE, "σ"), (1.3, RED, "σ ×1.3")):
        ax[0].plot(x, np.exp(-x**2 / (2 * s**2)) / (s * math.sqrt(2 * math.pi)),
                   color=col, lw=3, label=lab)
    ax[0].set_xlabel("偏离均值（以 σ 为单位）")
    ax[0].set_ylabel("概率密度")
    ax[0].set_xlim(-6, 6)
    lg = ax[0].legend(frameon=False, fontsize=12)
    for t in lg.get_texts():
        t.set_color(FG)

    dark(ax[1], "分位数：越靠尾部，方差的影响越大")
    ps = np.array([0.5, 0.75, 0.9, 0.95, 0.99, 0.999])
    z = np.array([rc.z_score(float(q)) for q in ps])
    ax[1].plot(ps, z, "o-", color=GOLD, lw=3, ms=8, label="z（σ 的倍数）")
    ax[1].plot(ps, z * 0.2, "s--", color=RED, lw=2.5, ms=7,
               label="σ 增大 20% 带来的位移")
    ax[1].set_xlabel("分位数 p")
    ax[1].set_ylabel("相对均值的偏离（σ）")
    lg = ax[1].legend(frameon=False, fontsize=12, loc="upper left")
    for t in lg.get_texts():
        t.set_color(FG)

    fig.tight_layout()
    p = FIGS / "q4_tails.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_sim() -> Path:
    """模拟 vs 观测。"""
    trends = [0.0, 0.005, 0.010, 0.015, 0.020]
    sigmas = [1.0, 1.2, 1.4, 1.6, 1.8]

    tvals = [float(np.mean([rc.sim_window(2400, 60, 4, tr, 1.0, s) for s in range(4)]))
             for tr in trends]
    svals = [float(np.mean([rc.sim_window(2400, 60, 4, 0.0, sr, s) for s in range(4)]))
             for sr in sigmas]

    fig, ax = plt.subplots(1, 2, figsize=(14.6, 5.4), dpi=160)
    fig.patch.set_facecolor("#03060c")
    for a in ax:
        a.set_facecolor(BG)

    dark(ax[0], "只加趋势：要多大才能追平 346 站")
    ax[0].plot(trends, tvals, "o-", color=RED, lw=3, ms=8)
    ax[0].axhline(OBSERVED, color=GOLD, ls="--", lw=2.5, label=f"观测 {OBSERVED} 站")
    ax[0].axhline(rc.theoretical_window(60, 4), color=BLUE, ls=":", lw=2.5,
                  label="平稳期望 156 站")
    ax[0].set_xlabel("趋势（σ/年）")
    ax[0].set_ylabel("破纪录站数")
    lg = ax[0].legend(frameon=False, fontsize=11)
    for t in lg.get_texts():
        t.set_color(FG)

    dark(ax[1], "只加方差：要多大才能追平 346 站")
    ax[1].plot(sigmas, svals, "o-", color=GREEN, lw=3, ms=8)
    ax[1].axhline(OBSERVED, color=GOLD, ls="--", lw=2.5, label=f"观测 {OBSERVED} 站")
    ax[1].axhline(rc.theoretical_window(60, 4), color=BLUE, ls=":", lw=2.5,
                  label="平稳期望 156 站")
    ax[1].set_xlabel("σ 终值 / σ 初值")
    ax[1].set_ylabel("破纪录站数")
    lg = ax[1].legend(frameon=False, fontsize=11)
    for t in lg.get_texts():
        t.set_color(FG)

    fig.tight_layout()
    p = FIGS / "q3_sim.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main() -> int:
    p1, p2, p3 = fig_records(), fig_tails(), fig_sim()
    out = {
        "stations": 2400, "years": 60, "window_days": 4,
        "observed": OBSERVED,
        "stationary_expected": round(rc.theoretical_window(60, 4), 1),
        "ratio": round(OBSERVED / rc.theoretical_window(60, 4), 2),
        "E_records": {str(n): round(rc.expected_records(n), 2)
                      for n in (30, 60, 100, 200)},
        "z": {str(p): round(rc.z_score(p), 3) for p in (0.5, 0.9, 0.99, 0.999)},
        "cooling": {f"{d}C/{h}h": round(rc.cooling_rate(d, h), 3)
                    for d, h in ((18, 48), (14, 48), (10, 48))},
    }
    (RES / "q2_records.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                         encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"[图] {p1.name}, {p2.name}, {p3.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
