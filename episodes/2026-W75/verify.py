"""Independent checks for the superconductor-270k episode."""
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
    assert (m.REPORTS[0]["pressure_low_gpa"],m.REPORTS[1]["zero_cool_high_k"],m.REPORTS[2]["zero_cool_high_k"])==(195.0,236.0,243.0)
    assert abs((1e9/101325)-9869.23266716)<1e-4
    assert abs(270-273.15+3.15)<1e-12
    assert abs((298.15-270)-28.15)<1e-12
    assert abs(187*9869.23266716/1e6-1.8455465)<1e-5
    assert abs(272*9869.23266716/1e6-2.684431)<1e-4
    # solve alpha from exact isotope masses independently
    M=2.01410177812/1.00782503223
    f=lambda a:198-270*(M**(-a))
    a=brentq(f,.2,.8,xtol=1e-14)
    assert abs(a-S["isotope"]["alpha_eff"])<1e-11
    assert abs((273-72)-201)<1e-12
    assert abs(270*(1-M**(-.5))-S["isotope"]["bcs_predicted_drop_K"])<1e-8
    assert abs(S["isotope_range_onset270_to273"]["alpha_min"]-model_alpha(273,72,M))<1e-10
    assert abs(m.pressure_atm(195)/1e6-1.9245004)<1e-5
    # Check all recorded rows and consistency of gaps
    for r in S["reports"]:
        if r["zero_cool_high_k"] is not None:
            assert abs((r["onset_low_k"]-r["zero_cool_high_k"])-r["onset_to_zero_gap_K"])<1e-9
    out={"scipy_alpha":a,"alpha_with_TH270":S["isotope"]["alpha_eff"],"alpha_with_TH273":model_alpha(273,72,M),"bcs_drop_K":S["isotope"]["bcs_predicted_drop_K"],"all_passed":True}
    (DATA/"verification.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print("independent",out)

def model_alpha(t,d,mass):
    return math.log(t/(t-d))/math.log(mass)

def verify_pdf():
    pdf=ROOT/"output"/"pdf"/"superconductor-270k.pdf"; r=PdfReader(str(pdf)); assert len(r.pages)==6
    t=re.sub(r"\s+","","\n".join(p.extract_text() or "" for p in r.pages))
    for s in ["270K","270K超导","184.5万","72K","0.448","236","常压","0.5"]: assert s in t,s
    for name in ("temperature","definitions","isotope"): assert (ROOT/"figures"/f"{name}.png").stat().st_size>50000
    for name,exp in (("bilibili",(1600,900)),("xhs",(1080,1440)),("douyin",(1080,1920))): assert Image.open(ROOT/"media"/f"{name}-cover.png").size==exp
    print("pdf: 6 pages; key strings and assets present")

def stamp(t):
    h,m,sms=t.split(":"); s,ms=sms.split(","); return ((int(h)*60+int(m))*60+int(s))*1000+int(ms)
def parse_srt(path):
    out=[]; blocks=re.split(r"\n\s*\n",path.read_text(encoding="utf-8").strip())
    for i,b in enumerate(blocks,1):
        ls=b.splitlines(); assert int(ls[0])==i; a,z=ls[1].split(" --> "); out.append((stamp(a)/1000,stamp(z)/1000,"\n".join(ls[2:])))
    return out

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
        assert "".join(c[2] for c in cues)=="".join(l.split("|")[3] for l in lines)
        assert cues[0][0]>=.10; gaps=[b[0]-a[1] for a,b in zip(cues,cues[1:]) if b[0]-a[1]>.20]; assert len(gaps)>=len(lines)-1
        first=ROOT/"tmp"/f"first-{name}.png"; subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(movie),"-frames:v","1",str(first)],check=True)
        arr=np.asarray(Image.open(first).convert("RGB")); yc=614 if name=="bilibili" else 1010; band=arr[max(0,yc-28):min(arr.shape[0],yc+28)]
        assert int((band.max(axis=2)>210).sum())<20,(name,"bright subtitle band first frame")
        stats[name]={"duration_s":round(float(v["duration"]),2),"frames":int(v["nb_frames"]),"width":int(v["width"]),"height":int(v["height"]),"cues":len(cues),"bytes":movie.stat().st_size,"first_cue_s":round(cues[0][0],2)}; print(name,stats[name])
    (DATA/"media_verification.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); return True

if __name__=="__main__":
    numerical_checks(); verify_pdf()
    if not verify_media(): raise SystemExit(2)
    print("ALL VERIFIED")
