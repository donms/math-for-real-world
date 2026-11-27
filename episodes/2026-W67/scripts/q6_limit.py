"""Q6：还能更快吗 —— 圈数下界与代价转移。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

import orbit as ob

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)


def main() -> int:
    T = ob.period(ob.H_STATION)
    h = ob.hohmann(200, ob.H_STATION)
    dv_h = h["dv_total_ms"]

    laps_n = np.array([1, 2, 3, 4, 5])
    hours = laps_n * T / 60

    fig, ax = plt.subplots(1, 2, figsize=(13.0, 4.9), dpi=160)

    # 左：圈数 vs 时间，标出两条现实线
    ax[0].plot(laps_n, hours, "o-", color="#569cd6", lw=2.4, ms=8, zorder=3)
    ax[0].axhline(3.5, color="#e8604a", ls="--", lw=1.8)
    ax[0].text(4.75, 3.58, "神舟二十四号 3.5 小时", color="#e8604a",
               fontsize=10, ha="right")
    ax[0].plot([2.28], [3.5], "o", ms=12, color="#e8604a", zorder=4)
    ax[0].axhline(3.05, color="#7fb069", ls="--", lw=1.8)
    ax[0].text(4.75, 3.13, "联盟 MS-17 3:03（2 圈）", color="#7fb069",
               fontsize=10, ha="right")
    ax[0].plot([1.98], [3.05], "o", ms=12, color="#7fb069", zorder=4)
    # 1 圈区域
    ax[0].axvspan(0.7, 1.5, color="#8fa3bb", alpha=.18)
    ax[0].text(1.1, 4.3, "尚无\n载人先例", color="#8fa3bb", fontsize=10, ha="center")
    ax[0].set_xlabel("绕地球圈数")
    ax[0].set_ylabel("从发射到对接（小时）")
    ax[0].set_title(f"下界是 2 圈：{2*T/60:.2f} 小时", fontsize=12)
    ax[0].set_xlim(0.6, 5.2)
    ax[0].set_ylim(0, 8.2)
    ax[0].grid(alpha=.25)

    # 右：平面偏差 vs 霍曼
    dis = [0.5, 1.0, 2.0, 3.0, 5.0]
    dvs = [ob.plane_change_dv(d) for d in dis]
    xs = np.arange(len(dis))
    bars = ax[1].bar(xs, dvs, color="#e8604a", width=.6)
    ax[1].axhline(dv_h, color="#569cd6", ls="--", lw=2.2)
    ax[1].text(len(dis) - 0.55, dv_h + 14, f"霍曼全程 {dv_h:.0f} m/s",
               color="#569cd6", fontsize=11, ha="right")
    for b, v in zip(bars, dvs):
        ax[1].text(b.get_x() + b.get_width() / 2, v + 10, f"{v:.0f}",
                   ha="center", fontsize=10)
    ax[1].set_xticks(xs)
    ax[1].set_xticklabels([f"{d}°" for d in dis])
    ax[1].set_xlabel("入轨时的轨道面偏差")
    ax[1].set_ylabel("修正所需 Δv（m/s）")
    ax[1].set_title("偏 1 度，就比整趟变轨还贵", fontsize=12)
    ax[1].grid(alpha=.2, axis="y")

    fig.tight_layout()
    fig.savefig(FIGS / "q6_limit.png")

    out = {"period_min": round(T, 2),
           "laps_to_hours": [{"laps": int(l), "hours": round(float(hh), 2)}
                             for l, hh in zip(laps_n, hours)],
           "floor_2laps_hours": round(2 * T / 60, 3),
           "shenzhou_hours": 3.5,
           "extra_min_over_2laps": round(210 - 2 * T, 1),
           "plane_change_ms": [{"di_deg": d, "dv_ms": round(ob.plane_change_dv(d), 1)}
                               for d in dis],
           "hohmann_total_ms": round(dv_h, 1)}
    (RES / "q6_limit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                       encoding="utf-8")

    print(f"2 圈 = {2*T/60:.2f} 小时；3.5 小时比它多 {210-2*T:.1f} 分钟")
    for d in dis:
        print(f"  平面偏 {d}° → {ob.plane_change_dv(d):.0f} m/s（霍曼 {dv_h:.0f}）")
    print(f"[图] {FIGS/'q6_limit.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
