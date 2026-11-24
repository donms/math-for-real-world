"""Q1：167 年卡在哪 —— 把"卡住"量化。

核心对照：
  实测 |ψ(x)-x| ~ x^0.497   （数据早就像 RH 了）
  RH 要求   指数 ≤ 1/2
  初等方法能证明的   指数 = 1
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


def main() -> int:
    N = 2_000_000
    psi = nt.chebyshev_psi(N)
    xs = np.arange(100, N + 1)
    err = np.abs(psi[100:] - xs)

    # 实测指数
    a, b = np.polyfit(np.log(xs), np.log(np.maximum(err, 1e-12)), 1)

    # 抽样点
    pts = {}
    for x in (10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6, 2 * 10 ** 6):
        pts[f"{x}"] = {"abs_err": round(float(err[x - 100]), 2),
                       "over_sqrt": round(float(err[x - 100]) / math.sqrt(x), 3)}

    # 零点自由区
    zf = {}
    for e in (3, 6, 9, 12):
        t = 10 ** e
        bd = nt.zero_free_bound(t)
        zf[f"1e{e}"] = {"bound": round(bd, 4), "gap_to_half": round(bd - 0.5, 4)}

    # --- 图 ---
    fig, ax = plt.subplots(1, 2, figsize=(13.2, 4.8), dpi=160)

    # ★ 对数分箱取上包络：单点振荡太密，看不出趋势
    edges = np.logspace(2, math.log10(N), 60)
    centers, env = [], []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (xs >= lo) & (xs < hi)
        if m.any():
            centers.append(math.sqrt(lo * hi))
            env.append(err[m].max())
    centers, env = np.array(centers), np.array(env)
    ax[0].loglog(centers, env, "o-", color="#569cd6", ms=3.5, lw=1.4,
                 label="实测包络（每档取最大）")
    ea, _ = np.polyfit(np.log(centers), np.log(env), 1)
    ax[0].set_title(f"上包络斜率 {ea:.3f}：数据早就在说 RH 是对的", fontsize=12)
    xg = np.logspace(2, math.log10(N), 100)
    ax[0].loglog(xg, xg, color="#888", ls="--", lw=1.2, label="斜率 1（初等上界）")
    ax[0].loglog(xg, np.sqrt(xg), color="#e8604a", ls="--", lw=1.4,
                 label="斜率 1/2（RH 要求）")
    ax[0].set_xlabel("x")
    ax[0].set_ylabel("|ψ(x) − x|")
    ax[0].legend(frameon=False, fontsize=9, loc="upper left")
    ax[0].grid(alpha=.25, which="both")

    ts = np.logspace(2, 14, 300)
    ax[1].plot(ts, [nt.zero_free_bound(t) for t in ts], color="#e8604a", lw=2.4,
               label="零点自由区下界 σ > 1 − 1/log t")
    ax[1].axhline(0.5, color="#333", ls="--", lw=1.4, label="临界线 Re = 1/2")
    ax[1].set_xscale("log")
    ax[1].set_xlabel("虚部 t")
    ax[1].set_ylabel("零点不能出现的区域边界")
    ax[1].set_title("t 越大，这条线越贴近 1，离 1/2 越远", fontsize=12)
    ax[1].legend(frameon=False, fontsize=9)
    ax[1].grid(alpha=.25, which="both")
    ax[1].set_ylim(0.45, 1.02)

    fig.tight_layout()
    fig.savefig(FIGS / "q1_ceiling.png")

    out = {"psi_samples": N, "fitted_exponent": round(float(a), 4), "envelope_exponent": round(float(ea), 4),
           "rh_exponent": 0.5, "elementary_exponent": 1.0,
           "samples": pts, "zero_free": zf}
    (RES / "q1_ceiling.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                         encoding="utf-8")

    print(f"[实测] 单点拟合 x^{a:.3f}；上包络拟合 x^{ea:.3f}（RH 要求 ≤0.5，初等上界 =1）")
    for k, v in pts.items():
        print(f"   x={k:>9}: |ψ-x|={v['abs_err']:>9}  /√x={v['over_sqrt']}")
    print("[零点自由区] " + "  ".join(f"t={k}:σ>{v['bound']}" for k, v in zf.items()))
    print(f"[图] {FIGS/'q1_ceiling.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
