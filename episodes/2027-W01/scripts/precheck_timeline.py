"""Deterministic date and capacity checks for the 2027 reservation rules.

The final model will reuse these definitions.  This precheck only reads the
public rule parameters recorded in data/policy_2027.json; it does not simulate
12306's unpublished matching algorithm or claim actual reservation outcomes.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def iso(d: date) -> str:
    return d.isoformat()


def main():
    policy = json.loads((DATA / "policy_2027.json").read_text(encoding="utf-8"))
    p = policy["reservation_timeline"]
    travel = date.fromisoformat(policy["example_travel_date"])

    submit_start = travel - timedelta(days=p["submit_start_days_before"])
    submit_end = travel - timedelta(days=p["submit_end_days_before"])
    fulfil_start = travel - timedelta(days=p["fulfil_start_days_before"])
    fulfil_end = travel - timedelta(days=p["fulfil_end_days_before"])
    # 12306's 15-day presale period includes the travel day itself:
    # a 1 January ticket went on sale on 18 December 2026.
    presale_open = travel - timedelta(days=p["presale_days_including_travel_day"] - 1)
    transition_start = date.fromisoformat(policy["transition"]["start"])
    transition_end = date.fromisoformat(policy["transition"]["end"])
    first_travel = date.fromisoformat(policy["transition"]["first_travel_date"])

    overlap_start = max(submit_start, fulfil_start)
    overlap_end = min(submit_end, fulfil_end)
    assert submit_start <= submit_end
    assert fulfil_start <= fulfil_end
    assert overlap_start <= overlap_end
    assert fulfil_end < presale_open, "reservation result should precede normal presale"
    assert (presale_open - fulfil_end).days == 2
    anchor = policy["presale_anchor"]
    assert (date.fromisoformat(anchor["example_travel_date"]) - date.fromisoformat(anchor["example_sale_date"])).days == 14

    spring = policy["calendar"]["spring_travel"]
    holiday = policy["calendar"]["spring_holiday"]
    spring_days = (date.fromisoformat(spring["end"]) - date.fromisoformat(spring["start"])).days + 1
    holiday_days = (date.fromisoformat(holiday["end"]) - date.fromisoformat(holiday["start"])).days + 1
    assert spring_days == spring["days"] == 40
    assert holiday_days == holiday["days"] == 9
    assert date.fromisoformat(spring["start"]).weekday() == 4  # Friday
    assert date.fromisoformat(holiday["start"]).weekday() == 4  # Friday
    assert travel.weekday() == 5  # Saturday, 2027-02-06

    submit_days = (submit_end - submit_start).days + 1
    fulfil_days = (fulfil_end - fulfil_start).days + 1
    overlap_days = (overlap_end - overlap_start).days + 1
    pre_fulfil_signal_days = (fulfil_start - submit_start).days
    earliest_confirm_before_presale = (presale_open - fulfil_start).days
    request_open_before_presale = (presale_open - submit_start).days
    latest_confirm_before_presale = (presale_open - fulfil_end).days

    # Transition case: the notice says that during Jan 1-6 one may reserve
    # travel on Jan 22 and later.  For travel on Jan 22 the normal D-17 end
    # would be Jan 5, while the transition window itself ends Jan 6.  The
    # model records both; the transition-case headline follows the stated
    # transition period (Jan 1-6).
    first_travel = date.fromisoformat(policy["transition"]["first_travel_date"])
    transition_submit_start = max(
        transition_start,
        first_travel - timedelta(days=p["submit_start_days_before"]),
    )
    transition_submit_end = transition_end
    transition_nominal_end = first_travel - timedelta(days=p["submit_end_days_before"])
    transition_fulfil_start = first_travel - timedelta(days=p["fulfil_start_days_before"])
    transition_fulfil_end = first_travel - timedelta(days=p["fulfil_end_days_before"])
    transition_presale = first_travel - timedelta(
        days=p["presale_days_including_travel_day"] - 1
    )
    transition_overlap_start = max(transition_submit_start, transition_fulfil_start)
    transition_overlap_end = min(transition_submit_end, transition_fulfil_end)
    assert transition_fulfil_start == date(2027, 1, 2)
    assert transition_fulfil_end == date(2027, 1, 6)
    assert transition_presale == date(2027, 1, 8)

    r = policy["reservation_caps"]
    w = policy["waitlist_rules_current"]
    old = policy["waitlist_rules_previous"]
    res_pref = r["pending_orders_per_account"] * (
        r["per_order"]["max_precise"] + r["per_order"]["max_fuzzy"]
    )
    res_precise = r["pending_orders_per_account"] * r["per_order"]["max_precise"]
    res_fuzzy = r["pending_orders_per_account"] * r["per_order"]["max_fuzzy"]
    res_pax_slots = r["pending_orders_per_account"] * r["per_order"]["max_passengers"]
    wait_combos = w["pending_orders_per_account"] * w["per_order"]["max_train_date_combinations"]
    wait_pax_slots = w["pending_orders_per_account"] * w["per_order"]["max_passengers"]
    wait_dates = w["pending_orders_per_account"] * w["per_order"]["max_travel_dates"]
    old_combos = old["pending_orders_per_account"] * old["per_order"]["max_train_date_combinations"]
    assert res_pref == 15 and res_precise == 9 and res_fuzzy == 6 and res_pax_slots == 57
    assert wait_combos == 60 and wait_pax_slots == 114 and wait_dates == 18
    assert old_combos == 360

    out = {
        "as_of": policy["as_of"],
        "calendar": {
            "spring_travel": {**spring, "days_recomputed": spring_days,
                              "start_weekday": date.fromisoformat(spring["start"]).strftime("%A")},
            "spring_holiday": {**holiday, "days_recomputed": holiday_days,
                               "start_weekday": date.fromisoformat(holiday["start"]).strftime("%A")},
        },
        "reservation_timeline": {
            "example_travel_date": iso(travel),
            "example_weekday": travel.strftime("%A"),
            "submit_start": iso(submit_start),
            "submit_end": iso(submit_end),
            "fulfil_start": iso(fulfil_start),
            "fulfil_end": iso(fulfil_end),
            "normal_presale_open": iso(presale_open),
            "transition_start": iso(transition_start),
            "transition_end": iso(transition_end),
            "transition_first_travel_date": iso(first_travel),
            "submit_window_days_inclusive": submit_days,
            "fulfil_window_days_inclusive": fulfil_days,
            "overlap_days_inclusive": overlap_days,
            "days_of_signal_before_first_fulfilment": pre_fulfil_signal_days,
            "request_open_days_before_normal_presale": request_open_before_presale,
            "earliest_confirmation_days_before_normal_presale": earliest_confirm_before_presale,
            "latest_confirmation_days_before_normal_presale": latest_confirm_before_presale,
            "normal_presale_days_including_travel_day": p["presale_days_including_travel_day"],
            "transition_case": {
                "travel_date": iso(first_travel),
                "travel_weekday": first_travel.strftime("%A"),
                "service_start": iso(transition_start),
                "nominal_submit_start_D30": iso(first_travel - timedelta(days=p["submit_start_days_before"])),
                "substantive_submit_start": iso(transition_submit_start),
                "substantive_submit_end": iso(transition_submit_end),
                "nominal_submit_end_D17": iso(transition_nominal_end),
                "transition_period_end": iso(transition_end),
                "submit_window_days_inclusive": (transition_submit_end - transition_submit_start).days + 1,
                "fulfil_start": iso(transition_fulfil_start),
                "fulfil_end": iso(transition_fulfil_end),
                "fulfil_window_days_inclusive": (transition_fulfil_end - transition_fulfil_start).days + 1,
                "overlap_days_inclusive": (transition_overlap_end - transition_overlap_start).days + 1,
                "days_of_signal_before_first_fulfilment": (transition_fulfil_start - transition_submit_start).days,
                "nominal_D30_start_days_unavailable": (transition_submit_start - (first_travel - timedelta(days=p["submit_start_days_before"]))).days,
                "normal_presale_open": iso(transition_presale),
                "earliest_confirmation_days_before_normal_presale": (transition_presale - transition_fulfil_start).days,
                "latest_confirmation_days_before_normal_presale": (transition_presale - transition_fulfil_end).days,
                "note": "过渡期公告称1月1日至6日可预约1月22日及以后车票。主表按过渡期全段（1月1—6日）记；若严格再套常规D-17上限，1月22日的提交截止为1月5日。",
            },
        },
        "capacity_caps": {
            "reservation": {
                "pending_orders_per_account": r["pending_orders_per_account"],
                "preference_items_per_order": r["per_order"]["max_precise"] + r["per_order"]["max_fuzzy"],
                "max_precise_items": res_precise,
                "max_fuzzy_items": res_fuzzy,
                "max_preference_items": res_pref,
                "max_passenger_order_slots": res_pax_slots,
            },
            "waitlist_current_2027_01_01": {
                "pending_orders_per_account": w["pending_orders_per_account"],
                "max_train_date_combinations_per_order": w["per_order"]["max_train_date_combinations"],
                "max_train_date_combinations_per_account": wait_combos,
                "max_travel_date_slots_per_account": wait_dates,
                "max_passenger_order_slots": wait_pax_slots,
                "night_23_to_05_fulfilment_default": w["night_23_to_05_fulfilment_default"],
                "associated_group_max_orders": w["associated_group_max_orders"],
            },
            "waitlist_previous_rule": {
                "pending_orders_per_account": old["pending_orders_per_account"],
                "max_train_date_combinations_per_order": old["per_order"]["max_train_date_combinations"],
                "max_train_date_combinations_per_account": old_combos,
            },
            "waitlist_combination_reduction": {
                "old": old_combos,
                "new": wait_combos,
                "reduction_fraction": round((old_combos - wait_combos) / old_combos, 6),
            },
        },
        "historical_2026": policy["historical_2026"],
        "assertions": [
            "2027 Spring Festival travel is 40 days (Jan 22-Mar 2).",
            "2027 Spring Festival holiday is 9 days (Feb 5-13).",
            "Example travel date Feb 6: reservation submission Jan 7-20, fulfilment Jan 17-21.",
            "Transition example Jan 22: nominal D-30 start Dec 23, 2026 is unavailable; substantive submission Jan 1-6 (6 days), fulfilment Jan 2-6.",
            "Normal 15-day presale opens Jan 23 (inclusive of travel day), two days after the latest reservation result; Jan 22 is between them.",
            "Reservation caps: 3 orders x 5 preference items = 15; 3 x 19 passenger-order slots = 57.",
            "Waitlist after 2027-01-01 optimization: 6 orders x 10 train-date combinations = 60 per account, down from 360.",
        ],
    }
    (DATA / "timeline_checks.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for k, v in out["reservation_timeline"].items():
        print(f"{k}: {v}")
    print(json.dumps(out["capacity_caps"], ensure_ascii=False, indent=2))
    print("TIMELINE / CAPS PRECHECK OK")


if __name__ == "__main__":
    main()
