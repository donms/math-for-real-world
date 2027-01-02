"""Final numerical model for the 2027 reservation-ticket episode.

Three questions:
  Q1 time ledger   - public date rules, calendar windows and information lead;
  Q2 promise ledger - capacity caps and the 2027-01-01 waitlist change;
  Q3 interval ledger - an explicitly illustrative six-station allocation model.

Q1 and Q2 are deterministic arithmetic on public rules recorded in
data/policy_2027.json. Q3 uses synthetic demand with fixed seeds. It is a
transparent model of the public principles "先到先得" and "长途优先", not a
reconstruction of 12306's unpublished matching algorithm. No real reservation
orders, OD matrix, train inventory or success rate is claimed.
"""
from __future__ import annotations

import csv
import json
import math
import random
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.stats import t as student_t

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

STATIONS = ["北京西", "石家庄", "郑州东", "武汉", "长沙南", "广州南"]
N_SEGMENTS = len(STATIONS) - 1
PAIRS = [(o, d) for o in range(len(STATIONS)) for d in range(o + 1, len(STATIONS))]
MODES = ["uniform", "long_lean", "short_lean", "bimodal"]
CAPACITIES = [70, 85, 100]
SEEDS = list(range(1, 21))
N_REQUESTS = 180
LONG_MIN_SEGMENTS = 3
GROUP_SIZES = [1, 2, 3]
GROUP_PROBABILITIES = [0.40, 0.40, 0.20]
POLICIES = ["fcfs", "long_first", "max_passengers", "max_seat_segments"]
MILP_POLICIES = ["max_passengers", "max_seat_segments"]

# Lexicographic scalarisation.  Across 180 requests the total secondary term is
# at most 2,700 seat-segments and the total tertiary term at most 540 long-trip
# passengers.  The weights below make each primary term dominate all lower
# terms, so the optimum is the same as solving the three objectives in order.
PRIMARY_MAX_PAX = 3_000_000
PRIMARY_MAX_SEG = 600_000
SECONDARY = 1_000


def iso(d: date) -> str:
    return d.isoformat()


def parse_iso(s: str) -> date:
    return date.fromisoformat(s)


def inclusive_days(start: date, end: date) -> int:
    return (end - start).days + 1


# --------------------------------------------------------------------------
# Q1: time ledger
# --------------------------------------------------------------------------
def timeline_case(label: str, travel: date, submit_start: date, submit_end: date) -> dict:
    submit_start_days = 30
    submit_end_days = 17
    fulfil_start = travel - timedelta(days=20)
    fulfil_end = travel - timedelta(days=16)
    presale_open = travel - timedelta(days=14)
    refund_5pct_end = travel - timedelta(days=8)
    overlap_start = max(submit_start, fulfil_start)
    overlap_end = min(submit_end, fulfil_end)

    assert submit_start <= submit_end
    assert fulfil_start <= fulfil_end
    assert overlap_start <= overlap_end
    assert fulfil_end < presale_open
    assert (travel - submit_start).days <= submit_start_days

    return {
        "case": label,
        "travel_date": iso(travel),
        "weekday": travel.strftime("%A"),
        "submit_start": iso(submit_start),
        "submit_end": iso(submit_end),
        "submit_window_days_inclusive": inclusive_days(submit_start, submit_end),
        "fulfil_start": iso(fulfil_start),
        "fulfil_end": iso(fulfil_end),
        "fulfil_window_days_inclusive": inclusive_days(fulfil_start, fulfil_end),
        "overlap_start": iso(overlap_start),
        "overlap_end": iso(overlap_end),
        "overlap_days_inclusive": inclusive_days(overlap_start, overlap_end),
        "signal_days_before_first_fulfilment": (fulfil_start - submit_start).days,
        "normal_presale_open": iso(presale_open),
        "earliest_confirmation_days_before_presale": (presale_open - fulfil_start).days,
        "latest_confirmation_days_before_presale": (presale_open - fulfil_end).days,
        "refund_5pct_window_start": iso(fulfil_start),
        "refund_5pct_window_end": iso(refund_5pct_end),
        "convert_to_waitlist_start_D16": iso(fulfil_end),
        "convert_to_waitlist_deadline": "开车前20分钟",
        "payment_deadline": "兑现成功当日23:00前",
        "presale_days_including_travel_day": 15,
    }


def q1_model(policy: dict) -> dict:
    p = policy["reservation_timeline"]
    normal_travel = parse_iso(policy["example_travel_date"])
    normal = timeline_case(
        "常态示例",
        normal_travel,
        normal_travel - timedelta(days=p["submit_start_days_before"]),
        normal_travel - timedelta(days=p["submit_end_days_before"]),
    )
    normal["note"] = "D=2027-02-06，周六；按常态化D-30至D-17填报、D-20至D-16兑现。"
    normal["nominal_submit_start_D30"] = iso(normal_travel - timedelta(days=30))
    normal["nominal_submit_end_D17"] = iso(normal_travel - timedelta(days=17))
    assert normal["submit_start"] == "2027-01-07"
    assert normal["submit_end"] == "2027-01-20"
    assert normal["fulfil_start"] == "2027-01-17"
    assert normal["fulfil_end"] == "2027-01-21"
    assert normal["normal_presale_open"] == "2027-01-23"
    assert normal["signal_days_before_first_fulfilment"] == 10
    assert normal["overlap_days_inclusive"] == 4
    assert normal["submit_window_days_inclusive"] == 14

    first_travel = parse_iso(policy["transition"]["first_travel_date"])
    transition = timeline_case(
        "过渡期示例",
        first_travel,
        parse_iso(policy["transition"]["start"]),
        parse_iso(policy["transition"]["end"]),
    )
    nominal_start = first_travel - timedelta(days=30)
    nominal_end = first_travel - timedelta(days=17)
    transition["nominal_submit_start_D30"] = iso(nominal_start)
    transition["nominal_submit_end_D17"] = iso(nominal_end)
    transition["service_start"] = policy["transition"]["start"]
    transition["transition_period_end"] = policy["transition"]["end"]
    transition["nominal_D30_start_days_unavailable"] = (
        parse_iso(policy["transition"]["start"]) - nominal_start
    ).days
    transition["alternative_strict_D17_end"] = iso(nominal_end)
    transition["note"] = (
        "D=2027-01-22，春运首日。名义D-30落在2026-12-23，服务尚未开始；"
        "过渡期公告允许1月1—6日预约1月22日及以后车票。主表按公告过渡期全段记；"
        "若再严格套用D-17，提交截止为1月5日。"
    )
    assert transition["submit_start"] == "2027-01-01"
    assert transition["submit_end"] == "2027-01-06"
    assert transition["fulfil_start"] == "2027-01-02"
    assert transition["fulfil_end"] == "2027-01-06"
    assert transition["normal_presale_open"] == "2027-01-08"
    assert transition["submit_window_days_inclusive"] == 6
    assert transition["signal_days_before_first_fulfilment"] == 1
    assert transition["overlap_days_inclusive"] == 5

    spring = policy["calendar"]["spring_travel"]
    holiday = policy["calendar"]["spring_holiday"]
    spring_start, spring_end = parse_iso(spring["start"]), parse_iso(spring["end"])
    holiday_start, holiday_end = parse_iso(holiday["start"]), parse_iso(holiday["end"])
    assert inclusive_days(spring_start, spring_end) == spring["days"] == 40
    assert inclusive_days(holiday_start, holiday_end) == holiday["days"] == 9
    assert spring_start.weekday() == 4 and holiday_start.weekday() == 4
    assert holiday_start <= normal_travel <= holiday_end
    assert spring_start <= parse_iso(transition["travel_date"]) <= spring_end

    return {
        "cases": [normal, transition],
        "calendar": {
            "spring_travel": {**spring, "weekday_start": spring_start.strftime("%A")},
            "spring_holiday": {**holiday, "weekday_start": holiday_start.strftime("%A")},
        },
        "presale_anchor": policy["presale_anchor"],
        "headline": "提前30天是需求填报窗口的起点；最早确定预约结果在D-20，普通票在D-14开售。",
    }


def flatten_timeline(q1: dict) -> list[dict]:
    rows = []
    nodes = [
        ("nominal_submit_start_D30", "名义D-30申报起点"),
        ("submit_start", "预约申报起"),
        ("submit_end", "预约申报止"),
        ("fulfil_start", "兑现窗口起"),
        ("fulfil_end", "兑现窗口止；D-16可转候补"),
        ("normal_presale_open", "普通票开售（15天含当日）"),
        ("refund_5pct_window_end", "预约票5%退票费区间止（D-8）"),
    ]
    for case in q1["cases"]:
        travel = parse_iso(case["travel_date"])
        for key, label in nodes:
            if key not in case:
                continue
            rows.append(
                {
                    "case": case["case"],
                    "travel_date": case["travel_date"],
                    "node": label,
                    "date": case[key],
                    "days_before_travel": (travel - parse_iso(case[key])).days,
                }
            )
    return rows


# --------------------------------------------------------------------------
# Q2: promise ledger
# --------------------------------------------------------------------------
def q2_model(policy: dict) -> dict:
    r = policy["reservation_caps"]
    w = policy["waitlist_rules_current"]
    old = policy["waitlist_rules_previous"]
    ro = r["per_order"]
    wo = w["per_order"]
    oo = old["per_order"]
    reservation = {
        "orders_per_account": r["pending_orders_per_account"],
        "precise_per_order": ro["max_precise"],
        "fuzzy_per_order": ro["max_fuzzy"],
        "preference_slots_per_order": ro["max_precise"] + ro["max_fuzzy"],
        "precise_per_account": r["pending_orders_per_account"] * ro["max_precise"],
        "fuzzy_per_account": r["pending_orders_per_account"] * ro["max_fuzzy"],
        "preference_slots_per_account": r["pending_orders_per_account"]
        * (ro["max_precise"] + ro["max_fuzzy"]),
        "travel_dates_per_order": ro["consecutive_days"],
        "travel_date_slots_per_account": r["pending_orders_per_account"]
        * ro["consecutive_days"],
        "passengers_per_order": ro["max_passengers"],
        "passenger_order_slots_per_account": r["pending_orders_per_account"]
        * ro["max_passengers"],
    }
    wait_new = {
        "orders_per_account": w["pending_orders_per_account"],
        "travel_dates_per_order": wo["max_travel_dates"],
        "combinations_per_order": wo["max_train_date_combinations"],
        "combinations_per_account": w["pending_orders_per_account"]
        * wo["max_train_date_combinations"],
        "travel_date_slots_per_account": w["pending_orders_per_account"]
        * wo["max_travel_dates"],
        "passengers_per_order": wo["max_passengers"],
        "passenger_order_slots_per_account": w["pending_orders_per_account"]
        * wo["max_passengers"],
    }
    wait_old = {
        "orders_per_account": old["pending_orders_per_account"],
        "travel_dates_per_order": old["per_order"].get("max_travel_dates", 3),
        "combinations_per_order": oo["max_train_date_combinations"],
        "combinations_per_account": old["pending_orders_per_account"]
        * oo["max_train_date_combinations"],
    }
    assert reservation["preference_slots_per_account"] == 15
    assert reservation["precise_per_account"] == 9 and reservation["fuzzy_per_account"] == 6
    assert reservation["passenger_order_slots_per_account"] == 57
    assert wait_new["combinations_per_account"] == 60
    assert wait_new["travel_date_slots_per_account"] == 18
    assert wait_new["passenger_order_slots_per_account"] == 114
    assert wait_old["combinations_per_account"] == 360
    reduction_count = wait_old["combinations_per_account"] - wait_new["combinations_per_account"]
    reduction_fraction = reduction_count / wait_old["combinations_per_account"]
    assert abs(reduction_fraction - 5 / 6) < 1e-12
    examples = []
    for fare in (100, 500, 1000):
        fee = fare * 0.05
        examples.append(
            {
                "illustrative_fare_cny": fare,
                "reservation_refund_fee_5pct_cny": fee,
                "net_refund_before_other_terms_cny": fare - fee,
            }
        )
    return {
        "reservation": reservation,
        "waitlist_current": wait_new,
        "waitlist_previous": wait_old,
        "change_2027_01_01": {
            "per_order_old": wait_old["combinations_per_order"],
            "per_order_new": wait_new["combinations_per_order"],
            "account_old": wait_old["combinations_per_account"],
            "account_new": wait_new["combinations_per_account"],
            "account_reduction_count": reduction_count,
            "account_reduction_fraction": reduction_fraction,
            "account_new_over_old": wait_new["combinations_per_account"]
            / wait_old["combinations_per_account"],
            "combinations_per_travel_date_new": wait_new["combinations_per_account"]
            / wait_new["travel_date_slots_per_account"],
            "combinations_per_travel_date_old": wait_old["combinations_per_account"]
            / (wait_new["travel_date_slots_per_account"]),
        },
        "refund_examples": examples,
        "new_waitlist_features": {
            "night_option_default_off": w["night_23_to_05_fulfilment_default"],
            "night_option_rule": w["night_option"],
            "associated_group_max_orders": w["associated_group_max_orders"],
            "associated_group_rule": w["associated_group_rule"],
            "prefill_conversion": w["prefill_conversion"],
        },
        "commitment_sequence": [
            "预约时只报需求；申报可在兑现前取消，不需先付全程票款。",
            "兑现成功后，须在当日23:00前支付；逾期订单自动取消。",
            "兑现不成功，可从D-16起至开车前20分钟一键转候补；转候补时按候补规则预付款。",
            "预约票在D-20至D-8退票收票面价5%；D-8之内按既有阶梯规则。",
            "候补提交时预付本单最高一档票款；未兑现自动全额退回。",
        ],
        "caveat": "这些是账户可表达的需求槽位，不是兑现概率，也不是排队人数；预约偏好项与候补车次-日期组合不是同一种单位。",
        "historical_waitlist_fulfilment_pct_2026": policy["historical_2026"][
            "waitlist_fulfilment_pct"
        ],
        "historical_caveat": "74.4%是2026年旧候补规则下的总体兑现率，不是2027年预约成功率，也不能直接外推新规。",
    }


# --------------------------------------------------------------------------
# Q3: illustrative interval allocation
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
    raise ValueError(f"unknown demand mode: {mode}")


def generate_demand(seed: int, mode: str) -> list[dict]:
    rng = random.Random(seed)
    weights = [od_weight(mode, d - o) for o, d in PAIRS]
    requests = []
    for i in range(N_REQUESTS):
        o, d = rng.choices(PAIRS, weights=weights, k=1)[0]
        pax = rng.choices(GROUP_SIZES, weights=GROUP_PROBABILITIES, k=1)[0]
        requests.append(
            {
                "mode": mode,
                "seed": seed,
                "request_id": i,
                "origin_idx": o,
                "destination_idx": d,
                "origin": STATIONS[o],
                "destination": STATIONS[d],
                "length": d - o,
                "pax": pax,
                "arrival": rng.random(),
            }
        )
    return requests


def lexicographic_weight(length: int, pax: int, policy: str) -> int:
    long_pax = pax if length >= LONG_MIN_SEGMENTS else 0
    seat_segments = pax * length
    if policy == "max_passengers":
        return PRIMARY_MAX_PAX * pax + SECONDARY * seat_segments + long_pax
    if policy == "max_seat_segments":
        return PRIMARY_MAX_SEG * seat_segments + SECONDARY * pax + long_pax
    raise ValueError(policy)


def metrics_from_selection(requests: list[dict], selected_ids: set[int], capacity: int) -> dict:
    chosen = [r for r in requests if r["request_id"] in selected_ids]
    segment_loads = [0] * N_SEGMENTS
    for r in chosen:
        for s in range(r["origin_idx"], r["destination_idx"]):
            segment_loads[s] += r["pax"]
    assert all(v <= capacity for v in segment_loads)
    passengers = sum(r["pax"] for r in chosen)
    seat_segments = sum(r["pax"] * r["length"] for r in chosen)
    long_pax = sum(r["pax"] for r in chosen if r["length"] >= LONG_MIN_SEGMENTS)
    return {
        "served_orders": len(chosen),
        "passengers": passengers,
        "seat_segments": seat_segments,
        "avg_length": seat_segments / passengers if passengers else 0.0,
        "long_pax": long_pax,
        "long_share": long_pax / passengers if passengers else 0.0,
        "short_pax": passengers - long_pax,
        "load": seat_segments / (N_SEGMENTS * capacity),
        "segment_loads": segment_loads,
    }


def greedy_allocate(requests: list[dict], capacity: int, policy: str) -> tuple[set[int], list[int]]:
    if policy == "fcfs":
        ordered = sorted(requests, key=lambda r: (r["arrival"], r["request_id"]))
    elif policy == "long_first":
        ordered = sorted(
            requests,
            key=lambda r: (-r["length"], r["arrival"], r["request_id"]),
        )
    else:
        raise ValueError(policy)
    remaining = [capacity] * N_SEGMENTS
    selected: set[int] = set()
    for r in ordered:
        need = r["pax"]
        if all(remaining[s] >= need for s in range(r["origin_idx"], r["destination_idx"])):
            for s in range(r["origin_idx"], r["destination_idx"]):
                remaining[s] -= need
            selected.add(r["request_id"])
    return selected, remaining


def milp_allocate(
    requests: list[dict], capacity: int, policy: str
) -> tuple[set[int], list[int], dict]:
    n = len(requests)
    matrix = np.zeros((N_SEGMENTS, n), dtype=float)
    weights = []
    for i, r in enumerate(requests):
        matrix[r["origin_idx"] : r["destination_idx"], i] = r["pax"]
        weights.append(lexicographic_weight(r["length"], r["pax"], policy))
    constraints = LinearConstraint(matrix, -np.inf, np.full(N_SEGMENTS, float(capacity)))
    c = -np.asarray(weights, dtype=float)
    t0 = time.perf_counter()
    result = milp(
        c,
        integrality=np.ones(n),
        bounds=Bounds(0, 1),
        constraints=constraints,
        options={"mip_rel_gap": 0.0},
    )
    elapsed = time.perf_counter() - t0
    if not result.success or result.status != 0:
        raise RuntimeError(f"MILP failed: {result.status} {result.message}")
    x = np.asarray(result.x)
    assert np.all((x < 1e-6) | (x > 1 - 1e-6))
    selected = {i for i, value in enumerate(x) if value > 0.5}
    selected_weight = sum(weights[i] for i in selected)
    if abs(float(-result.fun) - float(selected_weight)) > 1e-2:
        raise AssertionError(
            f"objective mismatch: solver {-result.fun} vs selected {selected_weight}"
        )
    remaining = [capacity] * N_SEGMENTS
    for i in selected:
        r = requests[i]
        for s in range(r["origin_idx"], r["destination_idx"]):
            remaining[s] -= r["pax"]
    assert all(v >= 0 for v in remaining)
    info = {
        "objective": float(-result.fun),
        "selected_weight": int(selected_weight),
        "solve_seconds": elapsed,
        "solver": "scipy.optimize.milp / HiGHS",
    }
    return selected, remaining, info


def run_policy(requests: list[dict], capacity: int, policy: str) -> tuple[set[int], list[int], dict]:
    if policy in ("fcfs", "long_first"):
        selected, remaining = greedy_allocate(requests, capacity, policy)
        return selected, remaining, {}
    return milp_allocate(requests, capacity, policy)


def mean_ci(values: list[float]) -> dict:
    arr = np.asarray(values, dtype=float)
    n = arr.size
    mean = float(arr.mean())
    sd = float(arr.std(ddof=1)) if n > 1 else 0.0
    if n > 1 and sd > 0:
        half = float(student_t.ppf(0.975, n - 1) * sd / math.sqrt(n))
    else:
        half = 0.0
    return {"n": n, "mean": mean, "sd": sd, "ci95": [mean - half, mean + half]}


METRICS = ["passengers", "long_pax", "long_share", "load", "avg_length", "seat_segments"]


def q3_model() -> dict:
    demand = {}
    for mode in MODES:
        for seed in SEEDS:
            demand[(mode, seed)] = generate_demand(seed, mode)

    runs = []
    utilization = []
    started = time.perf_counter()
    solver_count = 0
    for mode in MODES:
        for seed in SEEDS:
            requests = demand[(mode, seed)]
            for capacity in CAPACITIES:
                for policy in POLICIES:
                    selected, remaining, info = run_policy(requests, capacity, policy)
                    metrics = metrics_from_selection(requests, selected, capacity)
                    if policy in MILP_POLICIES:
                        solver_count += 1
                    runs.append(
                        {
                            "mode": mode,
                            "seed": seed,
                            "capacity": capacity,
                            "policy": policy,
                            "selected_ids": ";".join(map(str, sorted(selected))),
                            **metrics,
                            "solve_seconds": info.get("solve_seconds", 0.0),
                        }
                    )
                    for s in range(N_SEGMENTS):
                        utilization.append(
                            {
                                "mode": mode,
                                "seed": seed,
                                "capacity": capacity,
                                "policy": policy,
                                "segment_idx": s,
                                "segment": f"{STATIONS[s]}—{STATIONS[s + 1]}",
                                "load": metrics["segment_loads"][s] / capacity,
                            }
                        )
    elapsed = time.perf_counter() - started

    summary = []
    for mode in MODES:
        for capacity in CAPACITIES:
            for policy in POLICIES:
                rows = [
                    r
                    for r in runs
                    if r["mode"] == mode and r["capacity"] == capacity and r["policy"] == policy
                ]
                summary.append(
                    {
                        "mode": mode,
                        "capacity": capacity,
                        "policy": policy,
                        "n": len(rows),
                        "metrics": {
                            key: mean_ci([r[key] for r in rows]) for key in METRICS
                        },
                    }
                )

    pairwise = []
    for mode in MODES:
        for capacity in CAPACITIES:
            base = {
                r["seed"]: r
                for r in runs
                if r["mode"] == mode and r["capacity"] == capacity and r["policy"] == "fcfs"
            }
            for policy in ["long_first", "max_passengers", "max_seat_segments"]:
                other = {
                    r["seed"]: r
                    for r in runs
                    if r["mode"] == mode
                    and r["capacity"] == capacity
                    and r["policy"] == policy
                }
                common = sorted(set(base) & set(other))
                assert common == SEEDS
                for key in ["passengers", "long_pax", "long_share", "load", "avg_length"]:
                    diffs = [other[s][key] - base[s][key] for s in common]
                    ci = mean_ci(diffs)
                    pairwise.append(
                        {
                            "mode": mode,
                            "capacity": capacity,
                            "contrast": f"{policy}_minus_fcfs",
                            "metric": key,
                            "mean_diff": ci["mean"],
                            "ci95": ci["ci95"],
                            "n": ci["n"],
                        }
                    )

    segment_summary = []
    for mode in MODES:
        for capacity in CAPACITIES:
            for policy in POLICIES:
                rows = [
                    u
                    for u in utilization
                    if u["mode"] == mode and u["capacity"] == capacity and u["policy"] == policy
                ]
                for s in range(N_SEGMENTS):
                    vals = [u["load"] for u in rows if u["segment_idx"] == s]
                    segment_summary.append(
                        {
                            "mode": mode,
                            "capacity": capacity,
                            "policy": policy,
                            "segment_idx": s,
                            "segment": f"{STATIONS[s]}—{STATIONS[s + 1]}",
                            **mean_ci(vals),
                        }
                    )

    toy = toy_example()
    max_solver_seconds = max([r["solve_seconds"] for r in runs] + [0.0])
    return {
        "design": {
            "stations": STATIONS,
            "segments": [f"{STATIONS[i]}—{STATIONS[i + 1]}" for i in range(N_SEGMENTS)],
            "requests_per_trial": N_REQUESTS,
            "seeds": SEEDS,
            "n_seeds": len(SEEDS),
            "demand_modes": MODES,
            "od_weights": {
                "uniform": "1",
                "long_lean": "L^1.6",
                "short_lean": "(1/L)^1.2",
                "bimodal": "8 if L>=4; 4 if L=1; 1 otherwise",
            },
            "group_sizes": GROUP_SIZES,
            "group_probabilities": GROUP_PROBABILITIES,
            "capacities_per_segment": CAPACITIES,
            "long_definition": f"length>={LONG_MIN_SEGMENTS} segments",
            "policies": {
                "fcfs": "按到达时间升序，能放则放",
                "long_first": "按跨段数降序、再按到达时间升序，能放则放；是严格长途优先示意，不含80/20配额",
                "max_passengers": "先最大化乘客数，再最大化座段数，再最大化长途乘客数；精确MILP",
                "max_seat_segments": "先最大化座段数，再最大化乘客数，再最大化长途乘客数；精确MILP",
            },
            "lexicographic_weights": {
                "max_passengers": "3000000*pax + 1000*(pax*length) + long_pax",
                "max_seat_segments": "600000*(pax*length) + 1000*pax + long_pax",
                "dominance": "180次请求下，次级总量至多2700座段、三级总量至多540名长途乘客；给定权重使高一级严格支配低一级。",
            },
            "milp_solver": "scipy.optimize.milp / HiGHS, mip_rel_gap=0",
            "solver_runs": solver_count,
            "elapsed_seconds": elapsed,
            "max_solver_seconds": max_solver_seconds,
        },
        "caution": "合成需求、固定情景；不是12306实际预约/候补数据，不是实际兑现率预测，也不是12306内部算法复刻。",
        "summary": summary,
        "pairwise_vs_fcfs": pairwise,
        "segment_utilization": segment_summary,
        "toy_example": toy,
        "runs": runs,
    }


def toy_example() -> dict:
    """Four stations, three 100-seat segments, short requests arrive first."""
    stations = ["A", "B", "C", "D"]
    pairs = [(0, 1), (1, 2), (2, 3)] * 100 + [(0, 3)] * 60
    requests = []
    for i, (o, d) in enumerate(pairs):
        requests.append(
            {
                "mode": "toy",
                "seed": 0,
                "request_id": i,
                "origin_idx": o,
                "destination_idx": d,
                "origin": stations[o],
                "destination": stations[d],
                "length": d - o,
                "pax": 1,
                "arrival": (i + 1) / 1000.0,
            }
        )
    rows = []
    for policy in POLICIES:
        selected, remaining, _ = run_policy(requests, 100, policy)
        chosen = [r for r in requests if r["request_id"] in selected]
        rows.append(
            {
                "policy": policy,
                "passengers": sum(r["pax"] for r in chosen),
                "long_pax": sum(r["pax"] for r in chosen if r["length"] >= 3),
                "short_pax": sum(r["pax"] for r in chosen if r["length"] < 3),
                "seat_segments": sum(r["pax"] * r["length"] for r in chosen),
                "segment_loads": [100 - v for v in remaining[:3]],
            }
        )
    return {
        "stations": stations,
        "segments_capacity": 100,
        "requests": "A-B, B-C, C-D each 100 (pax 1); A-D 60 (pax 1); short requests arrive first",
        "rows": rows,
    }


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    fields = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> None:
    policy = json.loads((DATA / "policy_2027.json").read_text(encoding="utf-8"))
    q1 = q1_model(policy)
    q2 = q2_model(policy)
    q3 = q3_model()
    run_rows = q3.pop("runs")

    demand_rows = []
    for mode in MODES:
        for seed in SEEDS:
            demand_rows.extend(
                {
                    key: r[key]
                    for key in (
                        "mode",
                        "seed",
                        "request_id",
                        "origin_idx",
                        "destination_idx",
                        "origin",
                        "destination",
                        "length",
                        "pax",
                        "arrival",
                    )
                }
                for r in generate_demand(seed, mode)
            )
    write_csv(DATA / "demand_trials.csv", demand_rows)

    summary_rows = []
    for summary in q3["summary"]:
        for metric, values in summary["metrics"].items():
            summary_rows.append(
                {
                    "mode": summary["mode"],
                    "capacity": summary["capacity"],
                    "policy": summary["policy"],
                    "n": summary["n"],
                    "metric": metric,
                    "mean": values["mean"],
                    "sd": values["sd"],
                    "ci95_low": values["ci95"][0],
                    "ci95_high": values["ci95"][1],
                }
            )
    write_csv(DATA / "q3_summary.csv", summary_rows)
    write_csv(
        DATA / "q3_runs.csv",
        [
            {k: v for k, v in row.items() if k != "segment_loads"}
            for row in run_rows
        ],
    )
    write_csv(
        DATA / "q3_segment_utilization.csv",
        [
            {
                "mode": row["mode"],
                "capacity": row["capacity"],
                "policy": row["policy"],
                "segment_idx": row["segment_idx"],
                "segment": row["segment"],
                "n": row["n"],
                "mean": row["mean"],
                "sd": row["sd"],
                "ci95_low": row["ci95"][0],
                "ci95_high": row["ci95"][1],
            }
            for row in q3["segment_utilization"]
        ],
    )
    write_csv(DATA / "q1_timeline.csv", flatten_timeline(q1))
    write_csv(
        DATA / "q2_commitment.csv",
        [
            {"channel": "reservation", **q2["reservation"]},
            {"channel": "waitlist_new", **q2["waitlist_current"]},
            {"channel": "waitlist_old", **q2["waitlist_previous"]},
        ],
    )
    toy_rows = []
    for row in q3["toy_example"]["rows"]:
        toy_rows.append(
            {
                "policy": row["policy"],
                "passengers": row["passengers"],
                "long_pax": row["long_pax"],
                "short_pax": row["short_pax"],
                "seat_segments": row["seat_segments"],
                "segment_loads": json.dumps(row["segment_loads"]),
            }
        )
    write_csv(DATA / "q3_toy_example.csv", toy_rows)

    out = {
        "meta": {
            "as_of": policy["as_of"],
            "topic": policy["topic"],
            "policy_file": "data/policy_2027.json",
            "sources_file": "data/sources.json",
            "q1_q2_are_public_rule_arithmetic": True,
            "q3_is_illustrative_synthetic_model": True,
        },
        "q1_time": q1,
        "q2_promise": q2,
        "q3_interval": q3,
    }
    (DATA / "model_results.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("wrote data/model_results.json and CSV outputs")
    for case in q1["cases"]:
        print(
            "Q1",
            case["case"],
            case["travel_date"],
            "submit",
            case["submit_start"],
            case["submit_end"],
            "fulfil",
            case["fulfil_start"],
            case["fulfil_end"],
            "presale",
            case["normal_presale_open"],
        )
    print(
        "Q2",
        "reservation slots",
        q2["reservation"]["preference_slots_per_account"],
        "waitlist combos",
        q2["waitlist_current"]["combinations_per_account"],
        "reduction",
        round(100 * q2["change_2027_01_01"]["account_reduction_fraction"], 2),
    )
    print(
        "Q3 elapsed",
        round(q3["design"]["elapsed_seconds"], 2),
        "solver runs",
        q3["design"]["solver_runs"],
    )
    for row in q3["toy_example"]["rows"]:
        print("Q3 toy", row["policy"], row)


if __name__ == "__main__":
    main()
