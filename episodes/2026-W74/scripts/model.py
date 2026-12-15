"""A small price-chain model for the 2026 consumption-tax timing reform.

All prices exclude VAT and include consumption tax. Core calculations use
only the Python standard library. Units in the numerical scenario: price and
per-vehicle cost in 10,000 yuan, quantity in 10,000 vehicles, totals in
100 million yuan.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results"
DATA.mkdir(exist_ok=True)

# Official rates, transcribed from MOF notice 2026 No.31, Article 3(1).
RATES = [(1.0, 0.01), (1.5, 0.03), (2.0, 0.05), (2.5, 0.09), (3.0, 0.12), (4.0, 0.25), (float("inf"), 0.40)]

# Illustrative reference used throughout: old ex-factory price 20, retail price 22, tax 5%.
T, W, P, M = 0.05, 20.0, 22.0, 2.0
C = (1.0 - T) * W
A = 30.0
# The seven-rate sensitivity and the 84-case numerical check use a higher
# demand intercept so that both old and new prices stay below a for every
# combination. The main worked example and welfare section keep A=30.
A_SENS = 100.0


def fixed_price_tax(t=T, w=W, p=P):
    """Tax under old/new rules if w and p are held fixed."""
    old, new = t * w, t * p
    return {"old": old, "new": new, "gap": new - old, "gap_over_old": (new - old) / old,
            "gap_over_price": (new - old) / p, "k": p / w}


def competitive(t=T, c=C, m=M, a=A):
    """Both stages are price-takers; zero economic profit."""
    r = {"p_old": c / (1 - t) + m, "p_new": (c + m) / (1 - t),
         "w_old": c / (1 - t), "w_new": c, "pm_old": 0.0, "pm_new": 0.0,
         "pr_old": 0.0, "pr_new": 0.0}
    return _finish(r, t, a, c, m, "competitive")


def manufacturer_monopoly(t=T, c=C, m=M, a=A):
    """Manufacturer sets w; competitive retail => P=w+m old, P=(w+m)/(1-t) new."""
    r = {"w_old": (a - m) / 2 + c / (2 * (1 - t)),
         "p_old": (a + m) / 2 + c / (2 * (1 - t)),
         "w_new": ((1 - t) * a + c - m) / 2,
         "p_new": a / 2 + (c + m) / (2 * (1 - t))}
    r["pm_old"] = ((1 - t) * r["w_old"] - c) * (a - r["p_old"])
    r["pm_new"] = (r["w_new"] - c) * (a - r["p_new"])
    r["pr_old"] = r["pr_new"] = 0.0
    return _finish(r, t, a, c, m, "manufacturer_monopoly")


def successive_monopoly(t=T, c=C, m=M, a=A):
    """Manufacturer sets w first; retailer then sets P."""
    r = {"w_old": (a - m) / 2 + c / (2 * (1 - t)),
         "p_old": 3 * a / 4 + m / 4 + c / (4 * (1 - t)),
         "w_new": ((1 - t) * a + c - m) / 2,
         "p_new": 3 * a / 4 + (c + m) / (4 * (1 - t))}
    r["pm_old"] = ((1 - t) * r["w_old"] - c) * (a - r["p_old"])
    r["pm_new"] = (r["w_new"] - c) * (a - r["p_new"])
    r["pr_old"] = (r["p_old"] - r["w_old"] - m) * (a - r["p_old"])
    r["pr_new"] = ((1 - t) * r["p_new"] - r["w_new"] - m) * (a - r["p_new"])
    return _finish(r, t, a, c, m, "successive_monopoly")


def _finish(r, t, a, c, m, kind):
    for regime in ("old", "new"):
        r["q_" + regime] = a - r["p_" + regime]
        # Old tax is t*w; new tax is t*P in every structure.
        r["tax_" + regime] = t * (r["w_" + regime] if regime == "old" else r["p_" + regime]) * r["q_" + regime]
    r["delta_p"] = r["p_new"] - r["p_old"]
    r["delta_yuan"] = r["delta_p"] * 10000
    r["delta_pct"] = 100 * r["delta_p"] / r["p_old"]
    r["tax_delta"] = r["tax_new"] - r["tax_old"]
    r["profit_delta_m"] = r["pm_new"] - r["pm_old"]
    r["profit_delta_r"] = r["pr_new"] - r["pr_old"]
    r["cs_old"] = 0.5 * (a - r["p_old"]) * r["q_old"]
    r["cs_new"] = 0.5 * (a - r["p_new"]) * r["q_new"]
    r["welfare_old"] = r["tax_old"] + r["pm_old"] + r["pr_old"] + r["cs_old"]
    r["welfare_new"] = r["tax_new"] + r["pm_new"] + r["pr_new"] + r["cs_new"]
    return r


STRUCTS = {"competitive": competitive, "manufacturer_monopoly": manufacturer_monopoly, "successive_monopoly": successive_monopoly}


def all_equilibria(**kw):
    return {name: fn(**kw) for name, fn in STRUCTS.items()}


def main():
    with (DATA / "tax_gap_grid.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["k", "rate", "gap_over_price_percent"])
        for i in range(601):
            k = 0.75 + 0.60 * i / 600
            for t in (0.01, 0.05, 0.25, 0.40):
                w.writerow([f"{k:.6f}", f"{t:.2f}", f"{100*t*(1-1/k):.8f}"])

    acct = fixed_price_tax()
    assert abs(acct["gap"] - 0.10) < 1e-12 and abs(acct["gap_over_price"] - 0.1 / 22) < 1e-12
    assert abs(acct["gap_over_old"] - 0.10) < 1e-12

    eq = all_equilibria()
    fields = ["model", "w_old", "w_new", "p_old", "p_new", "delta_yuan", "delta_pct", "tax_old", "tax_new", "pm_old", "pm_new", "pr_old", "pr_new", "cs_old", "cs_new", "welfare_old", "welfare_new"]
    with (DATA / "market_comparison.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for key, r in eq.items():
            w.writerow([key] + [f"{r[x]:.10g}" for x in fields[1:]])

    kappas = {"competitive": 1.0, "manufacturer_monopoly": 0.5, "successive_monopoly": 0.25}
    for key, r in eq.items():
        assert abs(r["delta_p"] - kappas[key] * T * M / (1 - T)) < 1e-10
        for regime in ("old", "new"):
            assert abs(C * r["q_" + regime] + M * r["q_" + regime] + r["tax_" + regime] + r["pm_" + regime] + r["pr_" + regime] - r["p_" + regime] * r["q_" + regime]) < 1e-8
        for kw in ({"t": 0.0}, {"m": 0.0}):
            z = STRUCTS[key](**kw)
            assert abs(z["p_new"] - z["p_old"]) < 1e-10
    assert abs(eq["competitive"]["delta_yuan"] - 1052.6315789473683) < 1e-7
    assert abs(eq["manufacturer_monopoly"]["delta_yuan"] - 526.3157894736842) < 1e-7
    assert abs(eq["successive_monopoly"]["delta_yuan"] - 263.1578947368421) < 1e-7

    rows = []
    out_of_bounds_main = 0
    for i in range(81):
        m = 4.0 * i / 80
        for _, t in RATES:
            po = C / (1 - t) + m
            pn = (C + m) / (1 - t)
            qo, qn = A_SENS - po, A_SENS - pn
            assert qo > 0 and qn > 0, (t, m, po, pn, qo, qn)
            rows.append((t, m, A_SENS, po, pn, qo, qn, 100 * (pn - po) / po))
            if A - po <= 0 or A - pn <= 0:
                out_of_bounds_main += 1
    assert len(rows) == 567 and out_of_bounds_main == 92
    with (DATA / "rate_sensitivity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rate", "m", "a", "p_old", "p_new", "q_old", "q_new", "percent"])
        for t, m, a, po, pn, qo, qn, pct in rows:
            w.writerow([f"{t:.5g}", f"{m:.5g}", f"{a:.5g}", f"{po:.8g}", f"{pn:.8g}", f"{qo:.8g}", f"{qn:.8g}", f"{pct:.8g}"])
    # If one kept the main a=30, some high-rate cells would not have positive
    # demand. Record that explicitly instead of silently dropping those cells.
    valid_main = [r for r in rows if A - r[3] > 0 and A - r[4] > 0]
    invalid_main = [r for r in rows if not (A - r[3] > 0 and A - r[4] > 0)]
    assert len(valid_main) == 475 and len(invalid_main) == 92
    max_valid_main = max(valid_main, key=lambda r: r[-1])

    sm = eq["successive_monopoly"]
    summary = {"assumptions": {"t": T, "w": W, "p": P, "m": M, "c": C, "a": A},
               "fixed_price": acct,
               "competitive": {"p_old": eq["competitive"]["p_old"], "p_new": eq["competitive"]["p_new"], "delta_yuan": eq["competitive"]["delta_yuan"], "delta_pct": eq["competitive"]["delta_pct"]},
               "market_deltas_yuan": {k: v["delta_yuan"] for k, v in eq.items()},
               "sensitivity_assumptions": {"a": A_SENS, "c": C, "m_min": 0.0, "m_max": 4.0, "grid_points": 81, "rows": len(rows), "all_q_positive": True},
               "reference_rates_m2": [row for row in rows if abs(row[1] - 2.0) < 1e-9],
               "grid_max_pct": max(r[-1] for r in rows),
               "main_a30_out_of_bounds": {"total_rows": len(rows), "valid_rows": len(valid_main), "invalid_rows": len(invalid_main),
                                           "invalid_rates": {"0.25": 11, "0.4": 81},
                                           "max_valid_percent": max_valid_main[-1], "max_valid_rate": max_valid_main[0], "max_valid_m": max_valid_main[1]},
               "incidence_successive": {"delta_tax": sm["tax_delta"], "delta_profit_m": sm["profit_delta_m"], "delta_profit_r": sm["profit_delta_r"], "delta_cs": sm["cs_new"] - sm["cs_old"], "delta_welfare": sm["welfare_new"] - sm["welfare_old"]}}
    (DATA / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("fixed price:", acct)
    for k, r in eq.items():
        print(k, round(r["p_old"], 4), "->", round(r["p_new"], 4), "delta yuan", round(r["delta_yuan"], 2))
    print("incidence:", {k: round(v, 6) for k, v in summary["incidence_successive"].items()})
    print("max grid pct:", round(summary["grid_max_pct"], 4))


if __name__ == "__main__":
    main()
