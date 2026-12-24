"""Independent numeric, PDF and media checks for the retirement-paths episode."""
from __future__ import annotations
import json,math,re,subprocess,sys
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from PIL import Image
ROOT=Path(__file__).resolve().parent;DATA=ROOT/"data";S=json.loads((DATA/"summary.json").read_text(encoding="utf-8"))
def numerical_checks():
    for rr in ["0","0.01","0.02","0.03","0.05"]:
        r=float(rr);n=420
        if r==0:fv=1000*n
        else:
            rm=(1+r)**(1/12)-1;fv=1000*((1+rm)**n-1)/rm*(1+rm)
        assert abs(S["deterministic"][rr]["fv"]-fv)<1e-6,(rr,fv,S["deterministic"][rr]["fv"])
    mc=S["monte_carlo"];p=mc["percentiles"]
    assert abs(mc["mean_real_return"]-.03)<1e-15 and abs(mc["sd_real_return"]-.12)<1e-15 and mc["N"]==50000
    assert p["5"]<p["25"]<p["50"]<p["75"]<p["95"]
    assert abs(p["5"]-326643.38)<.1 and abs(p["50"]-667704.87)<.1 and abs(p["95"]-1441072.6)<.1
    # reproduce ruin recursions independently from the published seed and formula
    N=50000;mu=.03;sig=.12;rng=np.random.default_rng(20261222);R=rng.normal(mu,sig,(N,35)).clip(-.80,None);w=np.zeros(N)
    for k in range(35):w=(w+12000)*(1+R[:,k])
    assert abs(np.median(w)-p["50"])<.1
    rd=np.random.default_rng(20261223).normal(mu,sig,(N,35)).clip(-.80,None)
    for m in [1500,2000,2500,3000,4000]:
        bal=w.copy();first=np.full(N,np.inf)
        for k in range(35):
            bal=bal-m*12
            failed=(bal<0)&np.isinf(first);first[failed]=60+k;bal[failed]=0;bal=np.maximum(0,bal)*(1+rd[:,k])
        assert abs((first>=90).mean()-S["drawdown"][str(m)]["success_to90"])<1e-12
        assert abs((first>=95).mean()-S["drawdown"][str(m)]["success_to95"])<1e-12
    # same-market-path leverage checks
    for row in S["sensitivity"]:
        if row["kind"]=="monthly_saving":
            assert row["success_to90_spend3000"]>=.36 and row["success_to90_spend3000"]<=.95
    ms=[r for r in S["sensitivity"] if r["kind"]=="monthly_saving"]
    assert len(ms)==5 and all(a["success_to90_spend3000"]<b["success_to90_spend3000"] for a,b in zip(ms,ms[1:]))
    out={"deterministic_3pct":S["deterministic"]["0.03"]["fv"],"mc_median":p["50"],"survive90_at_3000":S["drawdown"]["3000"]["success_to90"],"all_passed":True}
    (DATA/"verification.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");print("independent",out)
def verify_pdf():
    pdf=ROOT/"output"/"pdf"/"retirement-paths.pdf";t=PdfReader(str(pdf));assert len(t.pages)==6
    x=re.sub(r"\s+","","\n".join(p.extract_text() or "" for p in t.pages))
    for s in ["5.68","59.01%","73.7万","66.77万","36.3%","77岁","43.2%","收益预测"]:assert s in x,s
    for name in ("certainty","forest","drawdown"):assert (ROOT/"figures"/f"{name}.png").stat().st_size>50000
    for name,exp in (("bilibili",(1600,900)),("xhs",(1080,1440)),("douyin",(1080,1920))):
        p=ROOT/"media"/f"{name}-cover.png"
        if p.exists():assert Image.open(p).size==exp
    src=json.loads((DATA/"sources.json").read_text(encoding="utf-8"));assert len(src["sources"])==8
    print("pdf: 6 pages; key strings and assets present")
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
        assert raw.shape==dec.shape and abs(raw-dec).mean()<5,(name,"first frame should have no subtitle",float(abs(raw-dec).mean()))
        stats[name]={"duration_s":round(float(v["duration"]),2),"frames":int(v["nb_frames"]),"width":int(v["width"]),"height":int(v["height"]),"cues":len(cues),"bytes":movie.stat().st_size,"first_cue_s":round(cues[0][0],2)};print(name,stats[name])
    (DATA/"media_verification.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");return True
if __name__=="__main__":
    numerical_checks();verify_pdf()
    if not verify_media():raise SystemExit(2)
    print("ALL VERIFIED")
