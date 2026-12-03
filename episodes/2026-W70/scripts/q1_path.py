"""W70 主图：真实财富路径 vs 假设复利曲线、分段年化、现金规模。"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

import networth as nw

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

BG, FG, MUTED = "#0a1524", "#eef2f8", "#8fa3bb"
GOLD, RED, GREEN, BLUE = "#d4a017", "#e8604a", "#7fb069", "#569cd6"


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


def fig_path() -> Path:
    fig, ax = plt.subplots(figsize=(14.4, 6.0), dpi=160)
    dark(ax, "真实财富路径 vs 一条 19.9% 的公式")
    fig.patch.set_facecolor("#03060c")

    ages = np.linspace(30, 96, 300)
    real = [nw.at(a) for a in ages]
    hyp = [nw.at(30) * (1 + nw.BERKSHIRE_CAGR) ** (a - 30) for a in ages]
    ax.semilogy(ages, hyp, color=MUTED, lw=2.6, ls="--",
                label="假设：19.9% 连乘 66 年")
    ax.semilogy(ages, real, color=GOLD, lw=3.2, label="真实：Forbes 净资产")

    ra = [p[0] for p in nw.NET_WORTH if p[0] >= 30]
    rv = [p[2] for p in nw.NET_WORTH if p[0] >= 30]
    ax.semilogy(ra, rv, "o", ms=6, color=GOLD, mfc="#03060c", mew=1.6)

    # 标 2009 的坑
    ax.plot([79], [nw.at(79)], "o", ms=12, color=RED, zorder=5)
    ax.annotate("2009：一年 −40%", (79, nw.at(79)), textcoords="offset points",
                xytext=(26, -84), color=RED, fontsize=12,
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.6))
    # 标 96 岁
    ax.annotate("96 岁：公式追平", (96, nw.at(96)), textcoords="offset points",
                xytext=(-150, 26), color=FG, fontsize=12,
                arrowprops=dict(arrowstyle="->", color=FG, lw=1.2))

    # 标 70 岁的巨大偏离
    a0 = 70
    r0 = nw.at(a0)
    h0 = nw.at(30) * (1 + nw.BERKSHIRE_CAGR) ** (a0 - 30)
    ax.annotate("", xy=(a0, r0), xytext=(a0, h0),
                arrowprops=dict(arrowstyle="<->", color=RED, lw=1.8))
    ax.annotate(f"70 岁：真实是\n公式的 {r0/h0:.0f} 倍", (a0, math.sqrt(r0 * h0)),
                textcoords="offset points", xytext=(-176, 4), color=RED,
                fontsize=12, weight="bold")

    ax.set_xlabel("年龄")
    ax.set_ylabel("净资产（美元，对数轴）")
    lg = ax.legend(frameon=False, fontsize=12, loc="upper left")
    for t in lg.get_texts():
        t.set_color(FG)
    p = FIGS / "q1_path.png"
    fig.tight_layout()
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_rates() -> Path:
    fig, ax = plt.subplots(1, 2, figsize=(14.4, 5.2), dpi=160)
    for a in ax:
        a.set_facecolor(BG)
    fig.patch.set_facecolor("#03060c")

    dark(ax[0], "分段年化：越往后越低")
    names = ["30→50 岁", "50→96 岁", "30→96 岁\n（全程）"]
    vals = [28.8, 16.1, 19.8]
    ax[0].bar(names, vals, color=[GREEN, BLUE, GOLD], width=.6)
    for i, v in enumerate(vals):
        ax[0].text(i, v + 0.6, f"{v}%", ha="center", color=FG, fontsize=16,
                   weight="bold")
    ax[0].set_ylim(0, 34)
    ax[0].set_ylabel("年化收益率")
    ax[0].grid(alpha=.22, axis="y")

    dark(ax[1], "最后十年贡献：假设 vs 真实")
    labs = ["假设曲线", "真实数据"]
    vs = [83.7, 47.7]
    ax[1].bar(labs, vs, color=[MUTED, GOLD], width=.5)
    for i, v in enumerate(vs):
        ax[1].text(i, v + 2, f"{v}%", ha="center", color=FG, fontsize=18,
                   weight="bold")
    ax[1].set_ylim(0, 100)
    ax[1].set_ylabel("占 96 岁净资产的比重")
    ax[1].grid(alpha=.22, axis="y")
    ax[1].text(0.5, 20, "差距来自捐赠", ha="center", color=RED, fontsize=13)

    fig.tight_layout()
    p = FIGS / "q2_rates.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_cash() -> Path:
    fig, ax = plt.subplots(figsize=(13.6, 4.6), dpi=160)
    dark(ax, "3774 亿美元的构成")
    fig.patch.set_facecolor("#03060c")
    parts = [("现金及等价物", 40.7, GREEN), ("短期美国国债", 336.7, BLUE)]
    left = 0
    for name, v, col in parts:
        ax.barh([0], [v], left=left, color=col, height=.5, label=name)
        ax.text(left + v / 2, 0, f"{v:.1f}B", ha="center", va="center",
                color="#03060c", fontsize=15, weight="bold")
        left += v
    ax.set_xlim(0, 400)
    ax.set_yticks([])
    ax.set_xlabel("十亿美元")
    ax.text(377.4, 0.42, "合计 377.4B", ha="right", color=FG, fontsize=15,
            weight="bold")
    ax.text(377.4, -0.52, "按 4% 计息 ≈ 15.1B/年", ha="right", color=GOLD,
            fontsize=13)
    lg = ax.legend(frameon=False, fontsize=12, loc="lower right", ncol=2)
    for t in lg.get_texts():
        t.set_color(FG)
    ax.grid(alpha=.2, axis="x")
    fig.tight_layout()
    p = FIGS / "q3_cash.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main() -> int:
    p1, p2, p3 = fig_path(), fig_rates(), fig_cash()
    v30, v50, v96 = nw.at(30), nw.at(50), nw.at(96)
    hyp96 = v30 * (1 + nw.BERKSHIRE_CAGR) ** 66
    out = {
        "real": {str(a): round(nw.at(a), 0) for a in (30, 40, 50, 60, 70, 80, 90, 96)},
        "cagr_30_50": round(nw.cagr(v30, v50, 20) * 100, 1),
        "cagr_50_96": round(nw.cagr(v50, v96, 46) * 100, 1),
        "cagr_30_96": round(nw.cagr(v30, v96, 66) * 100, 1),
        "hyp_96": round(hyp96, 0),
        "hyp_vs_real": round(hyp96 / v96, 2),
        "last10_real": round((nw.at(96) - nw.at(86)) / nw.at(96) * 100, 1),
        "last10_hyp": round((hyp96 - v30 * (1 + nw.BERKSHIRE_CAGR) ** 56) / hyp96 * 100, 1),
        "after50_real": round((v96 - nw.at(50)) / v96 * 100, 1),
        "crash_2009": "−40%",
        "cash": {"cash_b": 40.7, "tbill_b": 336.7, "total_b": 377.4,
                 "net_b": 356.9, "interest_b": 15.1},
    }
    (RES / "q1_path.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"[图] {p1.name}, {p2.name}, {p3.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
