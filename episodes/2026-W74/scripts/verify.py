"""Independent numerical check for the consumption-tax price-chain model."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "results"


def numerical_checks():
    from scipy.optimize import brentq, minimize_scalar
    import model

    def val(fun, lo, hi):
        r = minimize_scalar(fun, bounds=(lo, hi), method="bounded", options={"xatol": 1e-12})
        assert r.success
        return float(r.x)

    def num(kind, t, c, m, a):
        if kind == "competitive":
            w_old = brentq(lambda w: (1 - t) * w - c, 0, a)
            p_old = w_old + m
            p_new = brentq(lambda p: (1 - t) * p - (c + m), 0, a)
            w_new = c
        elif kind == "manufacturer_monopoly":
            w_old = val(lambda w: -((1 - t) * w - c) * (a - w - m), c / (1 - t), a - m)
            p_old = w_old + m
            w_new = val(lambda w: -(w - c) * (a - (w + m) / (1 - t)), c, (1 - t) * a - m)
            p_new = (w_new + m) / (1 - t)
        else:
            def rold(w): return val(lambda p: -(p - w - m) * (a - p), w + m, a)
            def rnew(w): return val(lambda p: -((1 - t) * p - w - m) * (a - p), (w + m) / (1 - t), a)
            w_old = val(lambda w: -((1 - t) * w - c) * (a - rold(w)), c / (1 - t), a - m)
            p_old = rold(w_old)
            w_new = val(lambda w: -(w - c) * (a - rnew(w)), c, (1 - t) * a - m)
            p_new = rnew(w_new)
        return {"w_old": w_old, "w_new": w_new, "p_old": p_old, "p_new": p_new}

    worst = 0.0
    rows = 0
    for t in (.01, .03, .05, .09, .12, .25, .40):
        for m in (0.0, .5, 2.0, 4.0):
            for kind, fn in model.STRUCTS.items():
                a, c = 100.0, 19.0
                closed = fn(t=t, c=c, m=m, a=a)
                r = num(kind, t, c, m, a)
                err = max(abs(r[k] - closed[k]) for k in r)
                worst = max(worst, err)
                rows += 1
    assert rows == 84 and worst < 1e-5, (rows, worst)
    for kind, fn in model.STRUCTS.items():
        for kw in ({"t": 0.0}, {"m": 0.0}):
            z = fn(**kw)
            assert abs(z["p_new"] - z["p_old"]) < 1e-9
    out = {"cases": rows, "max_abs_error_wan_yuan": worst, "tolerance": 1e-5, "all_passed": True}
    (DATA / "model_verification.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print("model:", out)
    return out


def consistency_checks():
    """Check saved numbers and the sensitivity bounds against the model."""
    import model
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    eq = model.all_equilibria()
    for k, r in eq.items():
        assert abs(summary["market_deltas_yuan"][k] - r["delta_yuan"]) < 1e-9
    assert summary["assumptions"]["a"] == 30.0
    assert summary["sensitivity_assumptions"]["a"] == 100.0
    assert summary["sensitivity_assumptions"]["all_q_positive"] is True
    rows = summary["reference_rates_m2"]
    assert len(rows) == 7
    assert all(r[5] > 0 and r[6] > 0 for r in rows)  # q_old, q_new
    assert abs(summary["grid_max_pct"] - 7.4766355140186835) < 1e-9
    bad = summary["main_a30_out_of_bounds"]
    assert bad["invalid_rows"] == 92 and bad["valid_rows"] == 475
    assert abs(bad["max_valid_percent"] - 3.9953677) < 1e-5
    assert abs(summary["incidence_successive"]["delta_welfare"] + 0.18455678670360243) < 1e-10
    print("consistency: summary, sensitivity (a=100), main-a30 out-of-bounds count=92")


if __name__ == "__main__":
    numerical_checks()
    consistency_checks()
