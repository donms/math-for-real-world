"""Independent checks for the Shanghai ride-hailing queueing episode."""
from __future__ import annotations
import json,math,re,subprocess,sys
from pathlib import Path
import numpy as np
from PIL import Image
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parent;DATA=ROOT/"data"
R=json.loads((DATA/"model_results.json").read_text(encoding="utf-8"))

def erlang_c(c,rho):
    """Independent log-form Erlang-C; None for unstable load."""
    if rho>=1:return None
    a=c*rho
    logs=[k*math.log(a)-math.lgamma(k+1) for k in range(c)]
    m=max(logs)
    tail=logs[-1]+math.log(a/c)-math.log(1-rho)
    return math.exp(tail-m)/(sum(math.exp(x-m) for x in logs)+math.exp(tail-m))

def analytic(c,lam,mu):
    rho=lam/(c*mu);C=erlang_c(c,rho)
    if C is None:return rho,None
    return rho,C/(c*mu-lam)

def numerical_checks():
    P=R["params"];c=P["c0"];mu=P["mu"];lam=P["lambda"];rho0=P["rho0"];fixed=P["fixed_travel_min"]
    assert c==100 and abs(mu-1/30)<1e-15 and abs(lam/(c*mu)-rho0)<1e-12
    # Simple M/M/1 demonstration: rho .8 -> .9 is Wq x2.25, not x1.1 or x1.125.
    wq_m1=lambda r:r/(1-r)
    assert abs(wq_m1(.9)/wq_m1(.8)-2.25)<1e-12
    # Erlang-C independent reproduce: baseline and main scenarios.
    rho,C=erlang_c(c,rho0),erlang_c(c,rho0);w=C/(c*mu-lam)
    assert abs(w-.0914450641405178)<1e-10 and abs(R["analytic"]["baseline"]["wq_min"]-w)<1e-12
    tol={"2026-12-20":89,"2026-12-21":86,"2026-12-22":88}
    for day,cc in tol.items():
        rec=R["analytic"]["nominal_day_scenarios"][day];assert rec["c_after"]==cc
        rr,ww=analytic(cc,lam,mu);assert abs(rec["rho"]-rr)<1e-12 and abs(rec["wq_min"]-ww)<1e-12
        assert abs(rec["total_pickup_with_fixed_travel_min"]-(ww+fixed))<1e-12
    # Calibration statement: baseline total ≈ official implied 15/1.28; avg cut total ≈15; ratio ≈1.28.
    assert abs(R["analytic"]["baseline"]["total_pickup_with_fixed_travel_min"]-11.7)<1e-12
    assert abs((15/1.28)-11.71875)<1e-12
    avg=R["analytic"]["nominal_day_scenarios"]["2026-12-22"]
    assert abs(avg["total_pickup_with_fixed_travel_min"]-15)<.03 and abs(avg["total_pickup_with_fixed_travel_min"]/11.7-1.28)<.002
    # Monte Carlo is a sanity check against analytic M/M/c, within 8% on means (heavy tail).
    for key in ["baseline","drop_11.1","drop_11.6","drop_14.4","drop_avg12.36"]:
        m=R["montecarlo_no_abandon"][key];assert abs(m["mean_min"]/m["analytic_wq_min"]-1)<.08,(key,m["mean_min"],m["analytic_wq_min"])
    # Tail probability is an independent calculation from the same Erlang-C formula.
    for key in ["baseline","drop_11.1","drop_11.6","drop_14.4","drop_avg12.36"]:
        m=R["montecarlo_no_abandon"][key];C=erlang_c(m["c"],m["rho"])
        for t in (15,30):
            p=C*math.exp(-(m["c"]*mu-lam)*(t-fixed));assert abs(p-m[f"analytic_total_gt{t}"])<1e-12
        assert 0<=m["p_total_gt30"]<=m["p_total_gt15"]<=1
    # Illustrative tails: average rises 28%, P(total>15) goes 0.77%→32.2%.
    assert R["montecarlo_no_abandon"]["baseline"]["p_total_gt15"]<.01
    assert R["montecarlo_no_abandon"]["drop_avg12.36"]["p_total_gt15"]>.3
    assert R["montecarlo_no_abandon"]["drop_14.4"]["p_total_gt15"]>.5
    # Peak: demand×1.1, baseline stable .918; post-cut >1.043 overloaded.
    peak={round(p["demand_multiplier"],2):p for p in R["peak_scenarios"]}
    pa=peak[1.0];pb=peak[1.1]
    assert abs(pa["baseline"]["rho"]-rho0)<1e-12 and pa["after_avg_drop"]["stable"]
    assert abs(pa["after_avg_drop"]["rho"]-rho0*100/88)<1e-12
    assert abs(pb["baseline"]["rho"]-rho0*1.1)<1e-12 and pb["baseline"]["stable"]
    assert abs(pb["after_avg_drop"]["rho"]-rho0*100/88*1.1)<1e-12 and not pb["after_avg_drop"]["stable"]
    assert pb["after_avg_drop"]["wq_min"] is None
    assert R["montecarlo_no_abandon"]["drop_avg12.36"]["between_seed_se"]>0
    out={"illustrative_only":True,"E_Wq_check_min":w,"S_total_after_avg_min":avg["total_pickup_with_fixed_travel_min"],"avg_ratio_vs_base":avg["total_pickup_with_fixed_travel_min"]/11.7,"p_total_gt15":{"baseline":R["montecarlo_no_abandon"]["baseline"]["p_total_gt15"],"drop_avg":R["montecarlo_no_abandon"]["drop_avg12.36"]["p_total_gt15"]},"peak_1_1":{"baseline_rho":pb["baseline"]["rho"],"after_rho":pb["after_avg_drop"]["rho"],"after_stable":False},"all_passed":True}
    (DATA/"verification.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("independent queueing checks",out)

def text_pdf_checks():
    z=(ROOT/"zhihu.md").read_text(encoding="utf-8")
    assert len(re.findall(r"[\u4e00-\u9fff]",z))>3500,(len(re.findall(r"[\u4e00-\u9fff]",z)))
    for s in ["少了一成","11.1%","14.4%","15分钟","28%","97%","排队非线性","长尾","影子替代","示意模型","不是上海真实系统识别","货拉拉"]:assert s in z,s
    for bad in ["DeekMind","三万六时","反省"]:assert bad not in z
    for i,l in enumerate(z.splitlines(),1):assert l.count("**")%2==0,(i,l[:50])
    pdf=ROOT/"output"/"pdf"/"shanghai-ridehailing-queue.pdf";r=PdfReader(str(pdf));assert len(r.pages)==6
    x=re.sub(r"\s+","","\n".join(p.extract_text() or "" for p in r.pages))
    for s in ["少了一成运力","在线网约车","11.1%","14.4%","15分钟","28%","97%","0.8%","32.2%","Erlang-C","M/M/c","长尾","货拉拉","影子替代","示意","不是上海实际"]:
        assert s in x,s
    assert "\x00" not in x and "**" not in x
    src=json.loads((DATA/"sources.json").read_text(encoding="utf-8"));assert len(src["sources"])==10
    assert all(s["url"].startswith("https://") for s in src["sources"])
    for nm,sz in [("wait_amplification",(1500,950)),("tail_ccdf",(1500,760)),("peak_load",(1500,760))]:
        p=ROOT/"figures"/f"{nm}.png";assert Image.open(p).size==sz and p.stat().st_size>100000
    for nm,sz in [("bilibili",(1600,900)),("xhs",(1080,1440)),("douyin",(1080,1920))]:
        p=ROOT/"media"/f"{nm}-cover.png"
        if p.exists(): assert Image.open(p).size==sz
    # Douyin asks for separate 3:4 and 4:3 slots; the v1 9:16 poster alone gets cropped.
    vp=ROOT/"media"/"douyin-cover-3x4.png";hp=ROOT/"media"/"douyin-cover-4x3.png"
    if vp.exists() and hp.exists():
        vc=Image.open(vp);hc=Image.open(hp)
        assert vc.size==(1080,1440) and list(vc.getdata())==list(Image.open(ROOT/"media"/"xhs-cover.png").getdata())
        assert hc.size==(1200,900) and list(hc.getdata())==list(Image.open(ROOT/"media"/"bilibili-cover.png").crop((200,0,1400,900)).getdata())
    # scripts: all spoken numerals are Chinese words; no latin digits in narration fields
    for nm,n in [("bilibili",9),("xhs",7),("douyin",6)]:
        sp=ROOT/"scripts"/f"{nm}.txt"
        if not sp.exists(): continue
        ls=sp.read_text(encoding="utf-8").splitlines();assert len(ls)==n
        for l in ls:
            parts=l.split("|");assert len(parts)==4
            assert not re.search(r"[0-9]",parts[-1]),(nm,parts[-1][:80])
    for p in [ROOT/"model.py",ROOT/"paper.py",ROOT/"movie.py",ROOT/"verify.py"]:
        if p.exists(): assert p.stat().st_size>1000
    print("prose/PDF: six pages; official figures and caveats, three original figures verified; local covers and script numerals checked where present")

def stamp(t):
    h,m,sms=t.split(":");s,ms=sms.split(",");return ((int(h)*60+int(m))*60+int(s))*1000+int(ms)
def parse_srt(path):
    out=[];blocks=re.split(r"\n\s*\n",path.read_text(encoding="utf-8").strip())
    for i,b in enumerate(blocks,1):
        ls=b.splitlines();assert int(ls[0])==i;a,z=ls[1].split(" --> ");out.append((stamp(a)/1000,stamp(z)/1000,"\n".join(ls[2:])))
    return out

def verify_media():
    names=["bilibili","xhs","douyin"];exp={"bilibili":(1280,720),"xhs":(720,1280),"douyin":(720,1280)};stats={}
    for name in names:
        movie=ROOT/"media"/f"{name}.mp4"
        if not movie.exists():print("media missing",movie.name);return False
        pr=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=codec_name,width,height,duration,nb_frames,r_frame_rate","-of","json",str(movie)]))
        v=next(x for x in pr["streams"] if x["codec_name"]=="h264");a=next(x for x in pr["streams"] if x["codec_name"]=="aac")
        assert (int(v["width"]),int(v["height"]))==exp[name];assert v["r_frame_rate"]=="20/1";assert int(v["nb_frames"])==round(float(v["duration"])*20);assert abs(float(a["duration"])-float(v["duration"]))<.1
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(movie),"-f","null","-"],check=True)
        lines=(ROOT/"scripts"/f"{name}.txt").read_text(encoding="utf-8").splitlines();cues=parse_srt(ROOT/"media"/f"{name}.srt")
        for x,y in zip(cues,cues[1:]):assert x[1]<=y[0]+1e-9
        cat="".join(l.split("|")[3] for l in lines);assert "".join(c[2] for c in cues)==cat,(name,"srt mismatch")
        assert cues[0][0]>=.10;gaps=[b[0]-a[1] for a,b in zip(cues,cues[1:]) if b[0]-a[1]>.20];assert len(gaps)>=len(lines)-1
        first=ROOT/"tmp"/f"first-{name}.png";subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(movie),"-frames:v","1",str(first)],check=True)
        if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
        import movie as renderer
        dec=np.asarray(Image.open(first).convert("RGB")).astype("int16");raw=np.asarray(renderer.frame(int(v["width"]),int(v["height"]),lines[0].split("|"),0.0,0.0,"",0.0)).astype("int16")
        assert raw.shape==dec.shape and abs(raw-dec).mean()<5,(name,"first frame mismatch",float(abs(raw-dec).mean()))
        stats[name]={"duration_s":round(float(v["duration"]),2),"frames":int(v["nb_frames"]),"width":int(v["width"]),"height":int(v["height"]),"cues":len(cues),"bytes":movie.stat().st_size,"first_cue_s":round(cues[0][0],2)};print(name,stats[name])
        # content spot checks in rendered subtitle
        sub="".join(c[2] for c in cues)
        for s in ["在线网约车","平均接驾","十五分钟","长尾"]:assert s in sub,(name,s)
    (DATA/"media_verification.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");return True

if __name__=="__main__":
    numerical_checks();text_pdf_checks()
    if not verify_media():raise SystemExit(2)
    print("ALL VERIFIED")
