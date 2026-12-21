"""Reproducible arithmetic for DeepSeek 3FS vnext production-cache paper.

Reported inputs are from the official 15-page paper (vnext/docs/3fs_paper.pdf),
read on 2026-12-20.  The two-cost model is a transparent toy explanation of the
reported 57% user-cost reduction, NOT an audited DeepSeek cost model.
"""
from __future__ import annotations
import csv, json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parent; DATA=ROOT/"data"; DATA.mkdir(exist_ok=True)
# Reported (rounded) values
TOKENS_PER_DAY=100e12       # "over 100 trillion tokens per day"
EIB_BYTES=2**60
PIB_BYTES=2**50
TIB_BYTES=2**40
GIB_BYTES=2**30
TOTAL_EIB=1.0
CACHE_PIB=100.0
AVG_READ_TIB=6.3
PEAK_READ_TIB=10.8
AVG_WRITE_GIB=530.0
PEAK_WRITE_GIB=858.0
LATENCY_MS=14.7
CACHE_NODES=300
H_LOW=.95
H_HIGH=.99
S=0.57                      # reported approximate reduction in user cost
C95=1.0; C99=1-S
H_FLASH=.95; H_PRO=.976
TTL_API=2.7; TTL_CHAT=7.7

def relative_cost(h,alpha): return alpha*h+(1-h)

def solve_alpha(c_low=C95,c_high=C99,h_low=H_LOW,h_high=H_HIGH):
    # (high-cost)/(low-cost) = (alpha*hh + 1-hh)/(alpha*hl + 1-hl)
    return ((1-h_low)*c_high-(1-h_high)*c_low)/(h_high*c_low-h_low*c_high)

def main():
    alpha=solve_alpha(); c95=relative_cost(.95,alpha); c99=relative_cost(.99,alpha)
    hit_share95=alpha*.95/c95; miss_share95=(1-.95)/c95
    hit_share99=alpha*.99/c99; miss_share99=(1-.99)/c99
    tokens_s=TOKENS_PER_DAY/86400
    cache_bytes=CACHE_PIB*PIB_BYTES; total_bytes=TOTAL_EIB*EIB_BYTES
    cache_pct=cache_bytes/total_bytes*100
    avg_read_tb=AVG_READ_TIB*TIB_BYTES*86400/1e12
    peak_write=PEAK_WRITE_GIB
    bits={"tokens_per_second":tokens_s,"tokens_per_ms":tokens_s/1000,"tokens_per_hour":TOKENS_PER_DAY/24,
          "EiB_bytes":total_bytes,"TiB_in_EiB":EIB_BYTES/TIB_BYTES,"TB_decimal_in_EiB":EIB_BYTES/1e12,
          "PiB_bytes":PIB_BYTES,"cache_TiB":CACHE_PIB*(PIB_BYTES/TIB_BYTES),
          "cache_TB_decimal":cache_bytes/1e12,"cache_pct_of_total":cache_pct,
          "avg_read_GiB_per_s":AVG_READ_TIB*1024,"peak_read_GiB_per_s":PEAK_READ_TIB*1024,
          "avg_read_TiB_per_day":AVG_READ_TIB*86400,"avg_read_PiB_per_day":AVG_READ_TIB*86400/1024,
          "avg_over_peak":AVG_READ_TIB/PEAK_READ_TIB,"peak_over_avg":PEAK_READ_TIB/AVG_READ_TIB,
          "write_read_avg_ratio":AVG_WRITE_GIB/(AVG_READ_TIB*1024),"nodes":CACHE_NODES,"cache_TiB_per_node":CACHE_PIB*1024/CACHE_NODES,
          "peak_TiB_per_node":PEAK_READ_TIB/CACHE_NODES,"avg_read_GBps":AVG_READ_TIB*TIB_BYTES/1e9,
          "latency_ms":LATENCY_MS,"ttl_api_days":TTL_API,"ttl_chat_days":TTL_CHAT,
          "hit_flash":H_FLASH,"hit_pro":H_PRO,"miss_flash":1-H_FLASH,"miss_pro":1-H_PRO}
    model={"h_low":.95,"h_high":.99,"reported_reduction":S,"alpha_derived":alpha,
           "miss_cost_relative_to_hit":1/alpha,"C95_miss_equiv":c95,"C99_miss_equiv":c99,
           "ratio_C99_C95":c99/c95,"reduction_model":1-c99/c95,
           "hitcost_share_at95":hit_share95,"misscost_share_at95":miss_share95,
           "hitcost_share_at99":hit_share99,"misscost_share_at99":miss_share99,
           "naive_miss_only_reduction":1-(1-.99)/(1-.95),
           "miss_reduction_from95_to99":1-(.01/.05)}
    sens=[]
    for a in [0,.005,.01,alpha,.03,.05,.1,.2]:
        lo=relative_cost(.95,a); hi=relative_cost(.99,a); sens.append({"alpha":a,"C95":lo,"C99":hi,"reduction":1-hi/lo,"hit_share_at95":a*.95/lo})
    # Inverse: for each alpha how high hit rate would deliver a 57% drop starting at 95%
    # target C_target=.43*C95; alpha*h+(1-h)=target => h=(1-target)/(1-alpha)
    inv=[]
    for a in [0,.005,.01,alpha,.03,.05,.1]:
        target=.43*relative_cost(.95,a); h=(1-target)/(1-a)
        inv.append({"alpha":a,"h_for_57pct":h})
    out={"inputs":{"tokens_per_day":TOKENS_PER_DAY,"total_EiB":TOTAL_EIB,"cache_PiB":CACHE_PIB,
                   "avg_read_TiBps":AVG_READ_TIB,"peak_read_TiBps":PEAK_READ_TIB,"avg_write_GiBps":AVG_WRITE_GIB,
                   "peak_write_GiBps":PEAK_WRITE_GIB,"latency_ms":LATENCY_MS,"nodes":CACHE_NODES,
                   "hit_flash_avg":H_FLASH,"hit_pro_avg":H_PRO,"ttl_api_days":TTL_API,"ttl_chat_days":TTL_CHAT},
         "conversions":bits,"cost_model":model,"cost_sensitivity":sens,"hit_for_57pct":inv}
    (DATA/"summary.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    with (DATA/"cost_sensitivity.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(sens[0]));w.writeheader();w.writerows(sens)
    assert abs(c99/c95-.43)<1e-10 and abs(1-c99/c95-S)<1e-10
    assert .019<alpha<.0201 and abs(hit_share95+miss_share95-1)<1e-10
    assert abs(tokens_s-1.1574074074e9)<1 and abs(cache_pct-9.765625)<1e-10
    print(json.dumps({**bits,**model,"alpha_check":alpha},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
