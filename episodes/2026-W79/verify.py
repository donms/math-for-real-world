"""Independent public-material checks for the year-end-bonus tax episode.

The public repository contains the model, report, original figures, data and prose.
It does not contain videos, narration, subtitles, original poster covers or platform
copy. This script verifies the arithmetic and the public materials; if a local media
directory happens to be present, it can additionally check the cover images. Film
format/frame/subtitle checks require the local production tree and full verify.py.
"""
from __future__ import annotations
import csv, json, re
from pathlib import Path
import numpy as np
from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
S = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))


def annual(x):
    """Independent explicit annual-comprehensive-income tax chain."""
    x = max(0.0, float(x))
    if x <= 36000:
        return .03 * x
    if x <= 144000:
        return .10 * x - 2520
    if x <= 300000:
        return .20 * x - 16920
    if x <= 420000:
        return .25 * x - 31920
    if x <= 660000:
        return .30 * x - 52920
    if x <= 960000:
        return .35 * x - 85920
    return .45 * x - 181920


def sep(b):
    """Independent explicit monthly-converted schedule for separate bonus tax."""
    b = max(0.0, float(b))
    m = b / 12
    if m <= 3000:
        return .03 * b
    if m <= 12000:
        return .10 * b - 210
    if m <= 25000:
        return .20 * b - 1410
    if m <= 35000:
        return .25 * b - 2660
    if m <= 55000:
        return .30 * b - 4410
    if m <= 80000:
        return .35 * b - 7160
    return .45 * b - 15160


def st(y, b):
    return annual(y) + sep(b)


def ct(y, b):
    return annual(y + b)


def numerical_checks():
    # Annual schedule is continuous at its own thresholds.
    for x in [36000, 144000, 300000, 420000, 660000, 960000]:
        assert abs(annual(x + 1e-4) - annual(x)) < .001
    # Headline, official small example, and first cliff.
    assert abs(sep(100000) - 9790) < 1e-9
    assert abs(100000 - sep(100000) - 90210) < 1e-9
    assert abs(sep(24000) - 720) < 1e-9
    assert abs(sep(36000) - 1080) < 1e-9
    assert abs(36000 - sep(36000) - 34920) < 1e-9
    assert abs(sep(36001) - 3390.1) < 1e-8
    assert abs(36001 - sep(36001) - 32610.9) < 1e-8
    assert abs((36000 - sep(36000)) - (36001 - sep(36001)) - 2309.1) < 1e-8
    expected = {
        "36000": (34920, 32610.9, 2309.1, 38566.6666666667),
        "144000": (129810, 116610.8, 13199.2, 160500),
        "300000": (241410, 227660.75, 13749.25, 318333.3333333333),
        "420000": (317660, 298410.7, 19249.3, 447500),
        "660000": (466410, 436160.65, 30249.35, 706538.4615384615),
        "960000": (631160, 543160.55, 87999.45, 1120000),
    }
    assert len(S["cliffs"]) == 6
    for c in S["cliffs"]:
        g = float(c["gross_boundary"])
        a, b, d, rec = expected[str(int(g))]
        assert abs(sep(g) - float(c["tax_at_boundary"])) < 1e-7
        assert abs(g - sep(g) - a) < 1e-7
        assert abs(g + 1 - sep(g + 1) - b) < 1e-5, (g, g + 1 - sep(g + 1), b)
        assert abs(a - b - d) < 1e-6 and abs(float(c["net_recovery_gross"]) - rec) < 1e-6
        assert abs(float(c["net_loss_at_plus_1"]) - d) < 1e-6
        assert abs(float(c["blind_zone_width"]) - (rec - g)) < 1e-6
    # Headline examples along both legal routes.
    assert abs(st(0, 100000) - 9790) < 1e-9 and abs(ct(0, 100000) - 7480) < 1e-9
    assert abs(st(20000, 100000) - 10390) < 1e-9 and abs(ct(20000, 100000) - 9480) < 1e-9
    assert abs(st(40000, 100000) - 11270) < 1e-9 and abs(ct(40000, 100000) - 11480) < 1e-9
    assert abs(st(33000, 100000) - ct(33000, 100000)) < 1e-7
    assert ct(32999, 100000) < st(32999, 100000)
    assert ct(33001, 100000) > st(33001, 100000)
    assert abs(st(120000, 100000) - 19270) < 1e-9 and abs(ct(120000, 100000) - 27080) < 1e-9
    assert abs(st(120000, 160000) - 40070) < 1e-9 and abs(ct(120000, 160000) - 39080) < 1e-9
    assert abs(st(120000, 300000) - 68070) < 1e-9 and abs(ct(120000, 300000) - 73080) < 1e-9
    assert abs(st(20000, 36000) - 1680) < 1e-9 and abs(ct(20000, 36000) - 3080) < 1e-9
    assert abs(st(20000, 36001) - 3990.1) < 1e-8 and abs(ct(20000, 36001) - 3080.1) < 1e-8
    assert st(20000, 36000) < ct(20000, 36000)
    assert st(20000, 36001) > ct(20000, 36001)
    # Combined path is monotone in B at fixed Y=20k: no cliff.
    prev = -1
    for b in range(30000, 150001):
        net = 20000 + b - ct(20000, b)
        assert net >= prev - 1e-9
        prev = net
    # Every grid point matches the independent formula (sampled).
    with (DATA / "choice_grid.csv").open(encoding="utf-8") as f:
        rr = list(csv.DictReader(f))
    assert len(rr) == 9801
    for r in rr[::193]:
        y, b = float(r["Y"]), float(r["B"])
        sv = float(r["separate_savings_vs_combined"])
        assert abs(sv - (ct(y, b) - st(y, b))) < .01, (y, b, sv, ct(y, b) - st(y, b))
    out = {
        "headline_tax": 9790,
        "headline_net": 90210,
        "first_cliff_net_loss": 2309.1,
        "blind_zone_upper": 38566.6666666667,
        "B100k_Y20k_combined_tax": 9480,
        "combined_save_vs_separate": 910,
        "method_flip_at_B36001": True,
        "all_passed": True,
    }
    (DATA / "verification.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("independent", out)


def verify_pdf():
    pdf = ROOT / "output" / "pdf" / "year-end-bonus-tax.pdf"
    t = PdfReader(str(pdf))
    assert len(t.pages) == 6
    x = re.sub(r"\s+", "", "\n".join(p.extract_text() or "" for p in t.pages))
    for s in [
        "90210", "9790", "2309.1", "36001", "38566.67", "10390", "9480",
        "单独计税", "并入综合所得", "不是税前工资", "不是个人税务",
    ]:
        assert s in x, s
    # The popular '10万→90210' may be quoted only with method and caveat.
    assert "不是唯一答案" in x and "并入更省" in x
    for name in ("bonus_cliff", "two_methods_cliff", "choice_map"):
        p = ROOT / "figures" / f"{name}.png"
        assert p.exists() and p.stat().st_size > 50000
        assert Image.open(p).size[0] > 800 and Image.open(p).size[1] > 400
    src = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    assert len(src["sources"]) == 9
    assert all(str(s.get("url", "")).startswith("http") for s in src["sources"])
    print("pdf: 6 pages; headline numbers, method caveats, figures and 9 sources present")


def verify_zhihu():
    z = (ROOT / "zhihu.md").read_text(encoding="utf-8")
    assert len(re.findall(r"[\u4e00-\u9fff]", z)) > 2000, len(re.findall(r"[\u4e00-\u9fff]", z))
    for s in ["90210", "9790", "2309.1", "38566.67", "并入综合所得", "不是税前工资", "2027年12月31日"]:
        assert s in z, s
    for bad in ["反省", "38455.56", "上传失败", "三万六时"]:
        assert bad not in z, bad
    for i, line in enumerate(z.splitlines(), 1):
        assert line.count("**") % 2 == 0, (i, line[:50])
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", z)
    assert imgs == [
        "figures/bonus_cliff.png",
        "figures/two_methods_cliff.png",
        "figures/choice_map.png",
    ], imgs
    for rel in imgs:
        assert (ROOT / rel).exists(), rel
    print("prose: headline caveats, bad-string guards, bold balance and 3 relative figure paths verified")


def optional_local_media():
    """Public repo has no media; if local cover files exist, sanity-check them."""
    media = ROOT / "media"
    if not media.exists():
        print("local media: not included in public repository; film/cover checks skipped")
        return
    covers = [
        ("bilibili-cover.png", (1600, 900)),
        ("xhs-cover.png", (1080, 1440)),
        ("douyin-cover.png", (1080, 1920)),
    ]
    present = []
    for name, size in covers:
        p = media / name
        if p.exists():
            assert Image.open(p).size == size
            present.append(name)
    vp = media / "douyin-cover-3x4.png"
    hp = media / "douyin-cover-4x3.png"
    if vp.exists() and hp.exists() and (media / "xhs-cover.png").exists() and (media / "bilibili-cover.png").exists():
        assert Image.open(vp).size == (1080, 1440)
        assert Image.open(hp).size == (1200, 900)
        assert np.array_equal(
            np.asarray(Image.open(vp).convert("RGB")),
            np.asarray(Image.open(media / "xhs-cover.png").convert("RGB")),
        )
        assert np.array_equal(
            np.asarray(Image.open(hp).convert("RGB")),
            np.asarray(Image.open(media / "bilibili-cover.png").crop((200, 0, 1400, 900)).convert("RGB")),
        )
    print("local media: cover files present:", present or "none")


if __name__ == "__main__":
    numerical_checks()
    verify_pdf()
    verify_zhihu()
    optional_local_media()
    print("PUBLIC MATERIALS VERIFIED")
