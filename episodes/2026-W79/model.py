"""Year-end bonus tax: exact schedules, discontinuities, and the two-route choice map.

Official schedule (2023 No.30, extended through 2027-12-31) and annual comprehensive
income schedule, as reproduced by Beijing Tax Service / official Q&A.
No tax advice: Y is annual comprehensive taxable income AFTER 60,000 basic deduction,
social insurance, special additional deductions etc. It is not gross salary.
"""
from pathlib import Path
import csv,json
import numpy as np
ROOT=Path(__file__).resolve().parent;DATA=ROOT/"data";DATA.mkdir(exist_ok=True)
# annual comprehensive income schedule for residents
AB=[36000,144000,300000,420000,660000,960000]
AR=[.03,.10,.20,.25,.30,.35,.45]
AQ=[0,2520,16920,31920,52920,85920,181920]
# monthly-converted schedule used for separate taxation of the annual one-off bonus
MB=[3000,12000,25000,35000,55000,80000]
MR=[.03,.10,.20,.25,.30,.35,.45]
MQ=[0,210,1410,2660,4410,7160,15160]

def annual_tax(x):
    x=max(0.0,float(x))
    for i,b in enumerate(AB):
        if x<=b:return x*AR[i]-AQ[i]
    return x*AR[-1]-AQ[-1]

def separate_tax(b):
    b=max(0.0,float(b));m=b/12
    for i,h in enumerate(MB):
        if m<=h:return b*MR[i]-MQ[i]
    return b*MR[-1]-MQ[-1]

def combined_tax(y,b): return annual_tax(y+b)
def separate_total(y,b): return annual_tax(y)+separate_tax(b)
def savings_separate(y,b):
    """Positive: separate total lower; negative: combined total lower."""
    return combined_tax(y,b)-separate_total(y,b)
def choice(y,b):
    d=savings_separate(y,b)
    return "separate" if d>1e-8 else ("combined" if d< -1e-8 else "tie")

def wr(name,rows):
    with (DATA/name).open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    # headline example
    ex100=100000.0;m=ex100/12;headline_tax=separate_tax(ex100);headline_net=ex100-headline_tax;headline_rate=headline_tax/ex100
    cl=[]
    for i,g in enumerate([36000,144000,300000,420000,660000,960000]):
        nprev=g-separate_tax(g)
        r=MR[i+1];q=MQ[i+1]
        nnext1=(g+1)*(1-r)+q
        # Net is linear in this bracket: net =(1-r)*B+q; recover when equals net at boundary
        rec=(nprev-q)/(1-r)
        cl.append({"gross_boundary":g,"net_at_boundary":nprev,"tax_at_boundary":separate_tax(g),
                   "net_at_boundary_plus_1":nnext1,"tax_at_boundary_plus_1":separate_tax(g+1),
                   "net_loss_at_plus_1":nprev-nnext1,"tax_jump_for_1_yuan":separate_tax(g+1)-separate_tax(g),
                   "next_rate":r,"next_monthly_quick_deduction":q,"net_recovery_gross":rec,"blind_zone_width":rec-g})
    wr("bonus_cliffs.csv",cl)
    # curve data for figures and exact points
    curve=[]
    for b in range(0,200001,50):
        t=separate_tax(b);curve.append({"bonus":b,"separate_tax":t,"separate_net":b-t,"effective_tax_rate":t/b if b else 0})
    wr("bonus_separate_curve.csv",curve)
    # headline choice map for fixed B=100000 and varying Y
    by=[]
    for y in list(range(0,60001,1000))+[80000,100000,150000,200000,300000,500000]:
        by.append({"other_taxable_Y":y,"tax_without_bonus":annual_tax(y),"separate_tax_on_bonus_B100k":separate_tax(100000),
                   "separate_total":separate_total(y,100000),"combined_total":combined_tax(y,100000),
                   "combined_extra_vs_no_bonus":combined_tax(y,100000)-annual_tax(y),"separate_savings_positive":savings_separate(y,100000),"choice":choice(y,100000)})
    wr("choice_B100k.csv",by)
    # exact representative examples: some cross a cliff and change optimal route
    ex=[]
    for y,b,label in [(0,100000,"headline"),(20000,100000,"hot article example"),(33000,100000,"break-even"),(40000,100000,"higher Y"),
                      (20000,36000,"at first cliff"),(20000,36001,"one yuan above cliff"),(0,36000,"zero Y at cliff"),(0,36001,"zero Y just above"),
                      (120000,100000,"higher income"),(120000,160000,"higher income in blind zone"),(120000,300000,"higher income above blind zone")]:
        ex.append({"label":label,"Y":y,"B":b,"tax_no_bonus":annual_tax(y),"separate_bonus_tax":separate_tax(b),"separate_total":separate_total(y,b),"combined_total":combined_tax(y,b),"choice":choice(y,b),"savings_vs_other":abs(savings_separate(y,b))})
    wr("examples.csv",ex)
    # Grid for a choice heatmap: savings = separate_total - combined_total.
    # Positive: separate lower. Negative: combined lower.
    grid=[]
    for y in range(0,300001,2500):
        for b in range(0,200001,2500):
            grid.append((y,b,savings_separate(y,b)))
    with (DATA/"choice_grid.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["Y","B","separate_savings_vs_combined"]);w.writerows((y,b,round(v,4)) for y,b,v in grid)
    # dense check of B=100k: where choice flips
    ys=np.arange(0,300001,1.0);sv=np.array([savings_separate(y,100000) for y in ys])
    changes=[]
    for i in range(1,len(ys)):
        if np.sign(sv[i])!=np.sign(sv[i-1]):changes.append({"Y_around":float(ys[i]),"before":float(sv[i-1]),"after":float(sv[i])})
    # Also check whether combined total's marginal net bonus is monotone: no downward jumps
    combnet=[20000+b-combined_tax(20000,b) for b in range(30000,150001)]
    assert all(combnet[i]>=combnet[i-1] for i in range(1,len(combnet)))
    summary={
      "policy_period":"official separate-or-combine policy through 2027-12-31",
      "headline":{"B":100000,"monthly_equivalent":m,"monthly_rate":.10,"monthly_quick_deduction":210,"tax":headline_tax,"net":headline_net,"effective_tax_rate":headline_rate},
      "first_cliff":{"B_lo":36000,"B_hi":36001,"net_lo":36000-separate_tax(36000),"net_hi":36001-separate_tax(36001),"net_loss":36000-separate_tax(36000)-(36001-separate_tax(36001)),"blind_zone":[36000,cl[0]["net_recovery_gross"]],"width":cl[0]["blind_zone_width"]},
      "cliffs":cl,
      "choice_B100k":{"combined_better_for_Y_below":33000,"separate_better_for_Y_above":33000,"dense_sign_changes":changes,
        "Y20000":{"combined_total":combined_tax(20000,100000),"separate_total":separate_total(20000,100000),"combined_saves":savings_separate(20000,100000)},
        "Y0":{"combined_total":combined_tax(0,100000),"separate_total":separate_total(0,100000),"combined_saves":savings_separate(0,100000)}},
      "method_example_at_Y20000":{"B36000":{"combined_total":combined_tax(20000,36000),"separate_total":separate_total(20000,36000),"choice":choice(20000,36000)},
                                   "B36001":{"combined_total":combined_tax(20000,36001),"separate_total":separate_total(20000,36001),"choice":choice(20000,36001)}},
      "notes":["Annual comprehensive taxable income Y is after basic deduction 60,000, social insurance and special additional/other deductions. Never call it gross salary.",
        "Tax amounts are central illustrative calculations for a resident individual with one qualifying annual one-time bonus; not individual tax advice.",
        "Separate tax can be used once per tax year. Eligibility, withholding and annual reconciliation options depend on official rules and tax authority.",
        "Blind zone exists in separately computed bonus net; combined schedule is continuous. The optimal choice map is not monotone in B because cliffs create pockets where combined becomes cheaper again."]}
    (DATA/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"headline":summary["headline"],"first_cliff":summary["first_cliff"],"choice_B100k":summary["choice_B100k"],"method_flip":summary["method_example_at_Y20000"]},ensure_ascii=False,indent=2))
    assert abs(headline_tax-9790)<1e-9 and abs(headline_net-90210)<1e-9
    assert abs(36000-separate_tax(36000)-(34920))<1e-9
    assert abs(36001-separate_tax(36001)-32610.9)<1e-9
    assert len(cl)==6
if __name__=="__main__":main()
