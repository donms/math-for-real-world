"""W71 起火点位置：距最近出口多远，决定谁能跑出去。"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams

import tunnel as tn

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

H, V, Q, V_WALK, L = 6.0, 2.0, 50e6, 1.2, 2400.0
BG, FG, MUTED = "#0a1524", "#eef2f8", "#8fa3bb"
RED, GOLD, GREEN, BLUE = "#e8604a", "#d4a017", "#7fb069", "#569cd6"


def analyse(d_near: float, v: float = V, q: float = Q) -> dict:
    """d_near = 火源到最近出口的距离。烟被吹向近端。"""
    vf = tn.front_speed(v, q, H)
    lb = min(tn.backlayering(v, q, H), L - d_near)
    r = V_WALK / vf
    doomed = d_near * (1 - r)      # 近端侧：跑不赢区
    safe = d_near * r              # 近端侧：跑得赢区
    far = L - d_near               # 远端侧总长
    return {"d_near": d_near, "far": far, "vf": vf,
            "t_near": d_near / vf, "t_far": far / vf,
            "doomed": doomed, "safe": safe, "back": lb,
            "far_clear": far - lb}


def main() -> int:
    cases = [600, 1200]
    rows = [analyse(d) for d in cases]

    print("距最近出口  烟到近端  近端跑不赢  近端跑得赢  远端长度  远端逆流  远端清晰")
    for r in rows:
        print(f"{r['d_near']:8.0f} m  {r['t_near']/60:6.1f} min  {r['doomed']:8.0f} m"
              f"  {r['safe']:8.0f} m  {r['far']:7.0f} m  {r['back']:6.0f} m"
              f"  {r['far_clear']:7.0f} m")

    fig, ax = plt.subplots(figsize=(15.0, 6.0), dpi=160)
    fig.patch.set_facecolor("#03060c")
    ax.set_facecolor("#03060c")
    ax.set_xlim(-120, L + 120)
    ax.set_ylim(-0.95, len(rows) + 0.75)
    ax.axis("off")

    for i, r in enumerate(rows):
        y = i
        x_fire = r["far"]          # 以入口为原点，火源在"远端长度"处
        d = r["d_near"]
        # 左侧（远端侧）：逆流烟 + 清晰
        ax.add_patch(plt.Rectangle((0, y - 0.20), r["back"], 0.40, fc="#8a5a2a",
                                   ec="none", alpha=.85))
        ax.add_patch(plt.Rectangle((r["back"], y - 0.20), r["far"] - r["back"], 0.40,
                                   fc=GREEN, ec="none", alpha=.85))
        # 右侧（近端侧）：跑不赢 + 跑得赢
        ax.add_patch(plt.Rectangle((x_fire + r["safe"], y - 0.20), r["doomed"], 0.40,
                                   fc=RED, ec="none", alpha=.85))
        ax.add_patch(plt.Rectangle((x_fire, y - 0.20), r["safe"], 0.40,
                                   fc=BLUE, ec="none", alpha=.85))
        ax.plot([x_fire], [y], marker="v", ms=14, color=GOLD, zorder=5)
        ax.text(-30, y, f"距最近出口\n{d:.0f} m", ha="right", va="center",
                color=FG, fontsize=12, weight="bold")
        ax.text(x_fire + r["safe"] + r["doomed"] / 2, y + 0.30,
                f"跑不赢 {r['doomed']:.0f} m", ha="center", va="bottom",
                color=RED, fontsize=12, weight="bold")
        ax.text(x_fire + r["safe"] / 2, y + 0.30, f"跑得赢 {r['safe']:.0f} m",
                ha="center", va="bottom", color=BLUE, fontsize=11)

    ax.text(L / 2, len(rows) + 0.30,
            "通风把烟吹向近端出口（2 m/s，火源 50 MW）", ha="center",
            color=MUTED, fontsize=13)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=BLUE, alpha=.85, label="近端侧·跑得赢"),
               plt.Rectangle((0, 0), 1, 1, fc=RED, alpha=.85, label="近端侧·跑不赢（须找横通道）"),
               plt.Rectangle((0, 0), 1, 1, fc="#8a5a2a", alpha=.85, label="远端侧·逆流烟"),
               plt.Rectangle((0, 0), 1, 1, fc=GREEN, alpha=.85, label="远端侧·清晰")]
    lg = ax.legend(handles=handles, frameon=False, fontsize=11.5, ncol=4,
                   loc="lower center", bbox_to_anchor=(0.5, -0.04))
    for t in lg.get_texts():
        t.set_color(FG)
    ax.set_title("同一场火：烟吹向哪一侧，哪一侧就是死区", color=FG,
                 fontsize=15, pad=34)
    ax.text(L / 2, -0.62,
            "规律：近端侧约 64% 的长度跑不赢（烟 3.3 m/s vs 人 1.2 m/s）",
            ha="center", color=GOLD, fontsize=13, weight="bold")

    fig.tight_layout()
    p = FIGS / "q5_position.png"
    fig.savefig(p, facecolor=fig.get_facecolor())
    plt.close(fig)

    out = {"L": L, "V": V, "Q_mw": 50.0, "v_walk": V_WALK, "v_front": round(rows[0]["vf"], 2),
           "rows": [{k: round(v, 1) for k, v in r.items()} for r in rows],
           "rule": "近端侧跑不赢区 = 距出口距离 ×(1 − 1.2/烟前锋速度)"}
    (RES / "q5_position.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                          encoding="utf-8")
    print(f"\n[图] {p.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
