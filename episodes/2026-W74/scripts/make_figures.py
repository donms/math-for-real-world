"""Regenerate the three paper figures from results/summary.json."""
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
import json
import math
import os

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figs"
FIG.mkdir(parents=True, exist_ok=True)
navy, teal, orange, red, blue, gold = "#17324d", "#007771", "#c65d24", "#9f3a35", "#286aa6", "#e7a23d"
muted, line, paper_bg = "#536b80", "#d2dfe8", "#f2f7fa"
SUMMARY = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=64)
def font(size, bold=True):
    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    names = (["msyhbd.ttc", "msyh.ttc", "simhei.ttf"] if bold
             else ["msyh.ttc", "simhei.ttf"])
    for p in [win / n for n in names] + [
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/System/Library/Fonts/PingFang.ttc"),
    ]:
        if p.exists():
            return ImageFont.truetype(str(p), int(size))
    raise FileNotFoundError("需要微软雅黑/黑体或 Noto Sans CJK 字体来重画图表")


def light_label(d, x, y, s, size=30, col=navy, width=1000, bold=True, anchor="mm"):
    while size > 12 and font(size, bold).getlength(s) > width:
        size -= 1
    d.text((int(x), int(y)), s, fill=col, font=font(size, bold), anchor=anchor)


def make_gap_figure():
    W, H = 1500, 640
    im = Image.new("RGB", (W, H), paper_bg)
    d = ImageDraw.Draw(im)
    left, right, top, bottom = 140, 1190, 90, 470
    xmin, xmax, ymin, ymax = .75, 1.35, -15, 12

    def xp(k): return left + (k - xmin) / (xmax - xmin) * (right - left)
    def yp(v): return bottom - (v - ymin) / (ymax - ymin) * (bottom - top)

    # shaded k<1 region
    d.rectangle((xp(xmin), top, xp(1.0), bottom), fill="#e8f0f5")
    for v in (-10, -5, 0, 5, 10):
        y = yp(v)
        d.line((left, y, right, y), fill=line, width=2)
        light_label(d, left - 22, y, f"{v}%", 27, muted, 80, False, "rm")
    for k, s in ((.8, "0.8"), (1.0, "1.0"), (1.2, "1.2")):
        d.line((xp(k), bottom, xp(k), bottom + 9), fill=muted, width=2)
        light_label(d, xp(k), bottom + 34, s, 27, muted, 100, False)
    light_label(d, right, bottom + 34, "k = P / w", 27, muted, 170, False, "rm")
    d.line((xp(1.0), top, xp(1.0), bottom), fill="#73889a", width=3)
    for t, col in ((.05, orange), (.25, teal), (.40, red)):
        pts = [(xp(k), yp(100 * t * (1 - 1 / k))) for k in [xmin + i * .001 for i in range(601)]]
        d.line(pts, fill=col, width=6)
    gx, gy = xp(1.1), yp(100 * .05 * (1 - 1 / 1.1))
    d.ellipse((gx - 12, gy - 12, gx + 12, gy + 12), fill=orange, outline="white", width=3)
    d.rounded_rectangle((168, 108, 732, 185), radius=16, fill="#fff7ec", outline="#ecccaa", width=2)
    d.line((720, 185, gx - 4, gy - 10), fill=orange, width=3)
    ref = SUMMARY["fixed_price"]
    light_label(d, 190, 131, f"参考例：{SUMMARY['assumptions']['w']:.0f} 万 → {SUMMARY['assumptions']['p']:.0f} 万", 29, navy, 500, True, "lm")
    light_label(d, 190, 166, f"税额差 {ref['gap']*10000:.0f} 元 = 售价的 {ref['gap_over_price']*100:.2f}%", 27, orange, 520, True, "lm")
    # compact legend in the empty lower-right area
    for i, (t, col) in enumerate(((0.40, red), (0.25, teal), (0.05, orange))):
        ly = 380 + i * 34
        d.line((1000, ly, 1060, ly), fill=col, width=6)
        light_label(d, 1074, ly, f"税率 {int(t*100)}%", 27, col, 180, True, "lm")
    im.save(FIG / "taxgap.png")


# ---------------------------------------------------------------------------
# Figure 2: three market structures, illustrative parameters
# ---------------------------------------------------------------------------
def make_market_figure():
    W, H = 1500, 640
    im = Image.new("RGB", (W, H), paper_bg)
    d = ImageDraw.Draw(im)
    labels = ["两边都竞争", "厂家垄断\n门店竞争", "两边都定价\n连续垄断"]
    keys = ("competitive", "manufacturer_monopoly", "successive_monopoly")
    vals = [SUMMARY["market_deltas_yuan"][k] for k in keys]
    mult = ["×1", "×1/2", "×1/4"]
    cols = [teal, gold, orange]
    left, right = 360, 1040
    ys = [170, 318, 466]
    for i, (lab, v, mu, c, y) in enumerate(zip(labels, vals, mult, cols, ys)):
        if "\n" in lab:
            a, b = lab.split("\n")
            light_label(d, 300, y - 17, a, 31, navy, 280, True, "rm")
            light_label(d, 300, y + 24, b, 31, navy, 280, True, "rm")
        else:
            light_label(d, 300, y, lab, 32, navy, 280, True, "rm")
        d.rounded_rectangle((left, y - 24, right, y + 24), radius=20, fill="#dce9f0")
        xe = left + (right - left) * v / max(vals)
        d.rounded_rectangle((left, y - 24, xe, y + 24), radius=20, fill=c)
        light_label(d, xe + 18, y - 3, f"{v:,.0f} 元", 36, c, 200, True, "lm")
        light_label(d, 1400, y, mu, 36, c, 110, True, "rm")
    d.line((left, 522, left + (right - left), 522), fill=line, width=2)
    light_label(d, 70, 570, "示意参数：t=5%，c=19，m=2，a=30。金额为每辆零售价变化（不含增值税），不是预测。", 26, muted, 1300, False, "lm")
    im.save(FIG / "market.png")


# ---------------------------------------------------------------------------
# Figure 3: official passenger-car rates, fully competitive scenario m=2
# ---------------------------------------------------------------------------
def make_rates_figure():
    W, H = 1500, 640
    im = Image.new("RGB", (W, H), paper_bg)
    d = ImageDraw.Draw(im)
    rates = ["1%", "3%", "5%", "9%", "12%", "25%", "40%"]
    ref_rows = SUMMARY["reference_rates_m2"]
    vals = [r[7] for r in ref_rows]
    left, right, top, bottom = 150, 1230, 95, 480
    maxy = 4.5

    def yp(v): return bottom - v / maxy * (bottom - top)
    for v in range(5):
        y = yp(v)
        d.line((left, y, right, y), fill=line, width=2)
        light_label(d, left - 22, y, f"{v}%", 27, muted, 80, False, "rm")
    n = len(vals); bw = (right - left) / n
    for i, (lab, v) in enumerate(zip(rates, vals)):
        x = left + bw * (i + .2); x2 = x + bw * .6
        c = orange if lab == "5%" else gold if lab == "40%" else teal
        d.rounded_rectangle((x, yp(v), x2, bottom), radius=10, fill=c)
        light_label(d, (x + x2) / 2, yp(v) - 25, f"{v:.2f}%", 25, c, 140, True)
        light_label(d, (x + x2) / 2, bottom + 34, lab, 30, navy if lab not in ("5%", "40%") else c, 100, True)
    light_label(d, 40, 577, "独立敏感性情景：完全竞争，c=19，m=2，a=100（保证正销量）。纵轴为涨幅，不是实测。", 26, muted, 1410, False, "lm")
    im.save(FIG / "rates.png")


if __name__ == "__main__":
    make_gap_figure()
    make_market_figure()
    make_rates_figure()
    print("figures:", ", ".join(p.name for p in sorted(FIG.glob("*.png"))))
