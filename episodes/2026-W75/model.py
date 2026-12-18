"""Reproducible arithmetic for the 270 K La-Sc-H superconductivity reports.

Only reported temperature and pressure ranges are used.  The isotope exponent is
an order-of-magnitude estimate from rounded press-report values, not a new fit to
raw resistance curves.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parent; DATA=ROOT/"data"; DATA.mkdir(exist_ok=True)

ATM=101325.0
GPA_ATM=1e9/ATM
T_ZERO_C=273.15
T_ROOM_20=293.15
T_ROOM_25=298.15

# The three independent Nature reports, as stated in their abstracts/press.
REPORTS=[
 {"key":"jlu_liu","label":"吉大刘广韬团队","pressure_low_gpa":195.0,"pressure_high_gpa":268.0,
  "onset_low_k":270.0,"onset_high_k":None,"onset_note":">270 K",
  "zero_cool_high_k":262.0,"zero_warm_high_k":287.0,"zero_note":"摘要：降温零电阻最高262K、升温最高287K",
  "structure":"六方 LaSc2H24（理论预测后实验合成，13组样品重复）"},
 {"key":"jlu_huang","label":"吉大黄晓丽团队","pressure_low_gpa":187.0,"pressure_high_gpa":272.0,
  "onset_low_k":270.0,"onset_high_k":None,"onset_note":">270 K（校方新闻写到约273 K）",
  "zero_cool_high_k":236.0,"zero_warm_high_k":None,"zero_note":"摘要：最高零电阻温度约236K",
  "structure":"立方三元 La–Sc–H；上临界场金兹堡–朗道外推约130 T"},
 {"key":"mpsd","label":"马普/中科院等国际团队","pressure_low_gpa":240.0,"pressure_high_gpa":260.0,
  "onset_low_k":258.0,"onset_high_k":267.0,"onset_note":"258–267 K（最高零电阻约243 K）",
  "zero_cool_high_k":243.0,"zero_warm_high_k":None,"zero_note":"起始258–267 K；零电阻最高约243 K",
  "structure":"LaSc2前驱体原位FIB制备与转移，La–Sc–H高压合成"},
]
TH=270.0            # rounded central onset scale from the two >270 K reports
TDROP=72.0           # reported approximate lowering after replacing H with D
MD_MH=2.01410177812/1.00782503223  # deuterium / protium atomic mass ratio


def isotope(TH=TH,drop=TDROP,mass_ratio=MD_MH):
    TD=TH-drop
    alpha=math.log(TH/TD)/math.log(mass_ratio)
    bcs_alpha=.5
    pred_drop=TH*(1-mass_ratio**(-bcs_alpha))
    return {"TH_K":TH,"drop_K":drop,"TD_K":TD,"mass_ratio_D_over_H":mass_ratio,
            "alpha_eff":alpha,"bcs_alpha_harmonic":bcs_alpha,"bcs_predicted_drop_K":pred_drop,
            "ratio_alpha_to_half":alpha/bcs_alpha}


def pressure_atm(p):
    return p*GPA_ATM


def main():
    conversions={
        "k_to_c_offset":T_ZERO_C,
        "270K_celsius":270-T_ZERO_C,
        "273K_celsius":273-T_ZERO_C,
        "room20K":T_ROOM_20,"room25K":T_ROOM_25,
        "gap_to_20C_K":T_ROOM_20-270,"gap_to_25C_K":T_ROOM_25-270,
        "270_over_room25K":270/T_ROOM_25,
        "gpa_to_atm":GPA_ATM,
        "pressure_187GPa_atm":pressure_atm(187),"pressure_195GPa_atm":pressure_atm(195),
        "pressure_272GPa_atm":pressure_atm(272),
        "pressure_range_all_GPa":[187.0,272.0],
        "pressure_range_all_atm":[pressure_atm(187),pressure_atm(272)],
        "mariana_approx_GPa":0.11,
        "pressure_over_mariana_at_187":187/0.11,
        "pressure_over_mariana_at_272":272/0.11,
    }
    iso=isotope(); iso_low=isotope(TH=270); iso_high=isotope(TH=273)
    # Hydrogen isotope substitution changes only the H/D mass in this scaling;
    # using total formula-unit mass would be wrong.  Report range for TH=270/273.
    alpha_min=min(iso_low["alpha_eff"],iso_high["alpha_eff"]); alpha_max=max(iso_low["alpha_eff"],iso_high["alpha_eff"])
    rows=[]
    for r in REPORTS:
        zero=r["zero_cool_high_k"]
        gap=(r["onset_low_k"]-zero) if zero is not None else None
        rows.append({**r,"onset_to_zero_gap_K":gap})
    out={"conversions":conversions,"isotope":iso,"isotope_range_onset270_to273":{"alpha_min":alpha_min,"alpha_max":alpha_max},"reports":rows,
         "notes":["270K arises from rounded onset scale reported as >270K; it is not one universal zero-resistance temperature.",
                  "Isotope alpha uses the reported approximate drop of ~72 K and mass ratio D/H; no uncertainty on 72 K was reported.",
                  "All samples are at high pressure; none of these numbers is ambient-pressure superconductivity."]}
    with (DATA/"reports.csv").open("w",newline="",encoding="utf-8") as f:
        fields=["key","label","pressure_low_gpa","pressure_high_gpa","onset_low_k","onset_high_k","zero_cool_high_k","zero_warm_high_k","structure","zero_note"]
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); [w.writerow({k:r.get(k) for k in fields}) for r in rows]
    (DATA/"summary.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    assert abs(conversions["270K_celsius"]+3.15)<1e-9
    assert abs(conversions["gap_to_25C_K"]-28.15)<1e-9
    assert abs(conversions["pressure_195GPa_atm"]/1e6-1.9246)<.002
    assert abs(iso["alpha_eff"]-.4479556)<.001
    assert 0.4<alpha_min<alpha_max<.5
    print(json.dumps({"conversions":conversions,"isotope":iso,"range":out["isotope_range_onset270_to273"]},ensure_ascii=False,indent=2))
    for r in rows: print(r["label"],r["pressure_low_gpa"],r["pressure_high_gpa"],r["onset_note"],"zero",r["zero_cool_high_k"],r["zero_warm_high_k"])
if __name__=="__main__": main()
