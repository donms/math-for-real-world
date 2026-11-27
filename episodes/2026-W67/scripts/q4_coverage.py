"""Q4：八成时间没有地面指令，谁在开飞船。"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams
from matplotlib.patches import Circle, Polygon

import orbit as ob

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

TOTAL_MIN = 210.0


def main() -> int:
    T = ob.period(ob.H_STATION)
    lam = ob.half_arc_deg(5.0)
    per_pass = ob.pass_minutes(5.0)

    rows = []
    for n in (1, 3, 5, 8):
        total = n * 2 * per_pass          # 2.28 圈内，每站最多过境 2 次
        rows.append({"stations": n, "visible_min": round(total, 1),
                     "share": round(total / TOTAL_MIN * 100, 1)})

    fig, ax = plt.subplots(1, 2, figsize=(13.0, 4.9), dpi=160)

    # 左：几何
    ax[0].set_aspect("equal")
    ax[0].add_patch(Circle((0, 0), 1, color="#1a2c46", zorder=2))
    ax[0].text(0, 0, "地球", color="#8fa3bb", ha="center", va="center", fontsize=11)
    rs = ob.sma(ob.H_STATION) / ob.R_E
    ax[0].add_patch(Circle((0, 0), rs, fill=False, ec="#e8604a", lw=2, ls="--"))
    ax[0].text(0.15, rs + 0.08, "空间站轨道", color="#e8604a", fontsize=10)

    eps = math.radians(5.0)
    # 地面站位置（地心角 lam）
    gx, gy = math.cos(math.radians(lam)), math.sin(math.radians(lam))
    ax[0].plot([gx], [gy], "s", ms=11, color="#7fb069", zorder=5)
    ax[0].text(gx + 0.06, gy + 0.06, "地面站", color="#7fb069", fontsize=10)
    # 视线到空间站（在可见弧端点）
    sx, sy = gx * rs, gy * rs
    ax[0].plot([gx, sx], [gy, sy], color="#d4a017", lw=1.8, ls="--", zorder=4)
    # 可见弧
    th = np.linspace(math.radians(-lam), math.radians(lam), 60) + math.radians(lam) * 0
    ax[0].plot(rs * np.cos(th), rs * np.sin(th), color="#569cd6", lw=4, alpha=.9,
               zorder=3, solid_capstyle="round")
    ax[0].annotate(f"可见弧\n{per_pass:.1f} 分钟", (rs * math.cos(math.radians(lam*0)),
                 rs * math.sin(math.radians(lam*0))), textcoords="offset points",
                 xytext=(-70, -34), fontsize=10, color="#569cd6")
    ax[0].set_xlim(-1.35, 1.75)
    ax[0].set_ylim(-1.35, 1.55)
    ax[0].axis("off")
    ax[0].set_title(f"一座站，一圈只能看 {per_pass:.1f} 分钟", fontsize=12)

    # 右：覆盖率
    ns = [r["stations"] for r in rows]
    shares = [r["share"] for r in rows]
    bars = ax[1].bar([str(n) for n in ns], shares, color="#569cd6", width=.6)
    for b, v in zip(bars, shares):
        ax[1].text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%",
                   ha="center", fontsize=11)
    ax[1].axhline(100, color="#8fa3bb", ls=":", lw=1.2)
    ax[1].fill_between([-.5, 3.5], [100, 100], color="#e8604a", alpha=.12)
    ax[1].text(1.5, 88, "这部分，没有地面指令", color="#e8604a", fontsize=11,
               ha="center")
    ax[1].set_xlabel("测控站数量")
    ax[1].set_ylabel("3.5 小时内可见时间占比（%）")
    ax[1].set_title("站再多，也盖不满", fontsize=12)
    ax[1].set_ylim(0, 105)
    ax[1].grid(alpha=.2, axis="y")

    fig.tight_layout()
    fig.savefig(FIGS / "q4_coverage.png")

    out = {"period_min": round(T, 2), "half_arc_deg": round(lam, 2),
           "per_pass_min": round(per_pass, 2), "total_min": TOTAL_MIN,
           "by_stations": rows,
           "note": "每站按 2.28 圈内最多 2 次过境估算（③）"}
    (RES / "q4_coverage.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                          encoding="utf-8")

    print(f"单站半弧 {lam:.2f}°，单次可见 {per_pass:.2f} 分钟")
    for r in rows:
        print(f"  {r['stations']} 站 → 可见 {r['visible_min']:.1f} 分钟（{r['share']:.0f}%）")
    print(f"[图] {FIGS/'q4_coverage.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
