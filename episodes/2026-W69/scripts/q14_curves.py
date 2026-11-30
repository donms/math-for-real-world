"""W69 主图：三条复杂度曲线、2048 位对照、交叉点。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

import factoring as fx

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

GOLD, RED, GREEN, BLUE = "#d4a017", "#e8604a", "#7fb069", "#569cd6"


def fig_curves() -> Path:
    bits = np.logspace(2, 4.2, 300)
    fig, ax = plt.subplots(1, 2, figsize=(14.4, 5.6), dpi=160)
    for a in ax:
        a.set_facecolor("#0a1524")
    fig.patch.set_facecolor("#03060c")

    lg = [fx.log_L(b, *fx.GNFS) for b in bits]
    ln = [fx.log_L(b, *fx.NEW) for b in bits]
    lo = [fx.log_L(b, *fx.OLD) for b in bits]
    ax[0].loglog(bits, lg, color=GREEN, lw=3, label="GNFS 实用（未证明）")
    ax[0].loglog(bits, lo, color=BLUE, lw=3, label="旧界 1992（已证明）")
    ax[0].loglog(bits, ln, color=RED, lw=3, label="新定理 2026（已证明）")
    ax[0].axvline(2048, color="#8fa3bb", ls=":", lw=2)
    ax[0].text(2200, 3, "RSA-2048", color="#8fa3bb", fontsize=11, rotation=90)
    ax[0].set_xlabel("密钥位数", color="#a8b6c8")
    ax[0].set_ylabel(r"$\log_{10} L$（运算量级）", color="#a8b6c8")
    ax[0].set_title("新定理的常数把曲线抬到了最上面", fontsize=13, color="#eef2f8")
    lg_ = ax[0].legend(frameon=False, fontsize=10, loc="upper left")
    for t_ in lg_.get_texts():
        t_.set_color("#dfe8f4")
    ax[0].grid(alpha=.25, which="both")
    ax[0].tick_params(colors="#8fa3bb")
    for s in ax[0].spines.values():
        s.set_color("#2a3a50")

    # 右：2048 位柱状（线性轴，柱高 = log10 L 的指数）
    b = 2048
    vals = [fx.log_L(b, *fx.GNFS), fx.log_L(b, *fx.OLD), fx.log_L(b, *fx.NEW)]
    names = ["GNFS\n(未证明)", "旧界 1992\n(已证明)", "新定理 2026\n(已证明)"]
    cols = [GREEN, BLUE, RED]
    ax[1].bar(names, vals, color=cols, width=.55)
    for i, v in enumerate(vals):
        ax[1].text(i, v + 60, f"$10^{{{v:.0f}}}$", ha="center",
                   color="#eef2f8", fontsize=17, weight="bold")
    ax[1].set_ylabel(r"$\log_{10} L$ 的指数", color="#a8b6c8")
    ax[1].set_title("2048 位：新定理比旧界差 $10^{1877}$ 倍", fontsize=13,
                    color="#eef2f8")
    ax[1].grid(alpha=.25, axis="y")
    ax[1].tick_params(colors="#8fa3bb")
    for sp_ in ax[1].spines.values():
        sp_.set_color("#2a3a50")
    ax[1].set_facecolor("#0a1524")
    ax[1].tick_params(axis="x", labelsize=10)
    ax[1].set_ylim(0, 2250)

    fig.tight_layout()
    p = FIGS / "q1_curves.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_crossover() -> Path:
    """交叉点在 6e13 位：用对数坐标展示三条线在现实范围永不相交。"""
    bits = np.logspace(2, 14.2, 500)
    fig, ax = plt.subplots(figsize=(13.6, 5.4), dpi=160)
    ax.set_facecolor("#0a1524")
    fig.patch.set_facecolor("#03060c")
    lg = [fx.log_L(b, *fx.GNFS) for b in bits]
    ln = [fx.log_L(b, *fx.NEW) for b in bits]
    lo = [fx.log_L(b, *fx.OLD) for b in bits]
    ax.loglog(bits, lg, color=GREEN, lw=2.8, label="GNFS（未证明）")
    ax.loglog(bits, lo, color=BLUE, lw=2.8, label="旧界 1992")
    ax.loglog(bits, ln, color=RED, lw=2.8, label="新定理 2026")
    ax.axvline(6.07e13, color=GOLD, ls="--", lw=2.2)
    ax.text(6.5e12, 3e5, "交叉点\n≈6×10$^{13}$ 位", color=GOLD, fontsize=11)
    ax.axvline(2048, color="#8fa3bb", ls=":", lw=2)
    ax.text(2300, 3e1, "RSA-2048", color="#8fa3bb", fontsize=10, rotation=90)
    ax.axvline(408, color="#7fb069", ls=":", lw=1.6)
    ax.text(430, 3e4, "GNFS 在 408 位\n就超过旧界", color=GREEN, fontsize=10)
    ax.set_xlabel("密钥位数（对数轴）", color="#a8b6c8")
    ax.set_ylabel(r"$\log_{10} L$", color="#a8b6c8")
    ax.set_title("新定理要优于 34 年前的旧界，需要 6×10$^{13}$ 位", fontsize=13,
                 color="#eef2f8")
    lg2_ = ax.legend(frameon=False, fontsize=10, loc="upper left")
    for t_ in lg2_.get_texts():
        t_.set_color("#dfe8f4")
    ax.grid(alpha=.25, which="both")
    ax.tick_params(colors="#8fa3bb")
    for s in ax.spines.values():
        s.set_color("#2a3a50")
    fig.tight_layout()
    p = FIGS / "q4_crossover.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main() -> int:
    c = fig_crossover()
    cu = fig_curves()
    b = 2048
    out = {
        "L_2048": {"gnfs": round(fx.log_L(b, *fx.GNFS), 1),
                   "new": round(fx.log_L(b, *fx.NEW), 1),
                   "old": round(fx.log_L(b, *fx.OLD), 1)},
        "gap_new_vs_old": round(fx.log_L(b, *fx.NEW) - fx.log_L(b, *fx.OLD), 0),
        "gap_new_vs_gnfs": round(fx.log_L(b, *fx.NEW) - fx.log_L(b, *fx.GNFS), 0),
        "crossover_new_vs_old_bits": float(f"{fx.crossover(*fx.NEW, *fx.OLD):.3e}"),
        "crossover_gnfs_vs_old_bits": round(fx.crossover(*fx.GNFS, *fx.OLD), 1),
        "table": {str(b_): {"gnfs": round(fx.log_L(b_, *fx.GNFS), 1),
                            "new": round(fx.log_L(b_, *fx.NEW), 1),
                            "old": round(fx.log_L(b_, *fx.OLD), 1)}
                  for b_ in (256, 512, 829, 1024, 2048, 4096)},
    }
    (RES / "q1_curves.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                       encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "table"},
                     ensure_ascii=False, indent=2))
    print(f"[图] {cu.name}, {c.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
