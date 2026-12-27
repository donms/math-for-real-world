"""Illustrative queueing model for the Shanghai ride-hailing supply-shock episode.

This is NOT a calibrated model of Shanghai dispatch. It is a transparent stress
probe: what can a 11.1-14.4% reduction in effective capacity do to pickup waits
under different load and patience assumptions?

Model: M/M/c queue. c identical "dispatch slots" (cars available for a cycle),
Poisson arrivals rate lambda, exponential service time mean 1/mu. For the
abandonment variant, queued riders also have Exp(theta) patience. The model
measures time until assignment starts (queue wait), not GPS pickup ETA.
"""
from __future__ import annotations
import heapq,json,math,random,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data";DATA.mkdir(exist_ok=True)
SEED=12272026
C0=100
MU=1/30
RHO0=.834119958877831
LAM=C0*MU*RHO0
DAYS={"2026-12-20":.111,"2026-12-21":.144,"2026-12-22":.116}
AVG_DROP=.1236667 # mean of the three reported day-over-day declines
FIXED_TRAVEL=11.608554935859482  # illustrative decomposition to match baseline 11.7 min total pickup
# NOTE: a "slot" is a stylized parallel-server unit; not one physical car and
# c=100 is NOT Shanghai's fleet count. See report for calibration caveats.

def erlang_c(c,rho):
    if rho>=1:return None
    a=c*rho
    logterms=[k*math.log(a)-math.lgamma(k+1) for k in range(c)]
    m=max(logterms)
    last=logterms[-1]+math.log(a)-math.log(c)-math.log(1-rho)
    return math.exp(last-m)/(sum(math.exp(x-m) for x in logterms)+math.exp(last-m))

def analytical(c,lam,mu,rho=None):
    if rho is None:rho=lam/(c*mu)
    C=erlang_c(c,rho)
    if C is None:return {"rho":rho,"erlang_c":None,"wq_min":None}
    return {"rho":rho,"erlang_c":C,"wq_min":C/(c*mu-lam),"p_gt_15":C*math.exp(-(c*mu-lam)*15)}

def mc_no_abandon(c,lam,mu,T=90000,warm=15000,seed=SEED):
    """Event simulation of M/M/c FCFS. Gives Monte Carlo mean waiting time."""
    rng=random.Random(seed);avail=[0.0]*c;t=0.0
    n=0;w=0.0;w2=0.0;gt15q=0;gt30q=0;gt15t=0;gt30t=0;arrivals=0;maxw=0.0
    while True:
        t+=rng.expovariate(lam)
        if t>T:break
        free=heapq.heappop(avail);wait=max(0.0,free-t);start=max(t,free)
        heapq.heappush(avail,start+rng.expovariate(mu))
        if t>warm:
            n+=1;w+=wait;w2+=wait*wait;gt15q+=wait>15;gt30q+=wait>30;gt15t+=wait+FIXED_TRAVEL>15;gt30t+=wait+FIXED_TRAVEL>30;arrivals+=1
            if wait>maxw:maxw=wait
    mean=w/n;var=max(0,w2/n-mean*mean)
    return {"n":n,"mean_min":mean,"se_min":math.sqrt(var/n),"p_queue_gt15":gt15q/n,"p_queue_gt30":gt30q/n,"p_total_gt15":gt15t/n,"p_total_gt30":gt30t/n,"max_min":maxw}

def mc_abandon(c,lam,mu,patience_mean=None,T=120000,warm=30000,seed=SEED):
    """M/M/c+M via event heap. idle count + FIFO waiting dict.

    Arrival type 0; service completion 1; abandonment 2. At equal timestamps,
    completion is processed before abandonment; then the earliest still-live
    waiter is checked. Good enough for a transparent stress probe.
    """
    rng=random.Random(seed);waiting={};uid=0;nxt_id=1;free=c;next_arr=rng.expovariate(lam);events=[(next_arr,0,0)]
    after=[];served_after=0;ab_after=0;arr_after=0;wsum=0.0;w2=0.0;abw=0.0;gt15=0;qarea=0.0;last_t=0.0
    def push_service(t):heapq.heappush(events,(t+rng.expovariate(mu),1,0))
    while events:
        t,typ,uid=heapq.heappop(events)
        if t>T and not waiting and free==c:break
        if t>warm and last_t<T:
            qarea+=len(waiting)*(min(t,T)-max(last_t,warm))
        last_t=t
        if typ==0:
            if t>T:continue
            if free>0:
                free-=1;push_service(t)
                if t>warm:served_after+=1;arr_after+=1
            else:
                if t>warm:arr_after+=1
                uid=nxt_id;nxt_id+=1;waiting[uid]=t
                deadline=t+(rng.expovariate(1/patience_mean) if patience_mean else float("inf"))
                waiting[uid]=[t,deadline]
                if patience_mean:heapq.heappush(events,(deadline,2,uid))
            next_arr=t+rng.expovariate(lam);heapq.heappush(events,(next_arr,0,0))
        elif typ==1:
            free+=1
            # drop expired heads; all waiters FIFO
            while waiting:
                wid,val=next(iter(waiting.items()));arr,dl=val
                del waiting[wid]
                if dl<t:
                    if t>warm:ab_after+=1;abw+=dl-arr
                    continue
                free-=1;ww=t-arr
                push_service(t)
                if t>warm and arr>warm:
                    served_after+=1;wsum+=ww;w2+=ww*ww;gt15+=ww>15
                break
        else:
            val=waiting.pop(uid,None)
            if val is not None and t>warm and val[0]>warm:
                ab_after+=1;abw+=t-val[0]
    n=served_after+ab_after
    mean=wsum/served_after if served_after else 0
    var=max(0,w2/max(1,served_after)-mean*mean)
    return {"n_arrivals":n,"served":served_after,"abandoned":ab_after,"served_share":served_after/n if n else None,"abandon_rate":ab_after/n if n else None,"served_mean_wait":mean,"served_se":math.sqrt(var/max(1,served_after))/math.sqrt(max(1,served_after)),"p_served_gt15":gt15/served_after if served_after else None,"abandon_mean_waited":abw/ab_after if ab_after else None,"mean_waiting_count":qarea/(T-warm)}

def main():
    out={"note":"Illustrative M/M/c model only; c=100 is a stylized equivalent parallel pool, not Shanghai fleet; mu=1/30min, rho0=.83412 and fixed travel=11.6086min chosen illustratively to make baseline total pickup 11.7min and after average-drop total 14.976min. All values model outputs, not observed Shanghai waits except baseline 11.7 is official implied.","params":{"c0":C0,"mu":MU,"lambda":LAM,"rho0":RHO0,"fixed_travel_min":FIXED_TRAVEL,"days":DAYS,"avg_drop":AVG_DROP},"analytic":{},"montecarlo_no_abandon":{},"abandonment":{}}
    # Erlang-C curve for a supply cut of 11.6%, 12.36%, 14.4% vs baseline.
    out["analytic"]["curve"]=[]
    for rho in [.40,.50,.60,.70,.75,.80,.82,.85,.87]:
        row={"rho0":rho}
        lam_hyp=C0*MU*rho
        for d in [.0,.111,.144,AVG_DROP]:
            c_hyp=C0 if d==0 else round(C0*(1-d))
            row[str(d)]=analytical(c_hyp,lam_hyp,MU)
        out["analytic"]["curve"].append(row)
    # Report the nominal stylized calibration scenario: 100 -> 89/86/88 servers.
    out["analytic"]["nominal_day_scenarios"]={}
    for day,d in DAYS.items():
        c=round(C0*(1-d));a=analytical(c,LAM,MU);a["capacity_drop"]=1-c/C0;a["day"]=day;a["c_after"]=c;a["total_pickup_with_fixed_travel_min"]=a["wq_min"]+FIXED_TRAVEL
        out["analytic"]["nominal_day_scenarios"][day]=a
    a0=analytical(C0,LAM,MU);a0["total_pickup_with_fixed_travel_min"]=a0["wq_min"]+FIXED_TRAVEL
    out["analytic"]["baseline"]=a0
    out["peak_scenarios"]=[]
    for mult in [.80,.90,1.0,1.05,1.10,1.15,1.20]:
        lam_peak=LAM*mult
        b=analytical(C0,lam_peak,MU)
        a=analytical(round(C0*(1-AVG_DROP)),lam_peak,MU)
        def fmt(z):
            return {"rho":z["rho"],"stable":z["rho"]<1,"wq_min":z["wq_min"],"total_pickup_max_mean":(None if z["wq_min"] is None else z["wq_min"]+FIXED_TRAVEL)}
        out["peak_scenarios"].append({"demand_multiplier":mult,"baseline":fmt(b),"after_avg_drop":{"rho":a["rho"],"stable":a["rho"]<1,"wq_min":a["wq_min"],"total_pickup_max_mean":(None if a["wq_min"] is None else a["wq_min"]+FIXED_TRAVEL)}})
    # Monte Carlo: enough events to check Erlang-C mean/tails. 5 independent seeds/scenario.
    for label,d in [("baseline",0),("drop_11.1",.111),("drop_11.6",.116),("drop_14.4",.144),("drop_avg12.36",AVG_DROP)]:
        c=C0 if d==0 else round(C0*(1-d));rows=[mc_no_abandon(c,LAM,MU,seed=SEED+i*991) for i in range(5)]
        mean=statistics.mean(x["mean_min"] for x in rows);se=statistics.stdev(x["mean_min"] for x in rows)/math.sqrt(len(rows))
        out["montecarlo_no_abandon"][label]={"c":c,"rho":LAM/(c*MU),"mean_min":mean,"between_seed_se":se,"per_seed":[x["mean_min"] for x in rows],"p_queue_gt15":statistics.mean(x["p_queue_gt15"] for x in rows),"p_queue_gt30":statistics.mean(x["p_queue_gt30"] for x in rows),"p_total_gt15":statistics.mean(x["p_total_gt15"] for x in rows),"p_total_gt30":statistics.mean(x["p_total_gt30"] for x in rows),"analytic_wq_min":analytical(c,LAM,MU)["wq_min"],"analytic_total_mean":analytical(c,LAM,MU)["wq_min"]+FIXED_TRAVEL,"analytic_total_gt15":next(math.exp(-(c*MU-LAM)*(15-FIXED_TRAVEL)) for _ in [0])*analytical(c,LAM,MU)["erlang_c"],"analytic_total_gt30":next(math.exp(-(c*MU-LAM)*(30-FIXED_TRAVEL)) for _ in [0])*analytical(c,LAM,MU)["erlang_c"]}
        print("noab",label,round(mean,3),round(se,3),flush=True)
    # With abandonment: sensitivity to patience mean. Test baseline and two cuts.
    for patience in [5,10,20]:
        for label,d in [("baseline",0),("drop_11.6",.116),("drop_14.4",.144)]:
            c=C0 if d==0 else round(C0*(1-d));rows=[mc_abandon(c,LAM,MU,patience,seed=SEED+i*313) for i in range(3)]
            out["abandonment"][f"patience_mean{patience}_{label}"]={"c":c,"rho":LAM/(c*MU),"patience_mean_min":patience,"served_share":statistics.mean(x["served_share"] for x in rows),"abandon_rate":statistics.mean(x["abandon_rate"] for x in rows),"served_mean_wait":statistics.mean(x["served_mean_wait"] for x in rows),"p_served_gt15":statistics.mean(x["p_served_gt15"] for x in rows),"abandon_mean_waited":statistics.mean(x["abandon_mean_waited"] for x in rows),"between_seed_servedmean":statistics.stdev(x["served_mean_wait"] for x in rows) if len(rows)>1 else 0,"rows":rows}
            print("abandon",patience,label,out["abandonment"][f"patience_mean{patience}_{label}"]["served_mean_wait"],out["abandonment"][f"patience_mean{patience}_{label}"]["abandon_rate"],flush=True)
    # Analytic factor (no abandonment) for clean table vs rho.
    out["analytic"]["ratio_drop1236_by_rho"]={}
    for rho in [.40,.50,.60,.70,.75,.80,.82,.85,.87]:
        C0_=C0
        a=analytical(C0_,C0_*MU*rho,MU)
        c=round(C0*(1-AVG_DROP));b=analytical(c,C0_*MU*rho,MU)
        if a.get("wq_min") and b.get("wq_min"):
            out["analytic"]["ratio_drop1236_by_rho"][str(rho)]={"before":a["wq_min"],"after":b["wq_min"],"ratio":b["wq_min"]/a["wq_min"]}
    (DATA/"model_results.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({"baseline":out["analytic"]["baseline"],"days":out["analytic"]["nominal_day_scenarios"],"peaks":out["peak_scenarios"]},ensure_ascii=False,indent=2))
if __name__=="__main__":main()
