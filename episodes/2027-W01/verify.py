"""Independent checks for the public 2027-W01 archive.

Usage:
    python verify.py --model-only   # dates, caps, allocations and MILPs only
    python verify.py                # model + public figures, PDF, report and prose

The public archive contains the model, reports, original figures, data and
prose. It does not contain videos, narration, subtitles, cover images or
platform copy. The model check re-solves every MILP instance with a
three-stage lexicographic formulation and exhaustively enumerates small
random instances. The document check requires no local media or private
assets. A successful run ends with PUBLIC MATERIALS VERIFIED.
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
import statistics
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from PIL import Image
from pypdf import PdfReader
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.stats import t as student_t

import model as episode_model

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

POLICY = json.loads((DATA / "policy_2027.json").read_text(encoding="utf-8"))
RESULTS = json.loads((DATA / "model_results.json").read_text(encoding="utf-8"))
SOURCES = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))

STATIONS = ["北京西", "石家庄", "郑州东", "武汉", "长沙南", "广州南"]
SEGMENTS = 5
MODES = ["uniform", "long_lean", "short_lean", "bimodal"]
CAPACITIES = [70, 85, 100]
SEEDS = list(range(1, 21))
POLICIES = ["fcfs", "long_first", "max_passengers", "max_seat_segments"]
MILP_POLICIES = ["max_passengers", "max_seat_segments"]
METRICS = ["passengers", "long_pax", "long_share", "load", "avg_length", "seat_segments"]


def close(a: float, b: float, tol: float = 1e-8) -> None:
    if abs(a - b) > tol * max(1.0, abs(a), abs(b)):
        raise AssertionError(f"{a!r} != {b!r}")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def as_date(s: str) -> date:
    return date.fromisoformat(s)


def days_inclusive(a: date, b: date) -> int:
    return (b - a).days + 1


def verify_policy_and_sources() -> None:
    ids = [s["id"] for s in SOURCES["sources"]]
    assert len(ids) == len(set(ids)) == 15
    assert ids == [f"S{i:02d}" for i in range(1, 16)]
    referenced = set()
    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == "source_id":
                    referenced.update(v if isinstance(v, list) else [v])
                elif k == "source_ids":
                    for vv in v.values():
                        referenced.update(vv if isinstance(vv, list) else [vv])
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(POLICY)
    assert referenced <= set(ids), sorted(referenced - set(ids))
    assert len(referenced) == 15
    assert POLICY["calendar"]["spring_travel"]["start"] == "2027-01-22"
    assert POLICY["calendar"]["spring_travel"]["end"] == "2027-03-02"
    assert POLICY["calendar"]["spring_holiday"]["start"] == "2027-02-05"
    assert POLICY["calendar"]["spring_holiday"]["end"] == "2027-02-13"


def verify_q1() -> None:
    p = POLICY["reservation_timeline"]
    normal = as_date(POLICY["example_travel_date"])
    cases = {c["case"]: c for c in RESULTS["q1_time"]["cases"]}
    n = cases["常态示例"]
    assert n["travel_date"] == "2027-02-06" and n["weekday"] == "Saturday"
    assert n["submit_start"] == "2027-01-07" and n["submit_end"] == "2027-01-20"
    assert n["fulfil_start"] == "2027-01-17" and n["fulfil_end"] == "2027-01-21"
    assert n["normal_presale_open"] == "2027-01-23"
    assert n["refund_5pct_window_end"] == "2027-01-29"
    assert n["submit_window_days_inclusive"] == 14
    assert n["fulfil_window_days_inclusive"] == 5
    assert n["overlap_days_inclusive"] == 4
    assert n["signal_days_before_first_fulfilment"] == 10
    assert n["earliest_confirmation_days_before_presale"] == 6
    assert n["latest_confirmation_days_before_presale"] == 2
    assert days_inclusive(as_date(n["submit_start"]), as_date(n["submit_end"])) == 14
    assert days_inclusive(as_date(n["fulfil_start"]), as_date(n["fulfil_end"])) == 5
    assert days_inclusive(as_date(n["overlap_start"]), as_date(n["overlap_end"])) == 4
    assert (normal - as_date(n["normal_presale_open"])).days == 14
    assert (normal - as_date(n["fulfil_end"])).days == 16
    assert (normal - as_date(n["fulfil_start"])).days == 20
    assert (normal - as_date(n["submit_end"])).days == 17
    assert (normal - as_date(n["submit_start"])).days == 30
    anchor = POLICY["presale_anchor"]
    assert (as_date(anchor["example_travel_date"]) - as_date(anchor["example_sale_date"])).days == 14
    assert (as_date(anchor["example_travel_date"]) - as_date("2026-12-18")).days == 14

    t = cases["过渡期示例"]
    assert t["travel_date"] == "2027-01-22" and t["weekday"] == "Friday"
    assert t["nominal_submit_start_D30"] == "2026-12-23"
    assert t["nominal_submit_end_D17"] == "2027-01-05"
    assert t["submit_start"] == "2027-01-01" and t["submit_end"] == "2027-01-06"
    assert t["fulfil_start"] == "2027-01-02" and t["fulfil_end"] == "2027-01-06"
    assert t["normal_presale_open"] == "2027-01-08"
    assert t["submit_window_days_inclusive"] == 6
    assert t["signal_days_before_first_fulfilment"] == 1
    assert t["overlap_days_inclusive"] == 5
    assert t["service_start"] == "2027-01-01"
    assert t["nominal_D30_start_days_unavailable"] == 9
    assert (as_date(t["travel_date"]) - as_date("2027-01-06")).days == 16

    spring_a, spring_b = as_date("2027-01-22"), as_date("2027-03-02")
    holiday_a, holiday_b = as_date("2027-02-05"), as_date("2027-02-13")
    assert days_inclusive(spring_a, spring_b) == 40
    assert days_inclusive(holiday_a, holiday_b) == 9
    assert spring_a.weekday() == 4 and holiday_a.weekday() == 4
    assert holiday_a <= normal <= holiday_b
    assert spring_a <= as_date(t["travel_date"]) <= spring_b
    rows = read_csv(DATA / "q1_timeline.csv")
    assert len(rows) == 14
    nodes = {r["node"] for r in rows}
    assert "普通票开售（15天含当日）" in nodes
    assert all(as_date(r["date"]) for r in rows)


def verify_q2() -> None:
    q = RESULTS["q2_promise"]
    r = POLICY["reservation_caps"]
    w = POLICY["waitlist_rules_current"]
    old = POLICY["waitlist_rules_previous"]
    assert q["reservation"]["orders_per_account"] == r["pending_orders_per_account"] == 3
    assert q["reservation"]["precise_per_order"] == 3
    assert q["reservation"]["fuzzy_per_order"] == 2
    assert q["reservation"]["preference_slots_per_account"] == 15
    assert q["reservation"]["precise_per_account"] == 9
    assert q["reservation"]["fuzzy_per_account"] == 6
    assert q["reservation"]["travel_date_slots_per_account"] == 6
    assert q["reservation"]["passenger_order_slots_per_account"] == 57
    assert q["waitlist_current"]["orders_per_account"] == 6
    assert q["waitlist_current"]["combinations_per_order"] == 10
    assert q["waitlist_current"]["combinations_per_account"] == 60
    assert q["waitlist_current"]["travel_date_slots_per_account"] == 18
    assert q["waitlist_current"]["passenger_order_slots_per_account"] == 114
    assert q["waitlist_previous"]["combinations_per_order"] == 60
    assert q["waitlist_previous"]["combinations_per_account"] == 360
    assert q["change_2027_01_01"]["account_reduction_count"] == 300
    close(q["change_2027_01_01"]["account_reduction_fraction"], 5 / 6)
    close(q["change_2027_01_01"]["account_new_over_old"], 1 / 6)
    assert q["new_waitlist_features"]["night_option_default_off"] is False
    assert q["new_waitlist_features"]["associated_group_max_orders"] == 6
    for ex in q["refund_examples"]:
        close(ex["reservation_refund_fee_5pct_cny"], ex["illustrative_fare_cny"] * 0.05)
    assert len(q["refund_examples"]) == 3
    rows = read_csv(DATA / "q2_commitment.csv")
    assert {r["channel"] for r in rows} == {"reservation", "waitlist_new", "waitlist_old"}


# --------------------------------------------------------------------------
# Q3 independent reimplementation
# --------------------------------------------------------------------------
def od_weight(mode: str, length: int) -> float:
    if mode == "uniform":
        return 1.0
    if mode == "long_lean":
        return float(length) ** 1.6
    if mode == "short_lean":
        return (1.0 / float(length)) ** 1.2
    if mode == "bimodal":
        return 8.0 if length >= 4 else (4.0 if length == 1 else 1.0)
    raise ValueError(mode)


def regenerate_demand(seed: int, mode: str) -> list[dict]:
    rng = random.Random(seed)
    pairs = [(o, d) for o in range(6) for d in range(o + 1, 6)]
    weights = [od_weight(mode, d - o) for o, d in pairs]
    out = []
    for i in range(180):
        o, d = rng.choices(pairs, weights=weights, k=1)[0]
        pax = rng.choices([1, 2, 3], weights=[0.40, 0.40, 0.20], k=1)[0]
        out.append(
            {
                "mode": mode,
                "seed": seed,
                "request_id": i,
                "origin_idx": o,
                "destination_idx": d,
                "length": d - o,
                "pax": pax,
                "arrival": rng.random(),
            }
        )
    return out


def q3_demand_from_csv() -> dict[tuple[str, int], list[dict]]:
    rows = read_csv(DATA / "demand_trials.csv")
    assert len(rows) == 4 * 20 * 180
    grouped = defaultdict(list)
    for r in rows:
        rr = {
            "mode": r["mode"],
            "seed": int(r["seed"]),
            "request_id": int(r["request_id"]),
            "origin_idx": int(r["origin_idx"]),
            "destination_idx": int(r["destination_idx"]),
            "length": int(r["length"]),
            "pax": int(r["pax"]),
            "arrival": float(r["arrival"]),
        }
        assert rr["origin_idx"] < rr["destination_idx"] < 6
        assert rr["length"] == rr["destination_idx"] - rr["origin_idx"]
        assert rr["pax"] in (1, 2, 3)
        assert 0.0 <= rr["arrival"] < 1.0
        assert 1 <= rr["seed"] <= 20
        grouped[(rr["mode"], rr["seed"])].append(rr)
    for mode in MODES:
        for seed in SEEDS:
            rows2 = sorted(grouped[(mode, seed)], key=lambda x: x["request_id"])
            assert len(rows2) == 180
            assert [r["request_id"] for r in rows2] == list(range(180))
            regen = regenerate_demand(seed, mode)
            for a, b in zip(rows2, regen):
                assert a["origin_idx"] == b["origin_idx"]
                assert a["destination_idx"] == b["destination_idx"]
                assert a["pax"] == b["pax"]
                assert a["arrival"] == b["arrival"]
    return grouped


def compute_metrics(requests: list[dict], selected: set[int], capacity: int) -> dict:
    loads = [0] * SEGMENTS
    chosen = [r for r in requests if r["request_id"] in selected]
    for r in chosen:
        for s in range(r["origin_idx"], r["destination_idx"]):
            loads[s] += r["pax"]
    assert max(loads) <= capacity
    passengers = sum(r["pax"] for r in chosen)
    seat_segments = sum(r["pax"] * r["length"] for r in chosen)
    long_pax = sum(r["pax"] for r in chosen if r["length"] >= 3)
    return {
        "served_orders": len(chosen),
        "passengers": passengers,
        "seat_segments": seat_segments,
        "avg_length": seat_segments / passengers if passengers else 0.0,
        "long_pax": long_pax,
        "long_share": long_pax / passengers if passengers else 0.0,
        "short_pax": passengers - long_pax,
        "load": seat_segments / (SEGMENTS * capacity),
        "segment_loads": loads,
    }


def greedy_selected(requests: list[dict], capacity: int, policy: str) -> set[int]:
    if policy == "fcfs":
        ordered = sorted(requests, key=lambda r: (r["arrival"], r["request_id"]))
    elif policy == "long_first":
        ordered = sorted(
            requests, key=lambda r: (-r["length"], r["arrival"], r["request_id"])
        )
    else:
        raise ValueError(policy)
    remaining = [capacity] * SEGMENTS
    chosen: set[int] = set()
    for r in ordered:
        if all(remaining[s] >= r["pax"] for s in range(r["origin_idx"], r["destination_idx"])):
            for s in range(r["origin_idx"], r["destination_idx"]):
                remaining[s] -= r["pax"]
            chosen.add(r["request_id"])
    return chosen


def sequential_lex_solve(requests: list[dict], capacity: int, policy: str) -> set[int]:
    n = len(requests)
    pax = np.asarray([r["pax"] for r in requests], dtype=float)
    seg = np.asarray([r["pax"] * r["length"] for r in requests], dtype=float)
    longp = np.asarray(
        [r["pax"] if r["length"] >= 3 else 0 for r in requests], dtype=float
    )
    order = [pax, seg, longp] if policy == "max_passengers" else [seg, pax, longp]
    A = [[0.0] * n for _ in range(SEGMENTS)]
    for i, r in enumerate(requests):
        for s in range(r["origin_idx"], r["destination_idx"]):
            A[s][i] = float(r["pax"])
    A = np.asarray(A)
    base_lb = np.full(SEGMENTS, -np.inf)
    base_ub = np.full(SEGMENTS, float(capacity))
    constraints = [LinearConstraint(A, base_lb, base_ub)]
    # Stage 1 and 2 optimise and then freeze each objective.  Stage 3
    # maximises the tertiary term under both equalities.
    for k in range(2):
        row = np.asarray(order[k], dtype=float)
        result = milp(
            -row,
            integrality=np.ones(n),
            bounds=Bounds(0, 1),
            constraints=constraints,
            options={"mip_rel_gap": 0.0},
        )
        if not result.success or result.status != 0:
            raise AssertionError(result.message)
        optimum = int(round(float(-result.fun)))
        constraints.append(
            LinearConstraint(row.reshape(1, -1), [optimum], [optimum])
        )
    result = milp(
        -order[2],
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        constraints=constraints,
        options={"mip_rel_gap": 0.0},
    )
    if not result.success or result.status != 0:
        raise AssertionError(result.message)
    x = np.asarray(result.x)
    assert np.all((x < 1e-6) | (x > 1 - 1e-6))
    return {i for i, v in enumerate(x) if v > 0.5}


def verify_q3() -> None:
    demand = q3_demand_from_csv()
    run_rows = read_csv(DATA / "q3_runs.csv")
    assert len(run_rows) == 4 * 20 * 3 * 4
    indexed = {}
    for row in run_rows:
        key = (row["mode"], int(row["seed"]), int(row["capacity"]), row["policy"])
        indexed[key] = row
    assert len(indexed) == 960

    # Exhaustive check on small random instances: verifies scalarisation and
    # the feasibility/metric routines independently of the large model.
    for seed in range(1, 9):
        rng = random.Random(1000 + seed)
        reqs = []
        for i in range(14):
            o, d = sorted(rng.sample(range(4), 2))
            reqs.append(
                {
                    "request_id": i,
                    "origin_idx": o,
                    "destination_idx": d,
                    "length": d - o,
                    "pax": rng.choice([1, 1, 2]),
                    "arrival": rng.random(),
                }
            )
        cap = 6
        for policy in ("fcfs", "long_first"):
            sel = greedy_selected(reqs, cap, policy)
            # Brute force greedy is deterministic; compare with reordering.
            order = (
                sorted(reqs, key=lambda r: (r["arrival"], r["request_id"]))
                if policy == "fcfs"
                else sorted(reqs, key=lambda r: (-r["length"], r["arrival"], r["request_id"]))
            )
            rem = [cap] * 3
            chosen = set()
            for r in order:
                if all(rem[s] >= r["pax"] for s in range(r["origin_idx"], r["destination_idx"])):
                    for s in range(r["origin_idx"], r["destination_idx"]):
                        rem[s] -= r["pax"]
                    chosen.add(r["request_id"])
            assert sel == chosen
        for policy in ("max_passengers", "max_seat_segments"):
            selected, _remaining, info = episode_model.milp_allocate(reqs, cap, policy)
            chosen = {r["request_id"] for r in reqs if r["request_id"] in selected}
            assert chosen == selected
            # Enumerate all 2^14 subsets using only the first three segments.
            best_triple = None
            best_weight = -1
            for mask in range(1 << len(reqs)):
                loads = [0, 0, 0]
                triple = [0, 0, 0]
                weight = 0
                feasible = True
                for i, r in enumerate(reqs):
                    if not (mask >> i) & 1:
                        continue
                    for s in range(r["origin_idx"], r["destination_idx"]):
                        loads[s] += r["pax"]
                        if loads[s] > cap:
                            feasible = False
                            break
                    if not feasible:
                        break
                    pax = r["pax"]
                    seg = pax * r["length"]
                    long_pax = pax if r["length"] >= 3 else 0
                    if policy == "max_passengers":
                        triple = [triple[0] + pax, triple[1] + seg, triple[2] + long_pax]
                    else:
                        triple = [triple[0] + seg, triple[1] + pax, triple[2] + long_pax]
                    weight += episode_model.lexicographic_weight(r["length"], pax, policy)
                if feasible:
                    tup = tuple(triple)
                    if best_triple is None or tup > best_triple:
                        best_triple = tup
                    if weight > best_weight:
                        best_weight = weight
            pax = sum(reqs[i]["pax"] for i in selected)
            seg = sum(reqs[i]["pax"] * reqs[i]["length"] for i in selected)
            long_pax = sum(reqs[i]["pax"] for i in selected if reqs[i]["length"] >= 3)
            got = (pax, seg, long_pax) if policy == "max_passengers" else (seg, pax, long_pax)
            assert got == best_triple, (seed, policy, got, best_triple)
            assert int(round(info["objective"])) == best_weight, (seed, policy)

    # Full recomputation of greedy and MILP instances.
    errors = []
    for mode in MODES:
        for seed in SEEDS:
            reqs = demand[(mode, seed)]
            for cap in CAPACITIES:
                for policy in POLICIES:
                    row = indexed[(mode, seed, cap, policy)]
                    saved = {int(x) for x in row["selected_ids"].split(";") if x}
                    met = compute_metrics(reqs, saved, cap)
                    if policy in ("fcfs", "long_first"):
                        expected = greedy_selected(reqs, cap, policy)
                        if expected != saved:
                            errors.append(("greedy selection", mode, seed, cap, policy))
                    else:
                        independent = sequential_lex_solve(reqs, cap, policy)
                        im = compute_metrics(reqs, independent, cap)
                        for key in ("passengers", "seat_segments", "long_pax"):
                            if met[key] != im[key]:
                                errors.append(("lexicographic", mode, seed, cap, policy, key, met[key], im[key]))
                    for key in ("passengers", "seat_segments", "long_pax"):
                        if abs(met[key] - float(row[key])) > 1e-9:
                            errors.append(("csv metric", mode, seed, cap, policy, key))
                    close(met["long_share"], float(row["long_share"]), 1e-9)
                    close(met["load"], float(row["load"]), 1e-9)
                    close(met["avg_length"], float(row["avg_length"]), 1e-9)
    assert not errors, errors[:20]

    # Summary means and CIs.
    q3 = RESULTS["q3_interval"]
    ns = len(SEEDS)
    for summary in q3["summary"]:
        rows = [
            r for r in run_rows
            if r["mode"] == summary["mode"]
            and int(r["capacity"]) == summary["capacity"]
            and r["policy"] == summary["policy"]
        ]
        assert len(rows) == ns
        for metric in METRICS:
            vals = np.asarray([float(r[metric]) for r in rows])
            ref = summary["metrics"][metric]
            close(float(vals.mean()), ref["mean"])
            close(float(vals.std(ddof=1)), ref["sd"])
            half = float(student_t.ppf(0.975, ns - 1) * vals.std(ddof=1) / math.sqrt(ns))
            close(ref["ci95"][0], float(vals.mean()) - half)
            close(ref["ci95"][1], float(vals.mean()) + half)

    # Toy example arithmetic.
    toy = {r["policy"]: r for r in q3["toy_example"]["rows"]}
    assert toy["fcfs"]["passengers"] == 300 and toy["fcfs"]["long_pax"] == 0
    assert toy["long_first"]["passengers"] == 180 and toy["long_first"]["long_pax"] == 60
    assert all(toy[p]["seat_segments"] == 300 for p in toy)
    assert toy["long_first"]["segment_loads"] == [100, 100, 100]

    # The design summary's seed count and run count.
    assert q3["design"]["n_seeds"] == 20
    assert q3["design"]["requests_per_trial"] == 180
    assert q3["design"]["solver_runs"] == 480


def verify_model_outputs() -> None:
    assert RESULTS["meta"]["as_of"] == "2027-01-01"
    assert RESULTS["meta"]["q3_is_illustrative_synthetic_model"] is True
    for rel in [
        "model_results.json",
        "demand_trials.csv",
        "q3_runs.csv",
        "q3_summary.csv",
        "q3_segment_utilization.csv",
        "q1_timeline.csv",
        "q2_commitment.csv",
        "q3_toy_example.csv",
    ]:
        assert (DATA / rel).is_file(), rel
    assert len(read_csv(DATA / "q3_runs.csv")) == 960
    assert len(read_csv(DATA / "q3_summary.csv")) == 48 * len(METRICS)
    assert len(read_csv(DATA / "q3_segment_utilization.csv")) == 48 * 5


def verify_public_documents() -> None:
    """Check only materials that are part of the public archive."""
    required = [
        "README.md",
        "model.py",
        "paper.py",
        "requirements.txt",
        "zhihu.md",
        "报告.md",
        "_logs/踩坑.md",
        "scripts/precheck_timeline.py",
        "output/pdf/spring-ticket-reservation.pdf",
        "figures/time_ledger.png",
        "figures/capacity_ledger.png",
        "figures/q3_tradeoff.png",
        "figures/q3_robustness.png",
    ]
    for rel in required:
        assert (ROOT / rel).is_file(), rel

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in [
        "# 2027春运预约购票：提前30天，12306在解什么题？",
        "申报",
        "兑现",
        "83.33%",
        "74.4%",
        "不是12306内部算法",
        "旧候补规则",
        "报道称“近期”",
        "960",
        "480",
        "PUBLIC MATERIALS VERIFIED",
    ]:
        assert needle in readme, needle
    assert "未发布" not in readme

    reader = PdfReader(str(ROOT / "output" / "pdf" / "spring-ticket-reservation.pdf"))
    assert len(reader.pages) == 6, len(reader.pages)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    for needle in [
        "提前30天，12306在解什么题？",
        "第一问 时间账",
        "第二问 承诺账",
        "第三问 区间账",
        "边界、复算与来源",
        "83.33%",
        "74.4%",
        "960",
        "480",
        "300",
        "180",
    ]:
        assert needle in text, needle
    assert "\ufffd" not in text
    assert "ᵢ" not in text and "□" not in text

    expected_sizes = {
        "figures/time_ledger.png": (2000, 900),
        "figures/capacity_ledger.png": (2000, 700),
        "figures/q3_tradeoff.png": (2000, 900),
        "figures/q3_robustness.png": (2000, 900),
    }
    for rel, minimum in expected_sizes.items():
        with Image.open(ROOT / rel) as im:
            assert im.width >= minimum[0] and im.height >= minimum[1], (rel, im.size)

    prose = (ROOT / "zhihu.md").read_text(encoding="utf-8")
    han = len(re.findall(r"[\u4e00-\u9fff]", prose))
    assert 3000 <= han <= 6000, han
    for needle in [
        "# 提前30天，12306在解什么题？",
        "不是12306内部算法",
        "74.4%",
        "960",
        "480",
        "旧候补规则",
        "近期",
        "一键转候补",
    ]:
        assert needle in prose, needle
    for bad in ["上传失败", "上期授权"]:
        assert bad not in prose, bad
    for i, line in enumerate(prose.splitlines(), 1):
        assert line.count("**") % 2 == 0, (i, line[:50])
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", prose)
    assert imgs == [
        "figures/time_ledger.png",
        "figures/capacity_ledger.png",
        "figures/q3_tradeoff.png",
        "figures/q3_robustness.png",
    ], imgs

    report = (ROOT / "报告.md").read_text(encoding="utf-8")
    for needle in ["提前30天", "不是12306内部算法", "旧候补规则", "报道口径", "近期", "过渡期", "90天"]:
        assert needle in report, needle
    assert "2027-03-17" not in report and "2027-03-16" not in report
    print("public documents: README, 6-page PDF, 4 figures, report and Zhihu prose verified")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--model-only", action="store_true")
    args = parser.parse_args()

    verify_policy_and_sources()
    verify_q1()
    verify_q2()
    verify_model_outputs()
    verify_q3()
    print("MODEL VERIFICATION OK: Q1 dates, Q2 caps, Q3 960 runs / 480 MILP re-solves")
    if not args.model_only:
        verify_public_documents()
        print("PUBLIC MATERIALS VERIFIED")


if __name__ == "__main__":
    main()
