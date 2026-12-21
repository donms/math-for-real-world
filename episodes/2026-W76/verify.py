"""Independent checks for the DeepSeek 3FS cache-economics episode."""
from __future__ import annotations
import json, math, re, subprocess
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from PIL import Image
ROOT=Path(__file__).resolve().parent; DATA=ROOT/"data"; S=json.loads((DATA/"summary.json").read_text(encoding="utf-8"))

def numerical_checks():
    from scipy.optimize import brentq
    import model as m
    C=lambda h,a: a*h+(1-h)
    a=brentq(lambda a:C(.99,a)/C(.95,a)-.43,0,.5,xtol=1e-14)
    assert abs(a-S["cost_model"]["alpha_derived"])<1e-11
    assert abs((1-C(.99,a)/C(.95,a))-.57)<1e-10
    assert abs(100/(1024)-S["conversions"]["cache_pct_of_total"]/100)<1e-15
    assert abs(100e12/86400-S["conversions"]["tokens_per_second"])<1e-5
    assert abs(1*2**60/1e12-S["conversions"]["TB_decimal_in_EiB"])<1e-5
    assert abs(6.3*86400/1024-S["conversions"]["avg_read_PiB_per_day"])<1e-9
    assert abs(6.3/10.8-S["conversions"]["avg_over_peak"])<1e-12
    assert abs((.05-.01)/.05-.8)<1e-15 and abs((1-.43)/1-.57)<1e-15
    out={"scipy_alpha":a,"C95_normalised":C(.95,a),"C99_normalised":C(.99,a),"cost_ratio":C(.99,a)/C(.95,a),"miss_share_at95":(.05)/C(.95,a),"miss_share_at99":.01/C(.99,a),"all_passed":True}
    (DATA/"verification.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print("independent",out)

def verify_pdf():
    pdf=ROOT/"output"/"pdf"/"deepseek-3fs.pdf"; t=PdfReader(str(pdf)); assert len(t.pages)==6
    x=re.sub(r"\s+","","\n".join(p.extract_text() or "" for p in t.pages))
    for s in ["100万亿Token","11.57亿","0.019776","57%","100PiB","1EiB","α"]: assert s in x,s
    for name in ("scale","cost","sensitivity"): assert (ROOT/"figures"/f"{name}.png").stat().st_size>50000
    for name,exp in (("bilibili",(1600,900)),("xhs",(1080,1440)),("douyin",(1080,1920))): assert Image.open(ROOT/"media"/f"{name}-cover.png").size==exp
    print("pdf: 6 pages; key strings and assets present")

def stamp(t):
    h,m,sms=t.split(":"); s,ms=sms.split(","); return ((int(h)*60+int(m))*60+int(s))*1000+int(ms)
def parse_srt(path):
    out=[]; blocks=re.split(r"\n\s*\n",path.read_text(encoding="utf-8").strip())
    for i,b in enumerate(blocks,1):
        ls=b.splitlines(); assert int(ls[0])==i; a,z=ls[1].split(" --> "); out.append((stamp(a)/1000,stamp(z)/1000,"\n".join(ls[2:])))
    return out

def display_math(s):
    """On-screen digits for the spoken-Chinese decimal pronunciation."""
    for a,b in [("零点九九","0.99"),("零点九五","0.95"),("零点四三","0.43"),("零点零一九八","0.0198")]: s=s.replace(a,b)
    return s

def verify_media():
    names=["bilibili","xhs","douyin"]; exp={"bilibili":(1280,720),"xhs":(720,1280),"douyin":(720,1280)}; stats={}
    for name in names:
        movie=ROOT/"media"/f"{name}.mp4"
        if not movie.exists(): print("media missing",movie.name); return False
        pr=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=codec_name,width,height,duration,nb_frames,r_frame_rate","-of","json",str(movie)]))
        v=next(x for x in pr["streams"] if x["codec_name"]=="h264"); a=next(x for x in pr["streams"] if x["codec_name"]=="aac")
        assert (int(v["width"]),int(v["height"]))==exp[name]; assert v["r_frame_rate"]=="20/1"; assert int(v["nb_frames"])==round(float(v["duration"])*20); assert abs(float(a["duration"])-float(v["duration"]))<.1
        subprocess.run(["ffmpeg","-v","error","-xerror","-i",str(movie),"-f","null","-"],check=True)
        lines=(ROOT/"scripts"/f"{name}.txt").read_text(encoding="utf-8").splitlines(); cues=parse_srt(ROOT/"media"/f"{name}.srt")
        for x,y in zip(cues,cues[1:]): assert x[1]<=y[0]
        assert "".join(c[2] for c in cues)=="".join(display_math(l.split("|")[3]) for l in lines)
        assert cues[0][0]>=.10; gaps=[b[0]-a[1] for a,b in zip(cues,cues[1:]) if b[0]-a[1]>.20]; assert len(gaps)>=len(lines)-1
        first=ROOT/"tmp"/f"first-{name}.png"; subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(movie),"-frames:v","1",str(first)],check=True)
        arr=np.asarray(Image.open(first).convert("RGB")); yc=660 if name=="bilibili" else 1010; band=arr[max(0,yc-28):min(arr.shape[0],yc+28)]
        assert int((band.max(axis=2)>210).sum())<20,(name,"bright subtitle band first frame")
        stats[name]={"duration_s":round(float(v["duration"]),2),"frames":int(v["nb_frames"]),"width":int(v["width"]),"height":int(v["height"]),"cues":len(cues),"bytes":movie.stat().st_size,"first_cue_s":round(cues[0][0],2)}; print(name,stats[name])
    (DATA/"media_verification.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); return True

if __name__=="__main__":
    numerical_checks(); verify_pdf()
    if not verify_media(): raise SystemExit(2)
    print("ALL VERIFIED")
