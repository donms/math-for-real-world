"""Q3：一条线如何决定素数 —— 用零点重建 ψ(x)。

显式公式：
    ψ(x) = x − Σ_ρ x^ρ/ρ − log2π − ½log(1−x⁻²)
每个零点是一根"频率"，黎曼猜想说所有频率都在同一条垂线上。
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
    N = 20_000
    psi = nt.chebyshev_psi(N)
    g = json.loads((RES / "zeros_cache.json").read_text(encoding="utf-8"))
    gammas = g[:400]

    # 各 k 的重建误差（在若干 x 上）
    xs_test = [100, 1000, 10_000, 20_000]
    table = []
    for k in (1, 10, 50, 100, 200, 400):
        row = {"k": k}
        for x in xs_test:
            approx = nt.psi_explicit(x, gammas, k)
            row[str(x)] = round(approx, 2)
            row[f"err_{x}"] = round(approx - float(psi[x]), 2)
        table.append(row)

    # 连续曲线：x 从 50 到 400（sawtooth 看得清）
    xr = np.arange(50, 400)
    truth = psi[50:400]
    curves = {}
    for k in (1, 5, 20, 100):
        curves[k] = [nt.psi_explicit(float(x), gammas, k) for x in xr]

    # --- 图 ---
    fig, ax = plt.subplots(1, 2, figsize=(13.2, 4.8), dpi=160)

    # ★ 画残差 ψ(x)−x：结构在振荡里，不在主项里
    ax[0].step(xr, truth - xr, where="mid", color="#333", lw=2.4, label="真实 ψ(x) − x")
    colors = {1: "#e8604a", 5: "#d4a017", 20: "#7fb069", 100: "#569cd6"}
    for k, ys in curves.items():
        ax[0].plot(xr, np.array(ys) - xr, color=colors[k], lw=1.5, alpha=.95,
                   label=f"{k} 个零点重建")
    ax[0].axhline(0, color="#888", lw=.8)
    ax[0].set_xlabel("x")
    ax[0].set_ylabel("ψ(x) − x")
    ax[0].set_title("重建的是「偏差」：零点决定这些振荡", fontsize=12)
    ax[0].legend(frameon=False, fontsize=9, loc="upper left")
    ax[0].grid(alpha=.25)

    ks = [r["k"] for r in table]
    for x, c in ((100, "#e8604a"), (1000, "#d4a017"), (10_000, "#569cd6")):
        ax[1].loglog(ks, [abs(r[f"err_{x}"]) + 1e-12 for r in table], "o-",
                     color=c, label=f"x = {x}")
    ax[1].set_xlabel("用到的零点个数 k")
    ax[1].set_ylabel("|重建值 − 真值|")
    ax[1].set_title("误差随零点数下降；但收敛是振荡的", fontsize=12)
    ax[1].legend(frameon=False, fontsize=9)
    ax[1].grid(alpha=.25, which="both")

    fig.tight_layout()
    fig.savefig(FIGS / "q3_explicit.png")

    out = {"n_zeros_used_max": len(gammas), "table": table,
           "note": "显式公式为条件收敛，误差随 k 振荡下降"}
    (RES / "q3_explicit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                          encoding="utf-8")

    print("[重建] x 与误差：")
    for r in table:
        errs = "  ".join(f"x={x}: {r[f'err_{x}']:+.2f}" for x in xs_test)
        print(f"  k={r['k']:>3d}  {errs}")
    print(f"[图] {FIGS/'q3_explicit.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
