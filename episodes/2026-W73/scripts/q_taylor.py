"""W73 主图：规则曲面、r* 反推、点阵图与通胀广度。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

import taylor as ty

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

BG, FG, MUTED = "#0a1524", "#eef2f8", "#8fa3bb"
RED, GOLD, GREEN, BLUE = "#e8604a", "#d4a017", "#7fb069", "#569cd6"


def dark(ax, title=None):
    ax.set_facecolor(BG)
    ax.tick_params(colors=MUTED, labelsize=11)
    for s in ax.spines.values():
        s.set_color("#2a3a50")
    if title:
        ax.set_title(title, color=FG, fontsize=14, pad=12)


def fig_surface() -> Path:
    fig, ax = plt.subplots(figsize=(13.4, 6.0), dpi=160)
    fig.patch.set_facecolor("#03060c")
    dark(ax, "泰勒规则给出的利率：无论怎么选参数，都在实际值之上")

    rs = np.linspace(0.0, 2.5, 200)
    ys = np.linspace(-0.5, 1.5, 200)
    RS, YS = np.meshgrid(rs, ys)
    Z = RS + ty.CORE_PCE + 0.5 * (ty.CORE_PCE - ty.TARGET) + 0.5 * YS

    cf = ax.contourf(RS, YS, Z, levels=18, cmap="YlOrRd", alpha=.85)
    cs = ax.contour(RS, YS, Z, levels=[4.125], colors=[FG], linewidths=2.4)
    ax.clabel(cs, fmt={4.125: "实际 4.125%"}, fontsize=11, colors=FG)

    ax.plot([1.0], [0.0], "o", ms=13, color=BLUE,
            label="主流估计：r*=1%，缺口 0")
    ax.plot([1.2], [0.3], "s", ms=12, color=GREEN,
            label="2027 点阵图自洽点")
    ax.set_xlabel("自然利率 r*（%）", labelpad=10, color=MUTED)
    ax.set_ylabel("产出缺口 y（%）", color=MUTED)
    lg = ax.legend(frameon=False, fontsize=11, loc="upper left",
                   bbox_to_anchor=(0.0, 0.98))
    for t in lg.get_texts():
        t.set_color(FG)
    cb = fig.colorbar(cf, ax=ax)
    cb.set_label("规则建议利率（%）", color=MUTED)
    cb.ax.tick_params(colors=MUTED)

    fig.subplots_adjust(left=0.115, right=0.965, top=0.88, bottom=0.135)
    p = FIGS / "q3_surface.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_implied() -> Path:
    fig, ax = plt.subplots(figsize=(13.4, 6.0), dpi=160)
    fig.patch.set_facecolor("#03060c")
    dark(ax, "反推：要说明 4.125% 合理，r* 得多低")

    rs = np.linspace(0, 2.5, 300)
    for y, col in ((0.0, GOLD), (0.5, RED), (1.0, "#a05a2c")):
        i = rs + ty.CORE_PCE + 0.5 * (ty.CORE_PCE - ty.TARGET) + 0.5 * y
        ax.plot(rs, i, lw=3, color=col, label=f"产出缺口 y={y}%")
    ax.axhline(ty.I_MID, color=BLUE, ls="--", lw=2.6,
               label=f"实际 {ty.I_MID}%")


    for y, col in ((0.0, GOLD), (0.5, RED)):
        x = ty.implied_r_star(ty.I_MID, y=y)
        ax.plot([x], [ty.I_MID], "o", ms=12, color=col)
        ax.annotate(f"r*={x:.2f}%", (x, ty.I_MID), textcoords="offset points",
                    xytext=(10, 14), color=col, fontsize=13, weight="bold")

    ax.axvspan(1.0, 2.0, color=GREEN, alpha=.12)
    ax.text(1.5, 6.42, "主流 r* 估计区间", color=GREEN, fontsize=12,
            ha="center")
    # 2027 口径单独注明（π=2.7%，与当前不同）
    r27 = ty.implied_r_star(ty.DOT_2027, pi=ty.PROJ_CORE, y=0.3)
    ax.text(0.04, 3.70,
            f"用 2027 预测反推（π=2.7%）：点阵图 4.6% 对应 r*≈{r27:.1f}%",
            color=GOLD, fontsize=12, va="bottom")
    ax.set_xlabel("自然利率 r*（%）", labelpad=10, color=MUTED)
    ax.set_ylabel("规则建议利率（%）", labelpad=10, color=MUTED)
    ax.set_xlim(0, 2.5)
    ax.set_ylim(3.55, 6.75)
    lg = ax.legend(frameon=False, fontsize=11, loc="upper left",
                   bbox_to_anchor=(0.0, 0.98))
    for t in lg.get_texts():
        t.set_color(FG)
    fig.subplots_adjust(left=0.115, right=0.975, top=0.88, bottom=0.155)
    p = FIGS / "q4_implied.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_dots() -> Path:
    fig, ax = plt.subplots(1, 2, figsize=(14.4, 5.2), dpi=160)
    fig.patch.set_facecolor("#03060c")
    for a in ax:
        a.set_facecolor(BG)

    dark(ax[0], "点阵图：18 个点，中值 4.6%")
    groups = [("4.50–4.75%", 9, GOLD), ("4.75–5.00%", 8, RED),
              ("3.50–3.75%", 1, BLUE)]
    for i, (lab, n, col) in enumerate(groups):
        ax[0].barh(i, n, color=col, height=.55, alpha=.9)
        ax[0].text(n + .2, i, f"{n} 人", va="center", color=FG, fontsize=13)
    ax[0].axvline(9, color=FG, ls="--", lw=1.6)
    ax[0].set_yticks(range(len(groups)))
    ax[0].set_yticklabels([g[0] for g in groups], color=MUTED)
    ax[0].set_xlabel("预测人数")
    ax[0].set_xlim(0, 11)
    ax[0].invert_yaxis()

    dark(ax[1], "通胀的广度：52% vs 32%")
    ax[1].bar([0, 1], [ty.BREADTH_PRE, ty.BREADTH_NOW], width=.5,
              color=[BLUE, RED], alpha=.9)
    for x, v in ((0, ty.BREADTH_PRE), (1, ty.BREADTH_NOW)):
        ax[1].text(x, v + 1.2, f"{v:.0f}%", ha="center", color=FG,
                   fontsize=17, weight="bold")
    ax[1].set_xticks([0, 1])
    ax[1].set_xticklabels(["疫情前二十年\n平均", "过去 12 个月"], color=MUTED)
    ax[1].set_ylabel("涨幅超 3% 的分项占比（%）")
    ax[1].set_ylim(0, 62)
    ax[1].text(.5, 50, f"1.62 倍", ha="center", color=GOLD, fontsize=15,
               weight="bold")

    fig.tight_layout()
    p = FIGS / "q67_dots.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main() -> int:
    p1, p2, p3 = fig_surface(), fig_implied(), fig_dots()
    out = {
        "actual_mid": ty.I_MID, "core_pce": ty.CORE_PCE, "target": ty.TARGET,
        "dot_2027": ty.DOT_2027,
        "surface": {f"r={r}": {f"y={y}": round(ty.taylor(r, y=y), 2)
                               for y in (0.0, 0.5, 1.0)}
                    for r in (0.5, 1.0, 1.5, 2.0)},
        "implied_r_now": {f"y={y}": round(ty.implied_r_star(ty.I_MID, y=y), 2)
                          for y in (0.0, 0.5, 1.0)},
        "implied_r_2027": {f"y={y}": round(ty.implied_r_star(ty.DOT_2027,
                                                            pi=ty.PROJ_CORE, y=y), 2)
                           for y in (0.0, 0.5, 1.0)},
        "gap_range": [-2.07, -0.32],
        "breadth": {"now": ty.BREADTH_NOW, "pre": ty.BREADTH_PRE,
                    "ratio": round(ty.breadth_ratio(), 2)},
    }
    (RES / "q3_taylor.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"[图] {p1.name}, {p2.name}, {p3.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
