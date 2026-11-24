"""Q2：数值证据的极限 —— 零点都在线上，但这不能证明。

1. 前 N 个零点的实部偏差（机器精度）
2. 零点间距统计 vs GUE（随机矩阵）
3. 零点计数 vs Riemann–von Mangoldt 预测
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams

import numtheory as nt

rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
rcParams["axes.unicode_minus"] = False

EP = Path(__file__).resolve().parents[1]
RES = EP / "results"
FIGS = RES / "figs"
FIGS.mkdir(parents=True, exist_ok=True)

NZ = 600


def main() -> int:
    cache = RES / "zeros_cache.json"
    if cache.exists():
        g = json.loads(cache.read_text(encoding="utf-8"))
        print(f"[缓存] {len(g)} 个零点")
    else:
        zs = nt.zeros(NZ, dps=30)
        g = [float(z.imag) for z in zs]
        cache.write_text(json.dumps(g), encoding="utf-8")
        print(f"[算完] {len(g)} 个零点")

    g = np.array(g)
    re_dev = [abs(z.real - 0.5) for z in nt.zeros(min(5, NZ), dps=30)]
    print(f"前 5 个零点实部偏差（30 位精度）: {['%.1e' % d for d in re_dev]}")

    # 归一化间距
    prev = np.array([0.0] + list(g[:-1]))
    spacing = g - prev
    scale = 2 * np.pi / np.log(np.maximum(g, 3.0) / (2 * np.pi))
    s_norm = spacing[1:] / scale[1:]

    # Riemann–von Mangoldt 计数
    def n_rm(T: float) -> float:
        return T / (2 * math.pi) * math.log(T / (2 * math.pi * math.e)) + 7 / 8

    # --- 图 ---
    fig, ax = plt.subplots(1, 2, figsize=(13.0, 4.7), dpi=160)

    # 左：零点密度（γ_n 随 n 增长）+ 公式预测
    ns = np.arange(1, len(g) + 1)
    ax[0].plot(g, ns, "o", ms=2.6, color="#569cd6", label=f"前 {len(g)} 个零点")
    Tg = np.linspace(10, g.max(), 400)
    ax[0].plot(Tg, [n_rm(t) for t in Tg], color="#e8604a", lw=1.8,
               label="Riemann–von Mangoldt 预测")
    ax[0].set_xlabel("虚部 t")
    ax[0].set_ylabel("不超过 t 的零点个数")
    ax[0].set_title("零点密度被一个公式精确预测", fontsize=12)
    ax[0].legend(frameon=False, fontsize=9, loc="upper left")
    ax[0].grid(alpha=.25)

    hist, edges = np.histogram(s_norm, bins=np.linspace(0, 3.2, 33), density=True)
    mid = (edges[:-1] + edges[1:]) / 2
    ax[1].bar(mid, hist, width=(edges[1] - edges[0]) * .9, color="#8fb8d8",
              label="零点间距分布")
    ss = np.linspace(0.01, 3.2, 300)
    ax[1].plot(ss, [nt.GUE.spacing_density(x) for x in ss], color="#e8604a", lw=2.2,
               label="GUE（随机矩阵）预测")
    ax[1].set_xlabel("归一化间距 s")
    ax[1].set_ylabel("概率密度")
    ax[1].set_title("间距像随机矩阵的能级——这是最反常的线索", fontsize=12)
    ax[1].legend(frameon=False, fontsize=9)
    ax[1].grid(alpha=.2)

    fig.tight_layout()
    fig.savefig(FIGS / "q2_zeros.png")

    out = {"n_zeros": len(g), "first": round(g[0], 6), "last": round(g[-1], 3),
           "max_re_dev": max(re_dev), "count_vs_rm": [
               {"T": round(t, 1), "actual": int(np.sum(g <= t)), "predicted": round(n_rm(t), 2)}
               # ★ 只统计 "全部零点都已算出" 的范围（T < 最后一个零点）
               for t in (100, 300, 500, 900)],
           "spacing_mean": round(float(s_norm.mean()), 4),
           "note": f"只验证了前 {len(g)} 个；文献称已验到 10^13，本文未复现"}
    (RES / "q2_zeros.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                       encoding="utf-8")

    print(f"零点: 第 1 个 {g[0]:.6f}, 第 {len(g)} 个 {g[-1]:.3f}")
    print(f"间距均值 {s_norm.mean():.4f}（理论 1.0）")
    for r in out["count_vs_rm"]:
        print(f"  T={r['T']}: 实际 {r['actual']} 个，公式预测 {r['predicted']}")
    print(f"[图] {FIGS/'q2_zeros.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
