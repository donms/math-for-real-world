import json, math
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import rcParams
rcParams["font.sans-serif"]=["Microsoft YaHei","SimHei"]; rcParams["axes.unicode_minus"]=False
EP=Path(__file__).resolve().parents[1]; RES=EP/"results"; FIGS=RES/"figs"; FIGS.mkdir(parents=True,exist_ok=True)

pages=250_000; lines=17_000_000; files=175_187
lines_per_page = lines/pages
read_h = pages/10                 # 10 页/小时
read_d = read_h/8                 # 8 小时/天
read_y = read_d/250               # 250 工作日/年
books = pages/300

print(f"规模：{pages:,} 页 / {lines:,} 行 / {files:,} 个文件")
print(f"每页约 {lines_per_page:.0f} 行代码")
print(f"通读：10 页/小时 → {read_h:,.0f} 小时 → 8h/天 {read_d:,.0f} 天 → {read_y:.1f} 年")
print(f"折合 300 页的数学书约 {books:.0f} 本")

# 验证成本（对数）
items = [("内核检查\n(nanoda, 80 线程)", 27.7/60, "#7fb069"),
         ("另一内核\n(con-leche, 64 线程)", 3.25/60, "#8fb8d8"),
         ("顶尖期刊\n同行评议", 2*365*24, "#d4a017"),
         ("人类通读\n(10 页/小时, 8h/天)", read_h, "#e8604a")]
fig, ax = plt.subplots(figsize=(9.2, 4.6), dpi=160)
ys = np.arange(len(items))
ax.barh(ys, [v for _,v,_ in items], color=[c for _,_,c in items], height=.55)
ax.set_yticks(ys); ax.set_yticklabels([n for n,_,_ in items])
ax.set_xscale("log"); ax.set_xlabel("耗时（小时，对数）")
ax.set_title("验证一份证明要多久：机器几分钟，人类几年", fontsize=12)
for i,(n,v,c) in enumerate(items):
    if "人类通读" in n:
        lab = f"{read_y:.1f} 年（8 小时/天）"
    elif v < 1:
        lab = f"{v*60:.0f} 分钟"
    elif v > 8760:
        lab = f"{v/24/365:.1f} 年"
    else:
        lab = f"{v/24:.0f} 天"
    ax.text(v*1.25, i, lab, va="center", fontsize=10, color=c)
ax.grid(alpha=.25, axis="x", which="both")
fig.tight_layout(); fig.savefig(FIGS/"q5_verify_cost.png")

out={"pages":pages,"lines":lines,"files":files,"lines_per_page":round(lines_per_page,1),
     "read_hours":round(read_h),"read_years":round(read_y,1),"book_equiv":round(books),
     "kernel_min":27.7,"kernel2_min":3.25,"axioms":3}
(RES/"q5_scale.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print("[图]", FIGS/"q5_verify_cost.png")
