"""Retirement accumulation, drawdown paths and sensitivity (illustrative, not advice).

All returns are real (after inflation). The survey is observational; the Monte
Carlo assumptions are teaching parameters, not forecasts of any product.
"""
from __future__ import annotations
import csv,json,math
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent;DATA=ROOT/"data";DATA.mkdir(exist_ok=True)
N=50000;SEED_ACC=20261222;SEED_DEC=20261223;MU=.03;SIG=.12;FLOOR=-.80
def fv_monthly(monthly=1000.,years=35,real=.03):
    n=int(years*12);rm=(1+real)**(1/12)-1
    return monthly*((1+rm)**n-1)/rm*(1+rm) if rm else monthly*n
def depletion_months(pot,monthly,years,real=.03):
    n=int(years*12);rm=(1+real)**(1/12)-1;bal=pot
    for k in range(n):
        bal-=monthly
        if bal<0:return k
        bal*=1+rm
    return None
def acc_sim(mu=MU,sig=SIG,seed=SEED_ACC,years=35,contrib=12000.,N=N):
    rng=np.random.default_rng(seed);r=rng.normal(mu,sig,(N,years)).clip(FLOOR,None);w=np.zeros(N)
    for k in range(years):w=(w+contrib)*(1+r[:,k])
    return w,r
def drawdown(W,monthly,years,rr,start_age=60):
    # rr shape (N,years); withdraw at start of each year, then returns on balance
    annual=monthly*12.;bal=W.copy();first=np.full(len(W),np.inf)
    for k in range(years):
        bal=bal-annual
        failed=(bal<0)&np.isinf(first);first[failed]=start_age+k;bal[failed]=0
        bal=np.maximum(bal,0)*(1+rr[:,k])
    return first
def main():
    det={}
    for rr in [0,.01,.02,.03,.05]:
        fv=fv_monthly(real=rr);det[str(rr)]={"real_return":rr,"fv":float(fv),"principal":420000.}
    # annual MC benchmark has slightly different contribution timing; report both conventions.
    w_acc,acc_r=acc_sim()
    pct=np.percentile(w_acc,[1,5,10,25,50,75,90,95,99])
    acc={"N":N,"mean_real_return":MU,"sd_real_return":SIG,"floor":FLOOR,"years":35,"annual_contribution":12000.,
         "percentiles":{str(k):float(w) for k,w in zip([1,5,10,25,50,75,90,95,99],pct)},"mean_wealth":float(w_acc.mean()),
         "deterministic_annual_3pct":float(sum(12000*1.03**(35-i) for i in range(35))),
         "note":"annual contributions at start of year; iid Normal real returns clipped at -80%; illustrative only"}
    hs=[.12,.10,.08,.06,.04]
    np.savez_compressed(DATA/"paths_sample.npz",w_acc=w_acc[:360].astype("float32"),acc_r=acc_r[:360].astype("float32"))
    # main drawdown, independent return stream
    rr=np.random.default_rng(SEED_DEC).normal(MU,SIG,(N,35)).clip(FLOOR,None)
    np.savez_compressed(DATA/"paths_sample.npz",w_acc=w_acc[:360].astype("float32"),acc_r=acc_r[:360].astype("float32"),dec_r=rr[:360,:35].astype("float32"))
    paths=[];orders={}
    spends=[1500,2000,2500,3000,4000];surv={}
    for m in spends:
        first=drawdown(w_acc,m,35,rr[:,:35]);surv[m]=(first>=90).mean()
        by={age:float((first>=age).mean()) for age in [70,75,80,85,90,95]}
        fails=first[np.isfinite(first)]
        orders[m]={"monthly_withdrawal":m,"annual_withdrawal":m*12,"success_to90":float((first>=90).mean()),"success_to95":float((first>=95).mean()),
                   "median_depletion_age_if_fails":float(np.median(fails)) if len(fails) else None,"first_depletion_percentiles":({str(k):float(v) for k,v in zip([5,25,50,75,95],np.percentile(fails,[5,25,50,75,95]))} if len(fails) else None),"survival_by_age":{str(k):v for k,v in by.items()}}
    # Sensitivity: same market draws; only contribution changes. W scales linearly for same returns.
    sens=[]
    for m in [1000,1250,1500,2000,3000]:
        Wc=w_acc*(m/1000.);first=drawdown(Wc,3000,30,rr[:,:30]);sens.append({"kind":"monthly_saving","value":m,"median_wealth":float(np.median(Wc)),"success_to90_spend3000":float((first>=90).mean()),"expected_shortfall_who_fail_median_age":float(np.median(first[np.isfinite(first)])) if np.isfinite(first).any() else None})
    # starting age: use later parts of same 35-year market, linear contributions again
    for age in [25,30,35]:
        yrs=60-age;w0=12000*np.ones(N)
        # simulate using the corresponding last yrs return columns from the base 35-year matrix
        W=np.zeros(N)
        for k in range(yrs):W=(W+w0[k]*0+12000)*(1+acc_r[:,35-yrs+k])
        first=drawdown(W,3000,30,rr[:,:30]);sens.append({"kind":"start_age","value":age,"median_wealth":float(np.median(W)),"success_to90_spend3000":float((first>=90).mean())})
    # retire at 65: 40 saving years. New draw from same accumulator seed with 40 cols.
    w65,r65=acc_sim(years=40,seed=SEED_ACC)
    first65=drawdown(w65,3000,25,rr[:,:25],start_age=65);sens.append({"kind":"retire_age","value":65,"median_wealth":float(np.median(w65)),"success_to90_spend3000":float((first65>=90).mean()),"saving_years":40,"draw_years":25})
    first60=drawdown(w_acc,3000,30,rr[:,:30]);sens.append({"kind":"retire_age","value":60,"median_wealth":float(np.median(w_acc)),"success_to90_spend3000":float((first60>=90).mean()),"saving_years":35,"draw_years":30})
    # save csvs
    def wr(name,rows):
        with (DATA/name).open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),extrasaction="ignore");w.writeheader();w.writerows(rows)
    wr("deterministic.csv",[{"real_return":k,"fv":v["fv"],"principal":420000.} for k,v in det.items()])
    wr("drawdown_scenarios.csv",[{"monthly_withdrawal":m,"annual_withdrawal":m*12,"success_to90":orders[m]["success_to90"],"success_to95":orders[m]["success_to95"],"median_depletion_age_if_fails":orders[m]["median_depletion_age_if_fails"]} for m in spends])
    wr("sensitivity.csv",sens)
    summary={"survey":{"rri":5.68,"previous":5.49,"scale_max":10,"low_cut":6,"below6_among_nonretired_pct":59.01,"previous_below6_pct":64.88,"general_dimensions":{"responsibility":7.77,"financial_cognition":7.63,"financial_understanding":6.30,"plan_completeness":4.04,"saving_adequacy":3.86,"income_confidence":4.86},"flex_index":5.43,"flex_gap_pct":{"basic_living":22.9,"routine_medical":25.1,"major_illness":41.6,"disability_care":43.2}},
             "deterministic":det,"monte_carlo":acc,"drawdown":orders,"sensitivity":sens,
             "disclaimer":"Monte Carlo parameters are illustrative teaching assumptions, not a forecast or financial advice. Ignores basic pension, medical insurance, housing, taxes, fees, care and other assets; assumes iid returns and fixed real contributions/spending. Ruin probability is model-conditional only."}
    (DATA/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"det":{k:round(v["fv"]) for k,v in det.items()},"acc_mean":acc["mean_wealth"],"acc_pct":acc["percentiles"],"det_annual":acc["deterministic_annual_3pct"],"drawdown":orders,"sens":sens},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
