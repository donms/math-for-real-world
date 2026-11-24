import math, json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams
rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei"]; rcParams["axes.unicode_minus"]=False
EP=Path(__file__).resolve().parents[1]; FIGS=EP/"results"/"figs"; FIGS.mkdir(parents=True,exist_ok=True)
x=1e6
ms=np.logspace(1,6,400)
y=x/ms+ms
fig,ax=plt.subplots(figsize=(8.6,4.4),dpi=160)
ax.plot(ms,y,color="#569cd6",lw=2.4,label="两个误差之和 x/m + m")
ax.axvline(math.sqrt(x),color="#e8604a",ls="--",lw=1.6,label=f"平衡点 m=√x={math.sqrt(x):.0f}")
ax.axhline(2*math.sqrt(x),color="#7fb069",ls=":",lw=1.4,label=f"最小值 2√x={2*math.sqrt(x):.0f}")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("重复次数 m"); ax.set_ylabel("误差量级")
ax.set_title("指数 1/2 是「平衡」出来的，不是算出来的", fontsize=12)
ax.legend(frameon=False,fontsize=9); ax.grid(alpha=.25,which="both")
fig.tight_layout(); fig.savefig(FIGS/"q4_balance.png")
(EP/"results"/"q4_balance.json").write_text(json.dumps({"x":x,"argmin":math.sqrt(x),"min":2*math.sqrt(x)},ensure_ascii=False,indent=2),encoding="utf-8")
print("已画平衡图")
