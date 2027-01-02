"""Original figures, covers and six-page research note for the ticket episode."""
from __future__ import annotations

import json
import math
import os
import random
import re
from datetime import date, datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
FIG, MEDIA, OUT = ROOT / "figures", ROOT / "media", ROOT / "output" / "pdf"
for p in (FIG, MEDIA, OUT, ROOT / "tmp" / "pdfs"):
    p.mkdir(parents=True, exist_ok=True)

R = json.loads((ROOT / "data" / "model_results.json").read_text(encoding="utf-8"))
Q1, Q2, Q3 = R["q1_time"], R["q2_promise"], R["q3_interval"]

INK = "#f4fbff"
MU = "#9eb3c8"
CYAN = "#62e6ff"
AMBER = "#ffc857"
CORAL = "#ff7b72"
GREEN = "#75efbd"
BLUE = "#7cb8ff"
SLATE = "#6f9bb8"
BG_DARK = "#061623"
PANEL = "#0d2538"
GRID = "#1b3b52"

POLICY_COLOR = {
    "fcfs": BLUE,
    "long_first": AMBER,
    "max_passengers": GREEN,
    "max_seat_segments": CORAL,
}
POLICY_LABEL = {
    "fcfs": "先到先得",
    "long_first": "严格长途优先",
    "max_passengers": "最大乘客数",
    "max_seat_segments": "最大座段数",
}
MODE_LABEL = {
    "uniform": "均匀 OD",
    "long_lean": "长途偏多",
    "short_lean": "短途偏多",
    "bimodal": "长短双峰",
}
MODE_ORDER = ["uniform", "long_lean", "short_lean", "bimodal"]
POLICY_ORDER = ["fcfs", "long_first", "max_passengers", "max_seat_segments"]

plt.rcParams.update(
    {
        "font.family": "Microsoft YaHei",
        "axes.unicode_minus": False,
        "figure.facecolor": BG_DARK,
        "axes.facecolor": BG_DARK,
        "savefig.facecolor": BG_DARK,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": MU,
        "ytick.color": MU,
        "axes.edgecolor": "#3a5871",
        "grid.color": "#16364d",
        "grid.alpha": 0.65,
        "axes.titleweight": "bold",
    }
)


def dark_axes(ax, title: str = "") -> None:
    ax.grid(True, which="major", axis="both")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if title:
        ax.set_title(title, loc="left", fontsize=17, color=INK, pad=10)


def iso(s: str) -> date:
    return date.fromisoformat(s)


def barh_dates(ax, y: float, start: date, end: date, color: str, height: float = 0.34, **kw) -> None:
    left = mdates.date2num(start)
    right = mdates.date2num(end) + 1
    ax.barh(y, right - left, left=left, height=height, color=color, **kw)


def style_date_axis(ax) -> None:
    ax.xaxis.set_major_locator(mdates.DayLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d"))
    ax.xaxis.set_minor_locator(mdates.DayLocator(interval=1))


# --------------------------------------------------------------------------
# Figure 1 - time ledger
# --------------------------------------------------------------------------
def fig_time_ledger() -> None:
    cases = {c["case"]: c for c in Q1["cases"]}
    normal, trans = cases["常态示例"], cases["过渡期示例"]
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(15.2, 8.0), gridspec_kw={"hspace": 0.58}
    )
    fig.subplots_adjust(left=0.15, right=0.975, top=0.84, bottom=0.075)
    fig.text(
        0.055,
        0.935,
        "提前30天，提前的是申报窗口，不是拿票时间",
        fontsize=21,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.055,
        0.892,
        "上：常态示例，乘车日 D=2027-02-06；下：春运首日 D=2027-01-22。按公开规则推算，实际页面以12306公告为准。",
        fontsize=10.6,
        color=MU,
    )

    rows = [3, 2, 1, 0.45]
    row_labels = ["预约填报", "预约兑现", "预约票5%退票费", "普通票开售"]

    ax1.set_xlim(iso("2027-01-06"), iso("2027-01-30"))
    ax1.set_ylim(0, 3.85)
    ax1.set_yticks(rows, row_labels)
    style_date_axis(ax1)
    dark_axes(ax1, "D=2027-02-06（周六）：填报14天，兑现5天，重叠4天")
    barh_dates(ax1, 3, iso(normal["submit_start"]), iso(normal["submit_end"]), CYAN)
    barh_dates(ax1, 2, iso(normal["fulfil_start"]), iso(normal["fulfil_end"]), AMBER)
    barh_dates(ax1, 1, iso(normal["refund_5pct_window_start"]), iso(normal["refund_5pct_window_end"]), CORAL, alpha=0.9)
    barh_dates(
        ax1,
        3,
        iso(normal["overlap_start"]),
        iso(normal["overlap_end"]),
        "none",
        edgecolor=GREEN,
        linewidth=1.5,
        hatch="///",
    )
    barh_dates(ax1, 0.45, iso(normal["normal_presale_open"]), iso(normal["normal_presale_open"]), GREEN, height=0.55)
    ax1.text(
        mdates.date2num(iso("2027-01-12")),
        3.0,
        "1/7—1/20 · D-30至D-17",
        ha="center",
        va="center",
        color=BG_DARK,
        fontsize=9.4,
        weight="bold",
    )
    ax1.text(
        mdates.date2num(iso("2027-01-18")),
        2.0,
        "D-20至D-16",
        ha="center",
        va="center",
        color="#15202c",
        fontsize=9.0,
        weight="bold",
    )
    ax1.text(
        mdates.date2num(iso("2027-01-24")),
        1.0,
        "D-20至D-8（1/17—1/29）",
        ha="center",
        va="center",
        color=BG_DARK,
        fontsize=9.1,
        weight="bold",
    )
    ax1.text(
        mdates.date2num(iso("2027-01-22")) - 0.35,
        0.45,
        "1/23 开售 · D-14\n（15天含当日）",
        ha="right",
        va="center",
        color=GREEN,
        fontsize=9.0,
        weight="bold",
    )
    ax1.annotate(
        "",
        xy=(mdates.date2num(iso(normal["fulfil_start"])), 3.62),
        xytext=(mdates.date2num(iso(normal["submit_start"])), 3.62),
        arrowprops=dict(arrowstyle="<->", color=INK, lw=1.25),
    )
    ax1.text(
        mdates.date2num(iso("2027-01-12")),
        3.72,
        "申报起点到首轮兑现：10天",
        ha="center",
        va="bottom",
        fontsize=9.3,
        color=INK,
    )
    ax1.text(
        mdates.date2num(iso("2027-01-18")),
        3.34,
        "绿色斜纹=重叠4天",
        ha="center",
        va="bottom",
        fontsize=8.6,
        color=GREEN,
    )

    ax2.set_xlim(iso("2026-12-21"), iso("2027-01-15"))
    ax2.set_ylim(0, 3.85)
    ax2.set_yticks(rows, row_labels)
    style_date_axis(ax2)
    dark_axes(ax2, "D=2027-01-22（周五）：名义D-30在服务开始前，过渡期首日就能申报")
    ax2.axvspan(iso("2026-12-21"), iso("2027-01-01"), color="#31485c", alpha=0.28)
    ax2.axvline(iso("2026-12-23"), color=CORAL, ls=":", lw=1.6)
    ax2.text(
        mdates.date2num(iso("2026-12-23")),
        3.34,
        "名义D-30\n12/23（未开始）",
        ha="center",
        va="bottom",
        fontsize=8.4,
        color=CORAL,
        weight="bold",
    )
    ax2.axvline(iso("2027-01-05"), color=SLATE, ls="--", lw=1.1)
    ax2.text(
        mdates.date2num(iso("2027-01-05")),
        2.62,
        "名义D-17\n1/5",
        ha="right",
        va="top",
        fontsize=8.2,
        color=SLATE,
    )
    barh_dates(ax2, 3, iso(trans["submit_start"]), iso(trans["submit_end"]), CYAN)
    barh_dates(ax2, 2, iso(trans["fulfil_start"]), iso(trans["fulfil_end"]), AMBER)
    barh_dates(ax2, 1, iso(trans["refund_5pct_window_start"]), iso(trans["refund_5pct_window_end"]), CORAL, alpha=0.9)
    barh_dates(
        ax2,
        3,
        iso(trans["overlap_start"]),
        iso(trans["overlap_end"]),
        "none",
        edgecolor=GREEN,
        linewidth=1.5,
        hatch="///",
    )
    barh_dates(ax2, 0.45, iso(trans["normal_presale_open"]), iso(trans["normal_presale_open"]), GREEN, height=0.55)
    ax2.text(
        mdates.date2num(iso("2027-01-03")) + 0.15,
        3.0,
        "实报6天\n1/1—1/6",
        ha="center",
        va="center",
        color=BG_DARK,
        fontsize=8.7,
        weight="bold",
    )
    ax2.text(
        mdates.date2num(iso("2027-01-04")) + 0.1,
        2.0,
        "D-20至D-16",
        ha="center",
        va="center",
        color="#15202c",
        fontsize=8.5,
        weight="bold",
    )
    ax2.text(
        mdates.date2num(iso("2027-01-07")) + 0.3,
        1.0,
        "D-20至D-8（1/2—1/14）",
        ha="center",
        va="center",
        color=BG_DARK,
        fontsize=8.8,
        weight="bold",
    )
    ax2.text(
        mdates.date2num(iso("2027-01-07")) - 0.3,
        0.45,
        "1/8 开售\nD-14",
        ha="right",
        va="center",
        color=GREEN,
        fontsize=9.0,
        weight="bold",
    )
    ax2.annotate(
        "",
        xy=(mdates.date2num(iso(trans["fulfil_start"])), 3.62),
        xytext=(mdates.date2num(iso(trans["submit_start"])), 3.62),
        arrowprops=dict(arrowstyle="<->", color=INK, lw=1.25),
    )
    ax2.text(
        mdates.date2num(iso("2027-01-02")) + 0.2,
        3.55,
        "首轮兑现只比申报晚1天",
        ha="left",
        va="bottom",
        fontsize=8.8,
        color=INK,
    )

    fig.savefig(FIG / "time_ledger.png", dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------
# Figure 2 - capacity and commitment
# --------------------------------------------------------------------------
def fig_capacity_ledger() -> None:
    fig = plt.figure(figsize=(15.2, 6.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.12, 1.0], wspace=0.25)
    fig.subplots_adjust(left=0.145, right=0.985, top=0.80, bottom=0.13)
    fig.text(
        0.055,
        0.935,
        "同样叫排队，先付钱还是后付钱，是两种承诺",
        fontsize=20.5,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.055,
        0.888,
        "左：账户可同时表达的需求槽位上限（预约与候补单位不同，不能直接对比）；右：预约与候补的付款发生时点。上限不是兑现概率。",
        fontsize=10.2,
        color=MU,
    )
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    # (a) account-level slots
    y = [2.0, 1.0, 0.0]
    ax1.barh(2, 9, color=CYAN, height=0.55)
    ax1.barh(2, 6, left=9, color=GREEN, height=0.55)
    ax1.barh(1, 60, color=AMBER, height=0.55)
    ax1.barh(0, 360, color=CORAL, height=0.55)
    ax1.set_yticks(y, ["预约\n15个偏好项", "候补新规\n60个组合", "候补旧规\n360个组合"])
    ax1.set_xlim(0, 450)
    ax1.set_ylim(-0.55, 2.75)
    ax1.set_xlabel("每账户可同时容纳的槽位（个）")
    dark_axes(ax1, "账户上限：旧候补的360，变成60")
    ax1.text(9 + 6 + 8, 2.0, "9个精确 + 6个模糊", va="center", color=INK, fontsize=9.5)
    ax1.text(68, 1.0, "6单 × 10", va="center", color=AMBER, fontsize=10.5, weight="bold")
    ax1.text(368, 0.0, "6单 × 60", va="center", color=CORAL, fontsize=10.5, weight="bold")
    ax1.annotate(
        "−300个（−83.33%）",
        xy=(60, 0.72),
        xytext=(168, 0.55),
        color=INK,
        fontsize=11.2,
        weight="bold",
        arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.1),
    )
    ax1.text(
        4,
        2.53,
        "槽位不是兑现概率；预约偏好项与候补“车次+日期”组合不是同一种单位。",
        fontsize=8.6,
        color=MU,
        va="bottom",
    )

    # (b) payment sequence
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1)
    ax2.axis("off")
    ax2.text(0.0, 0.96, "预约：兑现后才付款", fontsize=13.2, weight="bold", color=CYAN)
    ax2.text(0.0, 0.52, "候补：提交时就预付", fontsize=13.2, weight="bold", color=AMBER)
    box_style = dict(boxstyle="round,pad=0.35,rounding_size=0.12", linewidth=1.25)

    def box(x, y, w, h, text, edge, fill="#112b3d", size=9.0):
        ax2.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.018,rounding_size=0.02",
                facecolor=fill,
                edgecolor=edge,
                linewidth=1.25,
            )
        )
        ax2.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK)

    def arrow(x1, y1, x2, y2, color=MU):
        ax2.add_patch(
            FancyArrowPatch(
                (x1, y1),
                (x2, y2),
                arrowstyle="-|>",
                mutation_scale=13,
                linewidth=1.2,
                color=color,
            )
        )

    # reservation steps
    box(0.00, 0.76, 0.20, 0.15, "报需求\nD-30—D-17", CYAN)
    box(0.26, 0.76, 0.20, 0.15, "系统兑现\nD-20—D-16", AMBER)
    box(0.52, 0.76, 0.20, 0.15, "当日23:00前\n完成支付", GREEN)
    box(0.78, 0.76, 0.20, 0.15, "得票；逾期\n自动取消", CORAL)
    for a, b in [(0.20, 0.26), (0.46, 0.52), (0.72, 0.78)]:
        arrow(a + 0.005, 0.835, b - 0.005, 0.835)
    # waitlist steps
    box(0.00, 0.31, 0.20, 0.15, "报需求\n任意3个日期", CYAN)
    box(0.26, 0.31, 0.20, 0.15, "先预付\n本单最高票款", AMBER)
    box(0.52, 0.31, 0.20, 0.15, "生效时间顺序\n先到先得", GREEN)
    box(0.78, 0.31, 0.20, 0.15, "未兑现\n原额退回", CORAL)
    for a, b in [(0.20, 0.26), (0.46, 0.52), (0.72, 0.78)]:
        arrow(a + 0.005, 0.385, b - 0.005, 0.385)
    ax2.text(
        0.0,
        0.08,
        "候补关联组最多6单：组内任一成功，其余自动取消。\n候补夜间默认不兑现（23:00—次日05:00）；可主动开启。",
        fontsize=9.2,
        color=MU,
        va="top",
    )
    fig.savefig(FIG / "capacity_ledger.png", dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------
# Figure 3 - Q3 trade-off
# --------------------------------------------------------------------------
def q3_summary_by(mode: str, capacity: int) -> dict:
    return {
        s["policy"]: s
        for s in Q3["summary"]
        if s["mode"] == mode and s["capacity"] == capacity
    }


def fig_q3_tradeoff() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(15.2, 8.2))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.79, bottom=0.095, hspace=0.33, wspace=0.19)
    fig.text(
        0.055,
        0.94,
        "规则一换，“多服务人”和“多服务长途”就分岔了",
        fontsize=21,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.055,
        0.897,
        "每点=20个随机需求情景的均值；误差线为95%区间；容量100座/区段。横轴总乘客，纵轴跨≥3段的长途乘客。示意模型，不是12306实际结果。",
        fontsize=10.3,
        color=MU,
    )
    handles = []
    for pol in POLICY_ORDER:
        h = plt.Line2D([0], [0], marker="o", color=POLICY_COLOR[pol], lw=1.5, ms=7, label=POLICY_LABEL[pol])
        handles.append(h)
    fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.878),
        ncol=4,
        frameon=False,
        fontsize=10.3,
    )
    markers = {"fcfs": "o", "long_first": "s", "max_passengers": "^", "max_seat_segments": "D"}
    label_offsets = {
        "fcfs": (6, -11, "left", "top"),
        "long_first": (6, 7, "left", "bottom"),
        "max_passengers": (7, -13, "left", "top"),
        "max_seat_segments": (-8, 9, "right", "bottom"),
    }
    for ax, mode in zip(axes.ravel(), MODE_ORDER):
        data = q3_summary_by(mode, 100)
        for pol in POLICY_ORDER:
            s = data[pol]["metrics"]
            x, y = s["passengers"]["mean"], s["long_pax"]["mean"]
            xerr = (s["passengers"]["ci95"][1] - s["passengers"]["ci95"][0]) / 2
            yerr = (s["long_pax"]["ci95"][1] - s["long_pax"]["ci95"][0]) / 2
            ax.errorbar(
                x,
                y,
                xerr=xerr,
                yerr=yerr,
                fmt=markers[pol],
                ms=8.5,
                color=POLICY_COLOR[pol],
                ecolor=POLICY_COLOR[pol],
                elinewidth=1.1,
                capsize=3,
                alpha=0.95,
            )
            ax.annotate(
                POLICY_LABEL[pol],
                (x, y),
                xytext=label_offsets[pol][:2],
                textcoords="offset points",
                fontsize=8.2,
                color=POLICY_COLOR[pol],
                ha=label_offsets[pol][2],
                va=label_offsets[pol][3],
            )
        dark_axes(ax, MODE_LABEL[mode])
        ax.set_xlabel("总乘客数（人）")
        if ax in (axes[0, 0], axes[1, 0]):
            ax.set_ylabel("长途乘客数（≥3段，人）")
        allx = [q3_summary_by(mode, 100)[p]["metrics"]["passengers"]["mean"] for p in POLICY_ORDER]
        ally = [q3_summary_by(mode, 100)[p]["metrics"]["long_pax"]["mean"] for p in POLICY_ORDER]
        ax.set_xlim(min(allx) - 14, max(allx) + 18)
        ax.set_ylim(min(ally) - 9, max(ally) + 10)
    fig.savefig(FIG / "q3_tradeoff.png", dpi=160)
    plt.close(fig)


# --------------------------------------------------------------------------
# Figure 4 - capacity sensitivity
# --------------------------------------------------------------------------
def fig_q3_robustness() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(15.2, 8.0))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.84, bottom=0.17, hspace=0.38, wspace=0.18)
    fig.text(
        0.055,
        0.938,
        "容量降三成，排序不变：长途优先换的是“谁”",
        fontsize=21,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.055,
        0.895,
        "纵轴=已兑现乘客中跨≥3段的比例；每点=20个随机需求情景的均值，误差线为95%区间。容量为每区段座位数。示意模型。",
        fontsize=10.4,
        color=MU,
    )
    handles = []
    for pol in POLICY_ORDER:
        h = plt.Line2D([0], [0], marker="o", color=POLICY_COLOR[pol], lw=2.0, ms=6, label=POLICY_LABEL[pol])
        handles.append(h)
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.018),
        ncol=4,
        frameon=False,
        fontsize=10.3,
    )
    markers = {"fcfs": "o", "long_first": "s", "max_passengers": "^", "max_seat_segments": "D"}
    for ax, mode in zip(axes.ravel(), MODE_ORDER):
        for pol in POLICY_ORDER:
            xs, ys, es = [], [], []
            for cap in (70, 85, 100):
                m = q3_summary_by(mode, cap)[pol]["metrics"]["long_share"]
                xs.append(cap)
                ys.append(m["mean"] * 100)
                es.append((m["ci95"][1] - m["ci95"][0]) / 2 * 100)
            ax.errorbar(
                xs,
                ys,
                yerr=es,
                marker=markers[pol],
                color=POLICY_COLOR[pol],
                lw=2.0,
                ms=7,
                capsize=3,
                elinewidth=1.1,
            )
        dark_axes(ax, MODE_LABEL[mode])
        ax.set_xticks([70, 85, 100], ["70（70%）", "85（85%）", "100（基准）"])
        ax.set_xlim(66, 104)
        ax.set_ylim(0, 100)
        ax.set_xlabel("每区段座位数（相对基准）")
        if ax in (axes[0, 0], axes[1, 0]):
            ax.set_ylabel("长途乘客占比（%）")
    fig.savefig(FIG / "q3_robustness.png", dpi=160)
    plt.close(fig)


def figures() -> None:
    fig_time_ledger()
    fig_capacity_ledger()
    fig_q3_tradeoff()
    fig_q3_robustness()
    print("four original figures written")


# --------------------------------------------------------------------------
# Covers
# --------------------------------------------------------------------------
def font(sz: int, bold: bool = True):
    p = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / ("msyhbd.ttc" if bold else "msyh.ttc")
    return ImageFont.truetype(str(p), int(sz))


def lab(d, x, y, s, size=30, col=INK, bold=True, width=1000, anchor="mm"):
    while size > 9 and font(size, bold).getlength(s) > width:
        size -= 1
    d.text((int(x), int(y)), s, font=font(size, bold), anchor=anchor, fill=col)


def bg(w: int, h: int, seed: int = 1):
    yy, xx = np.mgrid[:h, :w].astype("float32")
    x = xx / w
    y = yy / h
    r = 5 + 7 * y + 8 * x
    g = 14 + 19 * y + 18 * x
    b = 26 + 28 * y + 31 * x
    glow = (
        np.exp(-(((x - 0.78) / 0.34) ** 2 + ((y - 0.24) / 0.40) ** 2)) * 22
        + np.exp(-(((x - 0.10) / 0.30) ** 2 + ((y - 0.80) / 0.36) ** 2)) * 10
    )
    arr = np.stack([r + glow * 1.20, g + glow * 0.86, b + glow * 0.58], axis=2)
    im = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    for gx in range(0, w, 120):
        d.line((gx, 0, gx, h), fill="#0d293d", width=1)
    for gy in range(0, h, 120):
        d.line((0, gy, w, gy), fill="#0d293d", width=1)
    for _ in range(int(w * h / 2600)):
        px, py = rng.randrange(w), rng.randrange(h)
        rr = rng.choice([0, 0, 0, 1, 1, 2])
        c = rng.choice(["#1a3d55", "#285675", "#3f7696", "#6ea1ba"])
        if rr:
            d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=c)
        else:
            d.point((px, py), fill=c)
    return im


def panel(d, box, fill=PANEL, outline="#3a627b", width=2, r=24):
    d.rounded_rectangle(tuple(int(v) for v in box), radius=r, fill=fill, outline=outline, width=width)


def covers() -> None:
    brand = "用 数 学 看 世 界   /   T I C K E T   ×   T I M E"

    # Bilibili 16:9, content inside central 4:3 safe area.
    w, h = 1600, 900
    im = bg(w, h, seed=321)
    d = ImageDraw.Draw(im)
    lab(d, 205, 60, brand, 22, CYAN, True, 850, "lm")
    lab(d, 205, 178, "提前30天", 100, INK, True, 850, "lm")
    lab(d, 205, 302, "12306在解什么题？", 88, CYAN, True, 850, "lm")
    lab(d, 205, 406, "2027春运预约购票：时间、承诺、区间", 40, AMBER, True, 850, "lm")
    lab(d, 205, 478, "申报D-30开始，不等于提前30天拿到票", 28, INK, False, 850, "lm")
    lab(d, 205, 526, "普通票仍是15天预售（含当日），D-14开售", 24, MU, False, 850, "lm")
    panel(d, (1020, 206, 1394, 408), outline=CYAN)
    lab(d, 1044, 248, "预约申报窗口", 20, MU, False, 310, "lm")
    lab(d, 1207, 320, "D-30→D-17", 58, CYAN, True, 320)
    lab(d, 1044, 375, "系统在D-20至D-16兑现", 16, MU, False, 310, "lm")
    panel(d, (1020, 438, 1394, 640), outline=AMBER)
    lab(d, 1044, 480, "候补每单组合上限", 20, MU, False, 310, "lm")
    lab(d, 1207, 552, "60→10", 76, AMBER, True, 320)
    lab(d, 1044, 607, "2027-01-01报道 · 账户上限360→60", 15, MU, False, 315, "lm")
    lab(d, 205, 842, "用 数 学 看 世 界 · 2027 春 运 预 约 购 票", 23, MU, False, 850, "lm")
    im.save(MEDIA / "bilibili-cover.png")

    # Xiaohongshu 3:4.
    w, h = 1080, 1440
    im = bg(w, h, seed=322)
    d = ImageDraw.Draw(im)
    lab(d, w / 2, 70, brand, 23, CYAN, True, w - 80)
    lab(d, w / 2, 180, "提前30天", 104, INK, True, w - 80)
    lab(d, w / 2, 316, "12306在解什么题？", 90, CYAN, True, w - 80)
    lab(d, w / 2, 450, "时间、承诺、区间三本账", 54, AMBER, True, w - 80)
    panel(d, (60, 540, 1020, 795), outline=CYAN)
    lab(d, w / 2, 590, "预约申报窗口", 29, MU, False, w - 190)
    lab(d, w / 2, 690, "D-30 → D-17", 88, CYAN, True, w - 190)
    lab(d, w / 2, 765, "兑现D-20至D-16；最早D-20才有结果", 22, MU, False, w - 160)
    panel(d, (60, 825, 1020, 1080), outline=AMBER)
    lab(d, w / 2, 875, "普通票仍是15天预售（含当日）", 29, MU, False, w - 160)
    lab(d, w / 2, 970, "D-14 开售", 96, AMBER, True, w - 230)
    lab(d, w / 2, 1048, "不是提前30天拿到票", 27, MU, False, w - 190)
    lab(d, w / 2, 1180, "候补每单组合 60→10", 46, INK, True, w - 120)
    lab(d, w / 2, 1255, "账户上限360→60，−83.33%", 40, GREEN, True, w - 120)
    lab(d, w / 2, 1360, "用 数 学 看 世 界 · 2027 春 运 预 约 购 票", 23, MU, False, w - 100)
    im.save(MEDIA / "xhs-cover.png")

    # Douyin 9:16.
    w, h = 1080, 1920
    im = bg(w, h, seed=323)
    d = ImageDraw.Draw(im)
    lab(d, w / 2, 100, brand, 28, CYAN, True, w - 80)
    lab(d, w / 2, 236, "提前30天", 112, INK, True, w - 80)
    lab(d, w / 2, 386, "12306在解什么题？", 98, CYAN, True, w - 80)
    lab(d, w / 2, 540, "时间、承诺、区间三本账", 60, AMBER, True, w - 80)
    panel(d, (60, 650, 1020, 960), outline=CYAN)
    lab(d, w / 2, 712, "预约申报窗口", 34, MU, False, w - 190)
    lab(d, w / 2, 830, "D-30 → D-17", 104, CYAN, True, w - 190)
    lab(d, w / 2, 925, "兑现D-20至D-16；最早D-20才有结果", 25, MU, False, w - 150)
    panel(d, (60, 1000, 1020, 1310), outline=AMBER)
    lab(d, w / 2, 1062, "普通票15天预售（含当日）", 34, MU, False, w - 180)
    lab(d, w / 2, 1180, "D-14 开售", 112, AMBER, True, w - 230)
    lab(d, w / 2, 1275, "不是提前30天拿到票", 28, MU, False, w - 190)
    lab(d, w / 2, 1460, "候补每单组合 60→10", 52, INK, True, w - 120)
    lab(d, w / 2, 1540, "账户上限360→60", 48, GREEN, True, w - 130)
    lab(d, w / 2, 1640, "−83.33%", 82, GREEN, True, w - 210)
    lab(d, w / 2, 1800, "用 数 学 看 世 界 · 2027 春 运 预 约 购 票", 28, MU, False, w - 100)
    im.save(MEDIA / "douyin-cover.png")

    Image.open(MEDIA / "xhs-cover.png").save(MEDIA / "douyin-cover-3x4.png")
    Image.open(MEDIA / "bilibili-cover.png").crop((200, 0, 1400, 900)).save(MEDIA / "douyin-cover-4x3.png")
    print("three covers and derived crops written")


def make_pdf() -> None:
    pdfmetrics.registerFont(TTFont("CN", "C:/Windows/Fonts/msyh.ttc", subfontIndex=0))
    pdfmetrics.registerFont(TTFont("Bold", "C:/Windows/Fonts/msyhbd.ttc", subfontIndex=0))

    out = OUT / "spring-ticket-reservation.pdf"
    doc = canvas.Canvas(str(out), pagesize=(595, 842))
    doc.setTitle("提前30天，12306在解什么题？")
    doc.setAuthor("用数学看世界")

    def text(x, y, s, size=11, col="#172039", face="CN", max_x=570):
        w = pdfmetrics.stringWidth(s, face, size)
        assert x + w <= max_x, (s[:80], x, w, max_x)
        doc.setFillColor(HexColor(col))
        doc.setFont(face, size)
        doc.drawString(x, 842 - y, s)

    def page(i, head, kicker):
        if i > 1:
            doc.showPage()
        text(48, 44, "用数学看世界    /    TICKET × TIME", 10, "#4768a5", "Bold")
        text(460, 44, "2027.01.01", 10, "#5c7183")
        doc.setStrokeColor(HexColor("#c9d9e7"))
        doc.line(48, 785, 547, 785)
        hs = 22
        while pdfmetrics.stringWidth(head, "Bold", hs) > 499:
            hs -= 0.4
        text(48, 110, head, hs, "#111a30", "Bold")
        text(48, 809, kicker, 8.8, "#5c7183")
        text(514, 809, f"0{i} / 06", 9, "#4768a5")

    def sec(y, s):
        text(48, y, s, 13.6, "#3a60a0", "Bold")

    def wrap_lines(s, width, size=10.0, face="CN"):
        tokens = re.findall(r"[A-Za-z0-9]+(?:[._:/+−–^×*@-][A-Za-z0-9²]+)*%?|\s+|.", s)
        lines = []
        buf = ""
        for tok in tokens:
            if buf and pdfmetrics.stringWidth(buf + tok, face, size) > width and tok not in "，。；、）？！：":
                lines.append(buf.rstrip())
                buf = ""
                if tok.isspace():
                    continue
            buf += tok
        if buf:
            lines.append(buf.rstrip())
        return lines

    def para(y, s, size=10.0, gap=15.4, col="#172039", width=499, x=48):
        for line in wrap_lines(s, width, size):
            text(x, y, line, size, col, max_x=x + width + 18)
            y += gap
        return y

    def formula(y, s, size=11.0):
        while pdfmetrics.stringWidth(s, "Bold", size) > 495 and size > 7.5:
            size -= 0.2
        w = pdfmetrics.stringWidth(s, "Bold", size)
        text((595 - w) / 2, y, s, size, "#2e558f", "Bold")
        return y + 20

    def fig(y, name, cap, size=8.7):
        iw, ih = Image.open(FIG / name).size
        h = 499 * ih / iw
        doc.drawImage(str(FIG / name), 48, 842 - y - h, 499, h)
        return para(y + h + 10, cap, size, 12.5, "#536783")

    def rp(x0, y0, x1, y1, fill="#eaf0f5", out="#839ab5", r=6):
        doc.setFillColor(HexColor(fill))
        doc.setStrokeColor(HexColor(out))
        doc.roundRect(x0, 842 - y1, x1 - x0, y1 - y0, r, stroke=1, fill=1)

    def grid_table(y, headers, rows, widths, fs=8.0, header_fs=8.4):
        x0 = 48
        all_rows = [headers] + rows
        heights = []
        wrapped = []
        for ri, row in enumerate(all_rows):
            cells = [wrap_lines(str(v), w - 12, header_fs if ri == 0 else fs, "Bold" if ri == 0 else "CN") for v, w in zip(row, widths)]
            wrapped.append(cells)
            n = max(1, max(len(c) for c in cells))
            heights.append(n * (header_fs if ri == 0 else fs) * 1.28 + 11)
        # header
        rh = heights[0]
        rp(x0, y, x0 + sum(widths), y + rh, fill="#e3eef5", out="#b1c6d6", r=4)
        xx = x0
        for lines, w in zip(wrapped[0], widths):
            for j, line in enumerate(lines):
                text(xx + 6, y + 10 + j * header_fs * 1.28 + header_fs * 0.8, line, header_fs, "#254d7a", "Bold", x0 + sum(widths) + 0.5)
            xx += w
        yy = y + rh
        for ri, (cells, rh) in enumerate(zip(wrapped[1:], heights[1:])):
            doc.setStrokeColor(HexColor("#d4dfe8"))
            doc.line(x0, 842 - (yy + rh), x0 + sum(widths), 842 - (yy + rh))
            xx = x0
            for lines, w in zip(cells, widths):
                for j, line in enumerate(lines):
                    text(xx + 6, yy + 10 + j * fs * 1.28 + fs * 0.8, line, fs, "#172039", "CN", x0 + sum(widths) + 0.5)
                xx += w
            yy += rh
        return yy

    def bullets(y, items, size=9.0, gap=13.8):
        for s in items:
            y = para(y, s, size, gap)
        return y

    # PAGE 1
    page(1, "提前30天，12306在解什么题？", "研究札记  /  2027春运预约购票  /  时间 · 承诺 · 区间")
    text(48, 139, "——2027春运预约购票：时间、承诺、区间三本账", 11.3, "#455374", "Bold")
    sec(174, "摘要")
    y = para(
        198,
        "2027年1月1日起，京广高铁、京广铁路300多趟列车新增预约购票服务。旅客在开车前第30天至第17天填报需求，12306在开车前第20天至第16天每日兑现；1月1日至6日为过渡期，1月7日起常态化。这项服务不是把票提前30天锁进账户：最早知道预约结果也要到D-20，普通票仍是15天预售（含当日），D-14开售。",
        9.8,
        15.0,
    )
    y = para(
        y + 2,
        "同日公布的候补购票优化报道显示，12306把每单“车次+日期”组合上限由60个降为10个，并新增“接受夜间兑现和通知”（默认关闭）、“关联候补订单”和“预填信息转候补”；报道称“近期”优化，未单列生效日期。两条渠道，一条在预售期之前收集意向，一条在预售期及之后排队兑现；它们不是一条更长的队。",
        9.8,
        15.0,
    )
    y = para(
        y + 2,
        "本文用公开规则做三本账：Q1时间账，核对“提前30天”到底提前了什么；Q2承诺账，比较预约与候补的上限、付款和履约；Q3区间账，用京广六站五区段做透明的示意整数规划，比较“先到先得”“长途优先”“最大乘客数”“最大座段数”。第三问不是12306内部算法复刻，也没有使用真实订单、OD或席位库存。",
        9.8,
        15.0,
    )
    sec(y + 17, "结论先行")
    y += 40
    y = bullets(
        y,
        [
            "① “提前30天”是申报窗口的起点。以D=2027-02-06为例，申报1月7—20日（14天），兑现1月17—21日（5天），普通票1月23日开售；最早结果比普通开售早6天，最晚只早2天。把“提前30天”说成“提前30天拿到票”，会把需求收集误读为锁票承诺。（S01/S07/S15）",
            "② 预约与候补是两种承诺。预约每账户最多3个待兑现订单、15个偏好项（9精确+6模糊），兑现成功后当日23:00前付款；候补每账户最多6单、每单10个组合，提交时先预付。2027-01-01报道口径下，候补账户组合上限由6×60=360降为6×10=60，减少83.33%。（S01/S04/S03）",
            "③ 区间账里，“满座”不等于“多服务人”。一个4站3区段、每段100座的最小例子：先到先得可服务300人（都是短途）；严格长途优先服务60名全程客加120名短途客，共180人，但两种规则用满的座段数都为300。长途优先是分配选择，不是“总人数更多”的技术效率。（本文Q3最小例）",
            "④ 在示意模型中，严格长途优先在四种需求结构下都提高了长途乘客数，却都比先到先得少服务22.55—53.35人（容量100座/区段）。最大乘客数总能服务最多人，但在长短双峰情景反而比先到先得少7.40名长途客；最大座段数总是把座位利用率推到最高，却不保证总人数更高。没有一项规则“全面胜出”。（本文Q3）",
            "⑤ 公开材料仍不足以回答“我预约能不能成”。2026年铁路春运5.38亿人次、候补总体兑现率74.4%是旧规则下的历史数据；2027年预约订单级数据、实际兑现率、真实OD、逐列车席位库存和内部算法都没有公开。本报告不使用未核实的2027年全国总量预测。（S08/S09）",
        ],
        9.05,
        13.25,
    )
    sec(y + 12, "三本账速览")
    y += 34
    y = grid_table(
        y,
        ["账本", "核心数", "一句话"],
        [
            ["时间账", "申报D-30—D-17；首次兑现D-20；普通开售D-14", "提前的是需求，不是锁票"],
            ["承诺账", "预约15偏好项；候补60组合；旧候补360", "先付还是后付，决定承诺形态"],
            ["区间账", "4站最小例：先到先得300人，长途优先180人；均用满300座段", "“满座”不等于“多服务人”"],
        ],
        [52, 260, 187],
        fs=8.1,
        header_fs=8.4,
    )
    y = para(
        y + 10,
        "证据边界：本报告的时间、限额与日期均来自公开网页和12306帮助页；Q3是合成需求下的示意模型，固定20个种子、4种需求结构、3档容量。它不预测个人预约结果，也不声称复刻12306内部权重、阈值或代码。所有数字可从data/model_results.json与CSV复算。",
        8.5,
        12.3,
        "#536783",
    )

    # PAGE 2
    page(2, "第一问 时间账：提前30天，到底提前了什么？", "Q1  /  时间账  /  交通运输 · 预约与匹配")
    y = 146
    y = formula(y, "记D=乘车日：申报[D-30,D-17]；兑现[D-20,D-16]；普通票开售D-14（15天含当日）")
    y = para(
        y + 6,
        "公开规则来自2027-01-01京广扩围公告（S01/S14）和2026-07-20京沪试点公告（S02）：旅客可在12306手机客户端“预约购票”专区，于D-30至D-17填报；系统在D-20至D-16每日兑现。1月1—6日为过渡期，可预约1月22日及以后车票；1月7日起常态化。2027年春运为1月22日至3月2日（40天），春节假期为2月5—13日（9天）。（S05/S06）",
        9.35,
        14.1,
    )
    y = fig(
        y + 1,
        "time_ledger.png",
        "图1　时间账：上为常态示例D=2027-02-06，下为春运首日D=2027-01-22。蓝=预约填报，橙=兑现，红=预约票5%退票费区间，绿=普通票开售（或兑现阶段与申报的重叠标记）。所有日期按公开规则推算；具体起售时刻与车站差异仍以12306实际页面为准。",
        8.55,
    )
    y = para(
        y + 2,
        "常态算例D=2027-02-06（周六）：申报1月7—20日，首尾都计入为14天；兑现1月17—21日，为5天；两窗重叠1月17—20日，为4天。从申报开始到首轮兑现只有10个日历日，系统在1月17日就能看到第一批结果。普通票的15天预售期含乘车日，故开售日为1月23日（D-14）；最早结果比普通开售早6天，最晚结果早2天，1月22日夹在最后兑现日与普通开售日之间。",
        9.35,
        14.2,
    )
    y = para(
        y + 1,
        "春运首日D=2027-01-22给出了另一条信息：它名义上的D-30是2026-12-23，但服务还没开始。过渡期公告把1月22日纳入了可预约范围，因此主表按过渡期全段记申报1月1—6日（6天），兑现1月2—6日、普通票1月8日开售；首轮兑现只比申报晚1天。若再严格套用通常的D-17截止，1月22日的申报应止于1月5日；公告没有逐日列出过渡期细节，这个“多1天/少1天”的边界应在看实际页面时保留。",
        9.35,
        14.2,
    )
    y = para(
        y + 1,
        "所以，“30天”的正确读法是：在乘车日前30天开始报需求，申报窗口本身是14天；系统最早在D-20开始兑现，普通票到D-14才开售。提前的是需求信号和运力准备时间，不是“票已经归你”。预约票在D-20至D-8退票收票面价5%，进入D-8之内才回到既有阶梯规则；这也解释了早申报并非无成本，取消和支付都有承诺。（S01）",
        9.5,
        14.4,
        "#3a60a0",
    )

    # PAGE 3
    page(3, "第二问 承诺账：预约与候补，为什么不是一条队？", "Q2  /  承诺账  /  限额 · 付款 · 候补新规")
    y = 146
    y = formula(y, "预约：3单×(3精确+2模糊)=15项/账户；候补新规：6单×10组合=60；旧规：6单×60=360")
    y = formula(y, "候补组合容量变化：360→60，减少300，降幅(360−60)/360=83.33%；每单60→10")
    y = para(
        y + 6,
        "两条渠道的“容量”不是同一种东西。预约的5个偏好/单（3个精确需求+2个模糊需求）表达的是可接受的列车与偏好；候补的“车次+日期”组合则是一张张具体的排队选项。2027-01-01报道的候补优化把每单组合上限从60改为10，并按每账户6单计，把账户组合上限从360改为60；报道还提到新增“接受夜间兑现和通知”（默认关闭）、“关联候补订单”（每组最多6单，任一成功其余自动取消）和“预填信息转候补”。原文称“近期”优化，未单列生效日期。",
        9.35,
        14.2,
    )
    y = fig(
        y + 1,
        "capacity_ledger.png",
        "图2　承诺账：左为每账户可同时表达的需求槽位上限（预约的偏好项与候补的车次—日期组合单位不同，不能直接比较）；右为两条渠道的付款时点。候选上限是规则允许的“表达容量”，不是兑现概率，也不是排队人数。",
        8.55,
    )
    y = para(
        y + 2,
        "预约的账户上限：3个待兑现订单，每单可选连续两日、最多3个精确+2个模糊、每单最多19名旅客；因此每账户最多15个偏好项（9精确+6模糊）、6个日期位和57个乘车人—订单位。每单必须明示优先次序，兑现前可取消；兑现成功后须在当日23:00前支付，否则订单自动取消。",
        9.35,
        14.2,
    )
    y = para(
        y + 1,
        "候补新规的账户上限：6个待兑现订单，每单可填任意3个乘车日期、最多10个“车次+日期”组合、最多19名乘车人；合计60个组合、18个日期位、114个乘车人—订单位。旧规360→新规60，平均每个日期位的组合从20个降到3.33个。这个变化是规则结构调整，不是2026年兑现率下降的原因证据；74.4%的2026年数据仍属旧规口径。",
        9.35,
        14.2,
    )
    y = para(
        y + 2,
        "付款与退改也不一样：预约是“先兑现、后付款”，候补是“先预付、再排队”；候补按订单生效时间先后兑现，同一候补需求不部分兑现。预约票在D-20至D-8退票收票面价5%，D-8以内按既有预售票阶梯；以100/500/1000元票价示意，对应5%、25%、50元的退票费（未计尾数舍入）。交通报道未逐条重述的“30天内连续3次兑现后逾期未支付、90天内禁用预约”，来自2026年试点公告与后续指南，实施以实际页面为准。",
        9.2,
        14.0,
    )

    # PAGE 4
    page(4, "第三问 区间账：同一趟车，先卖给谁？", "Q3  /  区间账  /  示意整数规划 · 不是12306算法")
    y = 146
    y = formula(y, "max Σ w(i)x(i)  s.t.  Σ_{i:o(i)≤s<d(i)} q(i)x(i) ≤ C_s（s=1,…,5），x(i)∈{0,1}")
    y = formula(y, "最大乘客数：3,000,000q + 1,000qL + q·1[L≥3]；最大座段数：600,000qL + 1,000q + q·1[L≥3]")
    y = para(
        y + 6,
        "京广高铁主通道简化为北京西—石家庄—郑州东—武汉—长沙南—广州南6站5区段；每个区段座位容量在情景中取70、85或100。对预约请求i，q为人数、L为跨段数、o/d为起终站，x=1表示兑现；每段座位约束如公式。情景每轮180个请求，按各OD的跨段长度生成四类需求（均匀；长途偏多；短途偏多；长短双峰），每组1/2/3人的概率为0.40/0.40/0.20，到达时间在[0,1)均匀；20个固定种子，每情景20轮，3档容量，共960次分配，其中480个是整数规划。",
        9.15,
        13.8,
    )
    y = para(
        y + 1,
        "规则对照：先到先得按到达时间排序、能放则放；严格长途优先按L降序、再按到达时间排序；最大乘客数与最大座段数用精确整数规划，并按“主目标→次目标→长途客数”的字典序求解。权重使主目标严格支配后两项：180次请求下一次级总量至多2,700座段、三级至多540名长途客，因此3,000,000与600,000的间隔足以避免权重串级。整数规划由SciPy/HiGHS求解，独立脚本用三阶段字典序重解，并用小规模穷举校验权重。",
        9.15,
        13.8,
    )
    y = para(
        y + 1,
        "先看一个小例子：4站A—B—C—D、每段100座；A—B、B—C、C—D各有100个1人请求，A—D有60个1人请求，短途请求先到。",
        9.15,
        13.8,
    )
    y = grid_table(
        y + 2,
        ["处理规则", "总乘客", "其中长途", "已用座段"],
        [
            ["先到先得", "300", "0", "300"],
            ["严格长途优先", "180", "60", "300"],
            ["最大乘客数 / 最大座段数", "300", "0", "300"],
        ],
        [226, 80, 80, 83],
        fs=8.8,
        header_fs=8.6,
    )
    y = para(
        y + 7,
        "长途中转两次占三段座，优先它就会把短途请求挤出去；但两种规则都把300个座段用满。因此这里发生了价值冲突：是让更多人上车，还是让更多长途客上车？这不是“哪个算法更快”的问题；它决定了我们用什么指标评价规则。",
        9.15,
        13.8,
    )
    y = fig(
        y + 1,
        "q3_tradeoff.png",
        "图3　区间账：四种规则在四种需求结构下的乘客数与长途乘客数（容量100座/区段，20个随机种子的均值，误差线为95%区间）。每小图坐标范围不同；规则点是模型输出，不是12306实际兑现结果。最大乘客数在长短双峰情景下也会牺牲长途客；严格长途优先在所有情景都更低总乘客。",
        8.45,
    )

    # PAGE 5
    page(5, "第三问续：没有规则全面胜出，只有不同的优先", "Q3  /  区间账  /  结果 · 敏感性 · 分配选择")
    y = 146
    y = formula(y, "容量100时：严格长途优先 → 长途客最多；最大乘客数 → 总乘客最多；最大座段数 → 座位利用率最高")
    y = para(
        y + 6,
        "容量100座/区段的四类情景中，严格长途优先把长途乘客数做到99.55（均匀）、100.00（长途偏多）、52.45（短途偏多）、100.00（长短双峰）；同期先到先得为64.75、86.15、39.30、77.35。代价是总乘客分别只有170.25、110.85、260.95、140.40，比先到先得少41.70、32.90、22.55、53.35人（20个配对种子的95%区间均不跨0）。",
        9.25,
        14.0,
    )
    y = para(
        y + 1,
        "最大乘客数在四种结构下的总乘客分别为230.30、152.00、290.55、213.70，均为该情景最高；但长途乘客为71.65、98.00、46.60、69.95，只在长短双峰情景比先到先得少7.40人（95%区间[−10.67,−4.13]）。最大座段数的总乘客为211.20、150.00、288.95、192.00，座位利用率为98.9%、99.6%、92.6%、99.7%，均高于其他三种；长途乘客比先到先得分别多21.70、12.60、8.90、8.15人，但总乘客在均匀与长短双峰情景并没有显著增加。",
        9.25,
        14.0,
    )
    y = fig(
        y + 2,
        "q3_robustness.png",
        "图4　容量敏感性：70、85、100座/区段下，已兑现乘客中跨≥3段者占比；点为20个固定种子均值，误差线为95%区间。三种主要排序在全部12个情景中保持不变：严格长途优先的长途占比最高，最大乘客数的总人数最高，最大座段数的座位利用率最高。",
        8.5,
    )
    y = para(
        y + 2,
        "结果的含义不是“应该永远长途优先”，而是：目标函数写在哪儿，票就流向哪儿。严格长途优先服务了更多跨≥3段的旅客，却牺牲了总人数；用“旅客总人数”衡量，它并不占优。最大乘客数增加总乘客，但不必然增加长途乘客；最大座段数提高座位利用率，却不保证总人数更多。容量从100降到70时，排序没有翻盘，说明这不是某一档容量下的偶然；但绝对数值随容量和需求结构变化明显，情景选择会改变量级。",
        9.25,
        14.0,
    )
    y = para(
        y + 1,
        "对现实的映射要克制。12306的官方原则是“长途优先、兼顾中短途”和“先到先得”，但具体如何预分、动态调整、何时把剩余长途票裂解为短途，权重与阈值都没有公开；本模型没有加入80%/20%的票额预分配额。公开的80%—20%说法只作为一般售票策略的背景，不能当作预约算法的公式。结论因此是示意性的：在公开原则下比较价值选择，而不是给真实系统打分。",
        9.25,
        14.0,
        "#3a60a0",
    )

    # PAGE 6
    page(6, "边界、复算与来源", "RESEARCH NOTE  /  边界 · 复现 · 来源")
    sec(139, "这条新闻能确认到哪一步")
    y = grid_table(
        162,
        ["对象", "公开材料能确认", "仍不能确认"],
        [
            ["服务范围", "2027-01-01起京广300多趟列车；2026-07-20京沪200多趟试点", "逐车次的预约可售数量、每站票额"],
            ["时间规则", "D-30至D-17申报；D-20至D-16兑现；过渡期1月1—6日", "个人订单的具体兑现日、通知时刻"],
            ["账户与偏好", "预约3单/15偏好项；候补6单/10组合（2027-01-01报道口径）", "实际订单量、需求分布、取消/支付概率"],
            ["历史参照", "2026铁路5.38亿人次、候补总体兑现率74.4%", "2027全国总量、2027预约成功率、新候补成功率"],
            ["Q3模型", "公开原则、容量约束、固定种子和完整结果", "真实OD、逐列车席位、内部算法与权重"],
        ],
        [62, 247, 190],
        fs=7.8,
        header_fs=8.1,
    )
    sec(y + 23, "六个边界")
    y += 45
    y = bullets(
        y,
        [
            "① 时间边界：1月1—6日是过渡期；D=2027-01-22的名义D-30在服务开始前。正文按过渡期全段把申报记为1月1—6日，若再套D-17则截止1月5日；这1天差异不影响“提前30天≠提前30天拿票”的主结论，但影响个人操作，须以12306页面为准。",
            "② 限额边界：预约的15是“偏好项/账户”，候补的60是“车次+日期组合/账户”，不是同一种单位；账户上限也不是订单兑现概率。车次、席位、车站起售时刻和支付银行的处理时点都可能影响实际体验。",
            "③ 规则时效：2027-01-01扩围报道没有逐条重述2026年试点公告中的90天禁用规则；预约票5%退票费、改签一次、支付截止等均按公开规则记入，最终以实际页面与订单说明为准。",
            "④ 数据边界：没有2027年预约订单级数据、实际兑现率、真实OD矩阵、逐列车席位库存或退改率；2026年的74.4%是旧候补规则下的总体兑现率，不能当作2027年预约成功率，也不能当作新候补规则的成功率。",
            "⑤ 模型边界：Q3的需求分布、人数分布与到达时间都是情景设定；80%—20%的票额预分并未进入预约模型。Q3不声称12306内部使用线性规划，也不声称其目标是最大乘客数或最大座段数；两者只是评价标尺。",
            "⑥ 不做的预测：本报告不使用未经证实的2027年全国春运总量预测，不估算个人预约成功率，不把“长途优先”说成唯一效率标准，也不把2026年的候补数据当作2027年新规的效果评估。",
        ],
        8.8,
        13.0,
    )
    sec(y + 14, "复现")
    y += 33
    rp(48, y - 11, 547, y + 52, fill="#edf4f8", out="#a8c0d2", r=6)
    text(61, y + 1, "python model.py   →  data/model_results.json + 7个CSV（960次分配、480个MILP）", 8.25, "#213957", "Bold")
    text(61, y + 16, "python paper.py   →  figures/*.png、media/*-cover*.png、output/pdf/spring-ticket-reservation.pdf", 8.25, "#213957")
    text(61, y + 31, "python verify.py  →  Q1/Q2算术、Q3三阶段字典序重解、小规模穷举、图与报告校验", 8.25, "#213957")
    y += 73
    y = para(
        y,
        "主要来源：人民铁道报2027-01-01（S01）；中国国家铁路集团2026-07-20试点公告（S02）；12306候补规则页（S03）；央视新闻/中国铁路2027-01-01候补优化（S04）；国务院办公厅2027年节假日通知（S05）；长沙市雨花区2027年春运方案（S06）；12306帮助页（S07）；国铁集团2026年春运总结（S08）；交通运输部2026年春运总结（S09）；中国铁路2024年候补旧规（S10）；中国经营报2026-09-17（S11）；新华社2026-04-30（S12）；国家发改委2026-12-08（S13）；光明网/澎湃2026-12-31（S14）；广东省政府/央视2026-12-18（S15）。完整URL、发布日期、逐条事实与访问边界见data/sources.json。",
        7.45,
        11.0,
        "#536783",
    )
    y = para(
        y + 1,
        "边界总结：这篇研究札记证明的是“机制在解什么题”的结构，而不是“12306实际怎么做”的内幕。预约服务的提前量是需求采集的提前量；候补组合上限收紧是要把有限的排队表达变得更精确；长途优先把票额导向更长距离的出行，但它必须在总人数、长途人数、座位利用率和公平之间做选择。数据公开到哪一步，结论就只能到哪一步。",
        8.0,
        11.6,
        "#3a60a0",
    )

    doc.save()
    assert len(PdfReader(str(out)).pages) == 6
    print("PDF", out)


if __name__ == "__main__":
    figures()
    covers()
    make_pdf()
