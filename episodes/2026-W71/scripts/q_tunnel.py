"""W71 主图：临界风速、逆流长度、烟前锋、ASET vs RSET。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

import tunnel as tn

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

BG, FG, MUTED = "#0a1524", "#eef2f8", "#8fa3bb"
RED, GOLD, GREEN, BLUE = "#e8604a", "#d4a017", "#7fb069", "#569cd6"
H, A = 6.0, 60.0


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


def fig_critical() -> Path:
    fig, ax = plt.subplots(1, 2, figsize=(14.4, 5.2), dpi=160)
    for a in ax:
        a.set_facecolor(BG)
    fig.patch.set_facecolor("#03060c")

    Q = np.linspace(2, 120, 300)
    dark(ax[0], "临界风速：两种估算差约一倍")
    ax[0].plot(Q, [tn.critical_velocity(q * 1e6, H) for q in Q], color=RED, lw=3,
               label="Li–Ingason（逆流归零）")
    ax[0].plot(Q, [tn.kennedy_velocity(q * 1e6, H, A) for q in Q], color=BLUE, lw=3,
               ls="--", label="Kennedy 式")
    for name, q in (("小汽车", 5), ("大巴", 25), ("货车", 50)):
        ax[0].axvline(q, color=MUTED, ls=":", lw=1.2)
        ax[0].text(q + 2, 0.4, name, color=MUTED, fontsize=10)
    ax[0].set_xlabel("热释放速率 (MW)")
    ax[0].set_ylabel("临界风速 (m/s)")
    ax[0].set_ylim(0, 7)
    lg = ax[0].legend(frameon=False, fontsize=11, loc="lower right")
    for t in lg.get_texts():
        t.set_color(FG)

    dark(ax[1], "逆流长度：通风不足时烟会倒着走")
    V = np.linspace(0.6, 6.0, 300)
    for name, q, col in (("小汽车 5 MW", 5e6, GREEN), ("大巴 25 MW", 25e6, GOLD),
                         ("货车 50 MW", 50e6, RED)):
        ax[1].plot(V, [tn.backlayering(v, q, H) for v in V], color=col, lw=3,
                   label=name)
    ax[1].set_xlabel("纵向通风速度 (m/s)")
    ax[1].set_ylabel("上游逆流长度 (m)")
    ax[1].set_xlim(0.6, 6.0)
    ax[1].set_ylim(0, 320)
    lg = ax[1].legend(frameon=False, fontsize=11)
    for t in lg.get_texts():
        t.set_color(FG)

    fig.tight_layout()
    p = FIGS / "q34_critical.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_front() -> Path:
    fig, ax = plt.subplots(figsize=(14.4, 5.8), dpi=160)
    dark(ax, "烟前锋推进：2400 米隧道约 12 分钟充满")
    fig.patch.set_facecolor("#03060c")
    t = np.linspace(0, 15 * 60, 400)  # s
    for name, q, v, col in (("小汽车 5 MW（V=2 m/s）", 5e6, 2.0, GREEN),
                            ("大巴 25 MW（V=2 m/s）", 25e6, 2.0, GOLD),
                            ("货车 50 MW（V=2 m/s）", 50e6, 2.0, RED)):
        vf = tn.front_speed(v, q, H)
        ax.plot(t / 60, vf * t, color=col, lw=3, label=name)
    ax.axhline(600, color=MUTED, ls=":", lw=1.4)
    ax.text(0.3, 640, "本案例起火点距出口约 600 m", color=MUTED, fontsize=11)
    ax.axhline(2400, color=MUTED, ls="--", lw=1.2)
    ax.text(0.3, 2440, "隧道全长 2400 m", color=MUTED, fontsize=11)
    ax.set_xlabel("起火后时间 (分钟)")
    ax.set_ylabel("烟前锋距起火点 (m)")
    ax.set_xlim(0, 15)
    ax.set_ylim(0, 2700)
    lg = ax.legend(frameon=False, fontsize=11, loc="lower right")
    for tg in lg.get_texts():
        tg.set_color(FG)
    fig.tight_layout()
    p = FIGS / "q7_front.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def fig_aset() -> Path:
    """ASET vs RSET：三种隧道长度。"""
    fig, ax = plt.subplots(figsize=(13.6, 5.4), dpi=160)
    dark(ax, "跑不过烟：只靠跑到洞口，三种长度都差一截")
    fig.patch.set_facecolor("#03060c")

    rows = []
    for L in (500, 1500, 2400):
        x_fire = L * 0.75                  # 起火点距入口 3/4 处
        d_exit = L - x_fire                # 到最近出口的距离
        vf = tn.front_speed(2.0, 50e6, H)  # 50 MW, 2 m/s
        aset = d_exit / vf                 # 烟前锋到达出口的时间（保守当 ASET）
        rset = tn.walk_time(d_exit)
        rows.append({"L": L, "d": d_exit, "aset": aset, "rset": rset,
                     "margin": aset - rset})

    x = np.arange(len(rows))
    ax.bar(x - 0.2, [r["aset"] / 60 for r in rows], width=0.38, color=BLUE,
           label="ASET（烟到达出口）")
    ax.bar(x + 0.2, [r["rset"] / 60 for r in rows], width=0.38, color=GOLD,
           label="RSET（步行到出口）")
    ax.set_xticks(x)
    ax.set_xticklabels([f'{r["L"]} m\n距出口 {r["d"]:.0f} m' for r in rows])
    for i, r in enumerate(rows):
        ax.text(i, max(r["aset"], r["rset"]) / 60 + 0.4,
                f'裕度 {r["margin"]/60:.1f} min', ha="center", color=FG,
                fontsize=12, weight="bold")
    ax.set_ylabel("时间 (分钟)")
    ax.text(0.02, 0.92,
            "烟前锋约 3.3 m/s，步行约 1.2 m/s\n→ 在烟的下游，速度永远追不上",
            transform=ax.transAxes, color=RED, fontsize=12, va="top")
    lg = ax.legend(frameon=False, fontsize=12, loc="upper right")
    for t in lg.get_texts():
        t.set_color(FG)
    fig.tight_layout()
    p = FIGS / "q6_aset.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)
    return p


def main() -> int:
    p1, p2, p3 = fig_critical(), fig_front(), fig_aset()
    out = {
        "geometry": {"H": H, "A": A},
        "critical": {n: {"li": round(tn.critical_velocity(q, H), 2),
                         "kennedy": round(tn.kennedy_velocity(q, H, A), 2)}
                     for n, q in (("car", 5e6), ("bus", 25e6), ("truck", 50e6))},
        "backlayering_50MW": {str(v): round(tn.backlayering(v, 50e6, H), 1)
                              for v in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)},
        "front_600m_min": round(600 / tn.front_speed(2.0, 50e6, H) / 60, 1),
        "fill_2400m_min": round(2400 / tn.front_speed(2.0, 50e6, H) / 60, 1),
    }
    (RES / "q34_tunnel.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                         encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print(f"[图] {p1.name}, {p2.name}, {p3.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
