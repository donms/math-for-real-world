"""Q3：相位窗口有多窄。"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams
from matplotlib.patches import Wedge, Circle

import orbit as ob

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)


def main() -> int:
    h = ob.hohmann(200, ob.H_STATION)
    la = ob.lead_angle(h["minutes"], 200, ob.H_STATION)
    T = ob.period(ob.H_STATION)

    tols = np.array([0.5, 1, 2, 3.8, 5, 10, 20])
    windows = 2 * tols / 360.0 * T          # 分钟

    fig, ax = plt.subplots(1, 2, figsize=(13.0, 5.0), dpi=160)

    # 左：角度标尺（3.8° 在整轨道图上小到看不见，改用放大标尺）
    lead = la["lead_deg"]
    ax[0].axhline(0, color="#333", lw=2.2, zorder=1)
    for d in range(0, 21, 2):
        ax[0].plot([d, d], [-0.12, 0.12], color="#666", lw=1.2)
        ax[0].text(d, -0.34, f"{d}°", ha="center", fontsize=9, color="#8fa3bb")
    ax[0].axvspan(0, lead, color="#d4a017", alpha=.22, zorder=0)
    ax[0].plot([0], [0], "o", ms=16, color="#569cd6", zorder=5)
    ax[0].text(0.25, 0.30, "飞船点火位置", color="#569cd6", fontsize=11)
    ax[0].plot([lead], [0], "o", ms=16, color="#7fb069", zorder=5)
    ax[0].text(lead + 0.5, 0.62, "空间站", color="#7fb069", fontsize=12)
    ax[0].annotate("", xy=(lead, 0.15), xytext=(0, 0.15),
                   arrowprops=dict(arrowstyle="<->", color="#d4a017", lw=2))
    ax[0].text(lead / 2, 0.72, f"{lead:.1f}°", color="#d4a017", fontsize=17,
               fontweight="bold", ha="center")
    ax[0].text(lead / 2, -0.72,
               f"= {la['window_min']*60:.0f} 秒\n这就是全部允许的误差",
               color="#d4a017", fontsize=12, ha="center")
    ax[0].set_xlim(-1.2, 20)
    ax[0].set_ylim(-1.05, 1.0)
    ax[0].axis("off")
    ax[0].set_title("点火时，空间站必须正好领先这么多", fontsize=12)

    # 右：窗口宽度
    ax[1].plot(tols, windows, "o-", color="#e8604a", lw=2.4, ms=7)
    ax[1].axvline(3.8, color="#d4a017", ls="--", lw=1.6)
    ax[1].axhline(la["window_min"], color="#d4a017", ls="--", lw=1.6)
    ax[1].plot([3.8], [la["window_min"]], "o", ms=11, color="#d4a017")
    ax[1].annotate(f"±3.8° → 窗口 {la['window_min']*60:.0f} 秒",
                   (3.8, la["window_min"]), textcoords="offset points",
                   xytext=(14, 16), fontsize=11, color="#d4a017",
                   fontweight="bold")
    ax[1].set_xlabel("允许的相位误差（±度）")
    ax[1].set_ylabel("发射窗口宽度（分钟）")
    ax[1].set_title("窗口窄到什么程度", fontsize=12)
    ax[1].grid(alpha=.25)

    fig.tight_layout()
    fig.savefig(FIGS / "q3_window.png")

    out = {"transfer_min": round(h["minutes"], 2),
           "target_deg_during": round(la["target_deg"], 2),
           "lead_deg": round(la["lead_deg"], 2),
           "window_sec": round(la["window_min"] * 60, 1),
           "tolerance_table": [{"tol_deg": float(t), "window_min": round(float(w), 2)}
                               for t, w in zip(tols, windows)]}
    (RES / "q3_window.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                        encoding="utf-8")

    print(f"转移 {h['minutes']:.2f} 分钟：目标转过 {la['target_deg']:.2f}°，飞船转过 180°")
    print(f"⇒ 领先角 {la['lead_deg']:.2f}°，窗口 {la['window_min']*60:.1f} 秒")
    print(f"[图] {FIGS/'q3_window.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
