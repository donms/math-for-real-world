"""Q1+Q2：把时间换成圈数；省的是圈数，不是速度。"""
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

PLANS = [
    ("早期方案", 2 * 1440, "2 天"),
    ("上一代", 390, "6.5 小时"),
    ("神舟二十四号", 210, "3.5 小时"),
    ("联盟 MS-17", 183, "3 小时 03 分"),
]


def main() -> int:
    T = ob.period(ob.H_STATION)
    rows = [{"name": n, "minutes": m, "label": lab,
             "laps": round(ob.laps(m), 2)} for n, m, lab in PLANS]

    h = ob.hohmann(200, ob.H_STATION)

    # 追赶速率曲线
    dts = np.logspace(-0.5, 1.2, 200)
    laps_needed = [ob.catchup_laps(d) for d in dts]
    hours = np.array(laps_needed) * T / 60

    fig, ax = plt.subplots(1, 2, figsize=(13.0, 4.8), dpi=160)

    # 左：圈数对比
    names = [r["name"] for r in rows]
    vals = [r["laps"] for r in rows]
    colors = ["#8fa3bb", "#8fb8d8", "#e8604a", "#7fb069"]
    y = np.arange(len(rows))
    ax[0].barh(y, vals, color=colors, height=.58)
    ax[0].set_yticks(y)
    ax[0].set_yticklabels([f"{r['name']}\n{r['label']}" for r in rows])
    for i, v in enumerate(vals):
        ax[0].text(v + 0.4, i, f"{v:.2f} 圈", va="center", fontsize=11)
    ax[0].set_xlabel("绕地球圈数")
    ax[0].set_title("同一个任务，四种圈数", fontsize=12)
    ax[0].set_xlim(0, max(vals) * 1.22)
    ax[0].grid(alpha=.2, axis="x")

    # 右：追赶速率
    ax[1].loglog(dts, hours, color="#569cd6", lw=2.4)
    ax[1].axhline(2 * T / 60, color="#e8604a", ls="--", lw=1.6,
                  label=f"2 圈 = {2*T/60:.2f} 小时（下界）")
    ax[1].axhline(48, color="#7fb069", ls=":", lw=1.6, label="2 天")
    for d in (1.5, 3.0):
        hrs = ob.catchup_laps(d) * T / 60
        ax[1].plot([d], [hrs], "o", color="#d4a017", ms=8)
        ax[1].annotate(f"每圈追 {d} 分钟\n需 {hrs:.0f} 小时",
                       (d, hrs), textcoords="offset points", xytext=(10, 8),
                       fontsize=9, color="#d4a017")
    ax[1].set_xlabel("每圈净追的分钟数 ΔT")
    ax[1].set_ylabel("追完 180° 所需时间（小时）")
    ax[1].set_title("慢方案为什么慢：每圈只追一点点", fontsize=12)
    ax[1].legend(frameon=False, fontsize=9)
    ax[1].grid(alpha=.25, which="both")

    fig.tight_layout()
    fig.savefig(FIGS / "q12_laps.png")

    out = {"period_min": round(T, 2), "plans": rows,
           "hohmann": {k: round(v, 2) for k, v in h.items()},
           "catchup": {"dt_1.5min_laps": round(ob.catchup_laps(1.5), 1),
                       "dt_1.5min_hours": round(ob.catchup_laps(1.5) * T / 60, 1)}}
    (RES / "q12_laps.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                       encoding="utf-8")

    print(f"周期 {T:.2f} 分钟")
    for r in rows:
        print(f"  {r['name']:12s} {r['label']:10s} → {r['laps']:5.2f} 圈")
    print(f"霍曼 Δv 合计 {h['dv_total_ms']:.1f} m/s，转移 {h['minutes']:.2f} 分钟")
    print(f"[图] {FIGS/'q12_laps.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
