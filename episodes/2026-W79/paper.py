"""Original diagrams, covers and six-page report for year-end bonus tax."""
from __future__ import annotations
import csv,json,math,os,random,re
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parent;FIG=ROOT/"figures";MEDIA=ROOT/"media";OUT=ROOT/"output"/"pdf"
for d in(FIG,MEDIA,OUT,ROOT/"tmp"/"pdfs"):d.mkdir(parents=True,exist_ok=True)
S=json.loads((ROOT/"data"/"summary.json").read_text(encoding="utf8"))
INK="#fff7e5";MU="#b2c1bf";GOLD="#ffd166";TEAL="#54e0c5";CORAL="#ff8b7d";BLUE="#8bc9ff";PURP="#c1a9ff"
BG="#071a1c"
@lru_cache(64)
def font(sz,bold=True):
    for n in(["msyhbd.ttc","simhei.ttf"] if bold else ["msyh.ttc","simhei.ttf"]):
        p=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/n
        if p.exists():return ImageFont.truetype(str(p),int(sz))
    raise FileNotFoundError("CJK")
def lab(d,x,y,s,size=30,col=INK,bold=True,width=1000,anchor="mm"):
    while size>9 and font(size,bold).getlength(s)>width:size-=1
    d.text((int(x),int(y)),s,font=font(size,bold),anchor=anchor,fill=col)
def bg(w,h,seed=1):
    yy,xx=np.mgrid[:h,:w].astype("float32");x=xx/w;y=yy/h
    # dark ink-green ledger, with warm lamp from upper right
    r=5+10*y+5*x;g=19+27*y+9*x;b=22+28*y+12*x
    gl=np.exp(-(((x-.86)/.34)**2+((y-.20)/.45)**2))*22
    arr=np.stack([r+gl*1.3,g+gl*.90,b+gl*.39],axis=2)
    im=Image.fromarray(np.clip(arr,0,255).astype("uint8"));d=ImageDraw.Draw(im);rng=random.Random(seed)
    for i in range(int(w*h/2600)):
        px=rng.randrange(w);py=rng.randrange(h);rr=rng.choice([0,0,0,1,1,2]);c=rng.choice(["#26484a","#45605a","#6e7b6a","#80775c"])
        if rr:d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=c)
        else:d.point((px,py),fill=c)
    # ledger rows, very soft
    for gy in range(60,h,82):d.line((0,gy,w,gy),fill="#0e2c2c",width=1)
    return im
def panel(d,box,fill="#10272b",outline="#345454",width=2,r=22):
    d.rounded_rectangle(tuple(int(v) for v in box),radius=r,fill=fill,outline=outline,width=width)
def arrow(d,p1,p2,col=GOLD,width=5,head=14):
    x1,y1=p1;x2,y2=p2;d.line((x1,y1,x2,y2),fill=col,width=width)
    a=math.atan2(y2-y1,x2-x1);d.polygon([(x2,y2),(x2-head*math.cos(a-.5),y2-head*math.sin(a-.5)),(x2-head*math.cos(a+.5),y2-head*math.sin(a+.5))],fill=col)

def fig_cliff():
    W,H=1500,650;im=bg(W,H,71);d=ImageDraw.Draw(im)
    lab(d,50,46,"多发1元，反而少拿2309元：年终奖单独计税的断崖",38,INK,True,1410,"lm")
    lab(d,50,94,"公式：税额＝奖金×适用税率−速算扣除数；税率由“奖金÷12”查月度表定档。下图为单独计税的税后奖金。",22,MU,False,1400,"lm")
    # plot: x 0..160k y 0..150k
    L,R,T,B=85,970,166,515
    xs=list(range(0,160001,25));tax=[S["headline"]["tax"] if False else None for _ in []]
    rows=[]
    with open(ROOT/"data"/"bonus_cliffs.csv",encoding="utf-8-sig") as f:cliff=list(csv.DictReader(f))
    # recompute from CSV curve for smooth line
    with open(ROOT/"data"/"bonus_separate_curve.csv",encoding="utf-8-sig") as f:curve=[(float(r["bonus"]),float(r["separate_net"])) for r in csv.DictReader(f) if float(r["bonus"])<=160000]
    YMAX=150000
    def X(b):return L+(R-L)*b/160000
    def Y(v):return B-(B-T)*v/YMAX
    for v in range(0,YMAX+1,30000):
        d.line((L,Y(v),R,Y(v)),fill="#234447",width=2);lab(d,L-12,Y(v),f"{v/10000:.0f}万",22,MU,False,75,"rm")
    for b in range(0,160001,20000):lab(d,X(b),B+25,f"{b/10000:.0f}万",22,MU,False,82)
    lab(d,(L+R)/2,B+55,"税前年终奖 B（元）",25,INK,True,500)
    lab(d,80,T-22,"税后到手（元）",23,MU,False,300,"lm")
    # Soft filled under curve
    pts=[(X(b),Y(n)) for b,n in curve];d.polygon(pts+[(R,B),(L,B)],fill="#1b3030")
    # cliffs are discontinuous; draw seen segments removing 25-step points inside? Curve sampled includes jumps show vertical slope. This is fine.
    d.line(pts,fill=GOLD,width=4,joint="curve")
    # mark 100k
    bx,by=X(100000),Y(90210)
    d.line((bx,B,bx,by),fill=TEAL,width=2);d.ellipse((bx-8,by-8,bx+8,by+8),fill=TEAL)
    lab(d,103,207,"10万元 → 到手 90,210",33,TEAL,True,500,"lm");lab(d,105,247,"税 9,790 · 实际税负 9.79%",23,INK,True,480,"lm")
    arrow(d,(480,245),(bx-10,by-8),TEAL,2,11)
    # marks cliffs
    for i,g in enumerate([36000,144000]):
        r=cliff[i];xx=X(g)
        d.line((xx,T,xx,B),fill=CORAL,width=2)
        lab(d,xx,B-24,"3.6万" if i==0 else "14.4万",23,CORAL,True,120)
    # zoom card right
    panel(d,(1010,162,1462,545),fill="#10282c",outline="#526657")
    lab(d,1236,200,"放大第一道断崖",29,INK,True,420)
    lab(d,1236,271,"36,000元",30,GOLD,True,380);lab(d,1236,313,"到手 34,920",29,INK,True,380)
    d.line((1044,342,1428,342),fill="#355555",width=2)
    lab(d,1236,377,"36,001元",30,CORAL,True,380);lab(d,1236,419,"到手 32,610.9",29,INK,True,380)
    d.line((1044,448,1428,448),fill="#355555",width=2)
    lab(d,1236,480,"多发1元 → 到手少 2,309.1元",34,CORAL,True,425)
    lab(d,1236,516,"不是奖金少发，是税率表跳到下一档",21,MU,False,405)
    lab(d,50,613,"官方税率表：财税总局2023年第30号公告／北京税务2026-03-10。断崖是单独计税公式的机械结果；并入综合所得可能更省，见后图。",20,MU,False,1400,"lm")
    im.save(FIG/"bonus_cliff.png")

def fig_choice():
    W,H=1500,650;im=bg(W,H,72);d=ImageDraw.Draw(im)
    lab(d,48,46,"选哪个不是站队：把年终奖和全年综合所得一起算",38,INK,True,1410,"lm")
    lab(d,48,94,"数越大，单独更省 = 正（金）；并入更省 = 负（青）。Y是全年综合所得应纳税所得额，已扣6万、三险一金、专项附加等，不是税前工资。",21,MU,False,1405,"lm")
    # load grid
    rows=list(csv.DictReader((ROOT/"data"/"choice_grid.csv").open(encoding="utf-8")))
    # first column may carry BOM handled utf-8; inspect keys
    yk="Y" if "Y" in rows[0] else list(rows[0])[0]
    ys=sorted({float(r[yk]) for r in rows});bs=sorted({float(r["B"]) for r in rows})
    arr=np.full((len(bs),len(ys)),np.nan)
    for r in rows:arr[bs.index(float(r["B"])),ys.index(float(r[yk]))]=float(r["separate_savings_vs_combined"])
    # heatmap left
    L,R,T,B=92,774,186,526
    maxabs=16000.0
    def color(v):
        # blue-green for negative (combined cheaper), amber for positive (separate cheaper), near-white at0
        t=min(1,abs(v)/maxabs);t=t**.65
        if v>=0:return tuple(int(a+(b-a)*t) for a,b in zip((18,45,47),(255,209,102)))
        return tuple(int(a+(b-a)*t) for a,b in zip((18,45,47),(74,225,204)))
    # flip so B increases up. interpolate pixel field
    heat=Image.new("RGB",(R-L+1,B-T+1),"#10282c")
    hd=ImageDraw.Draw(heat)
    vals=arr# rows b index0 bottom; draw from top so reversed
    for pi in range(B-T+1):
        vb=200000-(pi)/(B-T)*200000
        for pj in range(0,R-L+1,2):
            vy=pj/(R-L)*300000
            v=float(np.interp(vy,ys,vals[min(range(len(bs)), key=lambda i:abs(bs[i]-vb))]))
            hd.line((pj,pi,min(pj+1,R-L),pi),fill=color(v))
    im.paste(heat,(L,T));d=ImageDraw.Draw(im)
    # 0 contour approx draw where sign flips via marching squares not needed - overlay boundary zeros
    for i in range(1,len(bs)):
        for j in range(1,len(ys)):
            z=vals[i,j];zn=vals[i-1,j];zl=vals[i,j-1];zln=vals[i-1,j-1]
            if min(z,zn,zl,zln)<0<max(z,zn,zl,zln):
                # approximate marked dot
                xx=L+(j/(len(ys)-1))*(R-L);yy=B-(i/(len(bs)-1))*(B-T);d.point((xx,yy),fill="#fff7e5")
    # frame
    d.rectangle((L,T,R,B),outline="#8fb5ab",width=2)
    for yv in [0,50000,100000,150000,200000,250000,300000]:lab(d,L+(R-L)*yv/300000,B+23,f"{yv/10000:.0f}万",21,MU,False,80)
    for bv in [0,50000,100000,150000,200000]:lab(d,L-15,B-(B-T)*bv/200000,f"{bv/10000:.0f}万",21,MU,False,80,"rm")
    lab(d,(L+R)/2,588,"全年其他综合所得应纳税所得额 Y",25,INK,True,650)
    lab(d,80,T-20,"年终奖B",22,MU,False,130,"lm")
    # overlay B=100k line and labels
    by=B-(B-T)*100000/200000
    d.line((L,by,R,by),fill="#fff7e5",width=3)
    lab(d,L+150,by-20,"B=10万",24,"#08191a",True,150);lab(d,L+150,by+22,"横切最佳选择",20,"#08191a",False,190)
    # labels in heatmap for extreme pockets
    lab(d,L+35,T+36,"并入更省",23,"#08191a",True,150,"lm")
    lab(d,R-250,T+170,"盲区延伸到高收入",22,"#08191a",True,250,"lm")
    lab(d,R-235,B-32,"单独赢",27,"#08191a",True,180,"lm")
    # right line chart for B=100k total tax vs Y
    l,r,t,b=870,1430,236,500
    def X(v):return l+(r-l)*v/200000
    def Y(v):return b-(b-t)*v/43000
    for v in range(0,40001,10000):d.line((l,Y(v),r,Y(v)),fill="#224344",width=1);lab(d,l-12,Y(v),f"{v/10000:.0f}万",22,MU,False,76,"rm")
    for yv in range(0,200001,50000):lab(d,X(yv),b+23,f"{yv/10000:.0f}万",22,MU,False,85)
    lab(d,(l+r)/2,570,"其他综合所得应纳税所得额Y",25,INK,True,560)
    lab(d,(l+r)/2,181,"固定B=10万元：两种方法全年总税",28,INK,True,560)
    lab(d,900,216,"—— 单独总税",23,GOLD,True,270,"lm");lab(d,1125,216,"—— 并入总税",23,TEAL,True,270,"lm")
    # import model from root
    import sys;sys.path.insert(0,str(ROOT));import model
    ys2=range(0,200001,500);sep=[model.separate_total(y,100000) for y in ys2];comb=[model.combined_tax(y,100000) for y in ys2]
    d.line([(X(y),Y(v)) for y,v in zip(ys2,sep)],fill=GOLD,width=4);d.line([(X(y),Y(v)) for y,v in zip(ys2,comb)],fill=TEAL,width=4)
    # shade combined-better part under y33k
    d.line([(X(y),Y(v)) for y,v in zip(ys2,comb)],fill=TEAL,width=5)
    d.line([(X(y),Y(v)) for y,v in zip(ys2,sep)],fill=GOLD,width=5)
    xx=X(33000);d.line((xx,t,xx,b),fill="#fff7e5",width=2);d.ellipse((xx-8,Y(10780)-8,xx+8,Y(10780)+8),fill="#fff7e5")
    lab(d,xx,472,"Y=3.3万",24,INK,True,150)
    lab(d,48,617,"图右：单独总税=综合所得税(Y)+9790；并入总税=综合所得税(Y+100000)。官方表算例，Y=0/2万时并入分别省2310/910元；Y=4万时单独省210元。非个人税务意见。",20,MU,False,1405,"lm")
    im.save(FIG/"choice_map.png")

def fig_methods():
    W,H=1500,650;im=bg(W,H,73);d=ImageDraw.Draw(im)
    lab(d,48,46,"同一个年终奖，两种算法：断崖只在单独计税那条线上",38,INK,True,1410,"lm")
    lab(d,48,94,"令其他综合所得应纳税所得额Y=2万元。单独：先算工资税，再加奖金税；并入：Y与B相加后按年度综合所得税率算总税。",22,MU,False,1400,"lm")
    import sys;sys.path.insert(0,str(ROOT));import model
    L,R,T,B=100,1120,210,516
    def X(b):return L+(R-L)*(b-33000)/7000
    def Y(v):return B-(B-T)*v/7300
    for v in range(0,7300,1000):d.line((L,Y(v),R,Y(v)),fill="#204344",width=1);lab(d,L-14,Y(v),f"{v:,}",22,MU,False,80,"rm")
    for b in range(33000,40001,1000):lab(d,X(b),B+25,f"{b/10000:.1f}万",22,MU,False,95)
    # plot sample per 5 yuan
    bs=range(33000,40001,5);sep=[model.separate_total(20000,b) for b in bs];comb=[model.combined_tax(20000,b) for b in bs]
    # shade region where combined lower
    d.line([(X(b),Y(v)) for b,v in zip(bs,sep)],fill=GOLD,width=5);d.line([(X(b),Y(v)) for b,v in zip(bs,comb)],fill=TEAL,width=5)
    # annotation points
    for b,sepcol,comcol in [(36000,"#fff7e5",None),(36001,None,"#fff7e5")]:
        xx=X(b);sp=model.separate_total(20000,b);co=model.combined_tax(20000,b)
        d.line((xx,T,xx,B),fill="#fff7e5",width=2);d.ellipse((xx-7,Y(sp)-7,xx+7,Y(sp)+7),fill=GOLD);d.ellipse((xx-7,Y(co)-7,xx+7,Y(co)+7),fill=TEAL)
    lab(d,X(36000)-145,246,"3.6万",24,GOLD,True,130);lab(d,X(36001)+100,247,"3.6001万",24,CORAL,True,190)
    panel(d,(1150,170,1460,546),fill="#10282c",outline="#526657")
    lab(d,1305,205,"Y=2万，B=3.6万",26,INK,True,275)
    lab(d,1305,254,"单独总税 1,680",26,GOLD,True,280);lab(d,1305,296,"并入总税 3,080",26,TEAL,True,280);lab(d,1305,342,"→ 单独省 1,400",24,INK,True,275)
    d.line((1175,370,1435,370),fill="#365555",width=2)
    lab(d,1305,404,"B 多发1元后",25,INK,True,275);lab(d,1305,447,"单独总税 3,990.1",26,GOLD,True,280);lab(d,1305,484,"并入总税 3,080.1",26,TEAL,True,280);lab(d,1298,523,"→ 反而并入省910",28,TEAL,True,300)
    # legend
    lab(d,155,153,"—— 单独计税总税",24,GOLD,True,360,"lm");lab(d,520,153,"—— 并入综合所得总税",24,TEAL,True,430,"lm")
    # label jump brackets
    arrow(d,(X(36000)+20,Y(1680)-14),(X(36001)+12,Y(3990)-10),CORAL,4,14)
    lab(d,X(37600),Y(2500)+8,"断崖：税多2310.1",25,CORAL,True,320)
    lab(d,48,617,"算法：单独总税=综合所得税(20000)+奖金税(B)；并入总税=综合所得税(20000+B)。B=36000时并入3080、单独1680；B=36001时并入3080.1、单独3990.1。",20,MU,False,1405,"lm")
    im.save(FIG/"two_methods_cliff.png")

def covers():
    for name,w,h in [("bilibili",1600,900),("xhs",1080,1440),("douyin",1080,1920)]:
        im=bg(w,h,seed=930+len(name));d=ImageDraw.Draw(im);rng=random.Random(61)
        # falling gold coin stream / dramatic bracket. Only bilibili has graph motif? add universal coin confetti safely behind top right
        for i in range(50):
            if name!="bilibili":
                # sparse coin bokeh above/below text-free margin
                cx=rng.uniform(w*.73,w*.97);cy=rng.uniform(h*.04,h*.23);rad=rng.uniform(4,13)
                d.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline=GOLD,width=2)
            elif i<28:
                # Keep the decorative coin stream inside the centre 1200 px,
                # which is the 4:3 crop Bilibili also displays.
                cx=rng.uniform(w*.68,w*.865);cy=rng.uniform(h*.05,h*.78);rad=rng.uniform(4,15)
                d.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline=GOLD,width=2)
        if name=="bilibili":
            # Cliff as glowing ledger line at far right: dramatic drop
            pts=[(960,560),(1060,520),(1140,497),(1140,410),(1330,332),(1375,310)]
            d.line(pts[:3],fill=GOLD,width=7);d.line(pts[3:],fill=TEAL,width=7);d.line((1140,497,1140,410),fill=CORAL,width=9)
            _circle(d,1140,497,10,GOLD);_circle(d,1140,409,10,CORAL);_circle(d,1330,332,10,TEAL)
            lab(d,1140,565,"多1元",25,CORAL,True,180);lab(d,1140,385,"少2309元",26,CORAL,True,230)
            # Everything readable sits safely inside x=200..1400, so the
            # same master works for 16:9 and for Bilibili's 4:3 centre crop.
            lab(d,215,64,"用 数 学 看 世 界   /   B O N U S   T A X",27,TEAL,True,760,"lm")
            lab(d,215,230,"年终奖10万",110,GOLD,True,700,"lm")
            lab(d,215,352,"到手90,210",111,INK,True,700,"lm")
            lab(d,215,442,"但多发1元，可能少拿2309元",40,CORAL,True,760,"lm")
            lab(d,215,536,"不是钱变少：是税率表的断崖",38,MU,False,760,"lm")
            lab(d,215,610,"按单独计税 · 并非唯一答案",36,TEAL,True,760,"lm")
            lab(d,215,818,"年终奖 · 个人所得税 · 单独计税 / 并入综合所得",25,MU,False,760,"lm")
        elif name=="xhs":
            lab(d,w*.5,125,"用数学看世界 / BONUS TAX",30,TEAL,True,w-100,"mm")
            lab(d,w*.5,274,"年终奖10万",95,GOLD,True,w-100,"mm");lab(d,w*.5,399,"到手90,210",95,INK,True,w-100,"mm")
            lab(d,w*.5,510,"可多发1元，",45,MU,False,w-100,"mm");lab(d,w*.5,594,"反而少拿2309元？",66,CORAL,True,w-100,"mm")
            lab(d,w*.5,741,"因为税率表有断崖",53,GOLD,True,w-100,"mm")
            lab(d,w*.5,871,"36000元 → 34,920",45,INK,True,w-100,"mm");lab(d,w*.5,946,"36001元 → 32,610.9",45,CORAL,True,w-100,"mm")
            lab(d,w*.5,1064,"但并入综合所得",43,TEAL,True,w-100,"mm");lab(d,w*.5,1133,"可能就没有这个坑",43,TEAL,True,w-100,"mm")
            lab(d,w*.5,1271,"不是每个人都选单独更省",40,GOLD,True,w-100,"mm");lab(d,w*.5,1382,"算例示意 · 以税务部门口径为准",25,MU,False,w-100,"mm")
        else:
            lab(d,w*.5,151,"用数学看世界 / BONUS TAX",31,TEAL,True,w-95,"mm")
            lab(d,w*.5,324,"年终奖10万",96,GOLD,True,w-95,"mm");lab(d,w*.5,459,"到手90,210",98,INK,True,w-95,"mm")
            lab(d,w*.5,613,"可多发1元",55,MU,False,w-95,"mm");lab(d,w*.5,717,"反而少拿2309元？",81,CORAL,True,w-95,"mm")
            lab(d,w*.5,872,"因为税率表有断崖",56,GOLD,True,w-95,"mm")
            lab(d,w*.5,1024,"36,000元 → 34,920",48,INK,True,w-95,"mm");lab(d,w*.5,1106,"36,001元 → 32,610.9",48,CORAL,True,w-95,"mm")
            lab(d,w*.5,1270,"但并入综合所得",48,TEAL,True,w-95,"mm");lab(d,w*.5,1342,"可能就没有这个坑",50,TEAL,True,w-95,"mm")
            lab(d,w*.5,1493,"不是每个人都选单独更省",46,GOLD,True,w-95,"mm")
            lab(d,w*.5,1687,"税前多1元 · 到手少2309元",37,MU,False,w-95,"mm")
            lab(d,w*.5,1820,"算例示意 · 以税务部门口径为准",27,MU,False,w-95,"mm")
        im.save(MEDIA/f"{name}-cover.png")
    # Douyin currently asks for separate 3:4 and 4:3 cover slots. Reuse the
    # portrait 3:4 poster and the centred 4:3 crop of the safe 16:9 master.
    Image.open(MEDIA/"xhs-cover.png").save(MEDIA/"douyin-cover-3x4.png")
    Image.open(MEDIA/"bilibili-cover.png").crop((200,0,1400,900)).save(MEDIA/"douyin-cover-4x3.png")
def _circle(d,x,y,r,col):
    d.ellipse((x-r*2.1,y-r*2.1,x+r*2.1,y+r*2.1),fill="#18413c");d.ellipse((x-r,y-r,x+r,y+r),fill=col);d.ellipse((x-r*.33,y-r*.33,x+r*.33,y+r*.33),fill="#fff7e5")

def make_pdf():
    pdfmetrics.registerFont(TTFont("CN","C:/Windows/Fonts/msyh.ttc",subfontIndex=0));pdfmetrics.registerFont(TTFont("Bold","C:/Windows/Fonts/msyhbd.ttc",subfontIndex=0));out=OUT/"year-end-bonus-tax.pdf";doc=canvas.Canvas(str(out),pagesize=(595,842));doc.setTitle("年终奖10万到手90210：多发1元，为何少拿2309元？");doc.setAuthor("用数学看世界")
    def text(x,y,s,size=11,col="#10272b",face="CN"):
        assert x+pdfmetrics.stringWidth(s,face,size)<571,(s[:42],x,pdfmetrics.stringWidth(s,face,size));doc.setFillColor(HexColor(col));doc.setFont(face,size);doc.drawString(x,842-y,s)
    def page(i,head):
        if i>1:doc.showPage()
        text(48,44,"用数学看世界    /    BONUS TAX",10,"#087c70","Bold");text(465,44,"2026.12.25",10,"#5c7183");doc.setStrokeColor(HexColor("#cbdce7"));doc.line(48,785,547,785)
        hs=22
        while pdfmetrics.stringWidth(head,"Bold",hs)>500:hs-=.4
        text(48,112,head,hs,"#10272b","Bold");text(48,810,"研究札记    /    年终奖 · 个人所得税 · 两种算法",9,"#5c7183");text(511,810,f"0{i} / 06",9,"#087c70")
    def sec(y,s):text(48,y,s,14.2,"#087c70","Bold")
    def para(y,s,size=10.55,gap=17.7,col="#102940"):
        buf=""
        for tok in re.findall(r"[A-Za-z0-9]+(?:[._:/+−–-][A-Za-z0-9]+)*%?|\s+|.",s):
            if buf and pdfmetrics.stringWidth(buf+tok,"CN",size)>489 and tok not in "，。；、）？！：":
                text(48,y,buf.rstrip(),size,col);y+=gap;buf=""
                if tok.isspace():continue
            buf+=tok
        if buf:text(48,y,buf.rstrip(),size,col);y+=gap
        return y
    def fig(y,name,cap,h=212):
        doc.drawImage(str(FIG/name),48,842-y-h,499,h);return para(y+h+7,cap,9.0,13.3,col="#5c7183")
    h=S["headline"];cl=S["cliffs"]
    page(1,"年终奖10万到手90210：多发1元，为何少拿2309元？");text(48,141,"同一笔年终奖，两种算法；断崖只在“单独计税”的公式里。",11.5,"#486173")
    sec(181,"摘要")
    y=para(207,"12月25日，“年终奖10万到账”登上热搜：按单独计税，10万元奖金除以12为8333.33元，适用10%税率、速算扣除210元，税额100000×10%−210=9790元，到手90210元。这不是每个人必然的到手数：符合条件者可选择单独计税或并入综合所得。本文用财政部、税务总局公告2023年第30号及2026年北京税务部门公布的税率表，复算两种方法；发现单独计税在六个临界点出现不连续的“断崖”：以36000元为例，税前36000元税后34920元，36001元税后32610.9元，多发1元反而少2309.1元。更意外的是，断崖会改变最优方法：当其他综合所得应纳税所得额Y=2万元时，B=36000元单独计税省1400元；B=36001元却变成并入省910元。本文给出盲区、选择区域和操作边界，反对用吓人的一句标题替每个人做题。")
    sec(y+16,"六个关键结果")
    y+=42
    for s in ["① 主算例：B=100000元，B/12=8333.33元，月表10%、210元；单独奖金税9790元，税后90210元，实际税负9.79%。若并入，结果取决于全年综合所得Y：Y=0时并入总税7480元、比单独省2310元；Y=2万时并入省910元；Y=4万时单独省210元；B=100000、Y=33000元两种恰好同为10780元。","② 第一断崖：单独计税下B=36000元税1080元、净34920元；B=36001元税3390.1元、净32610.9元。税前增1元、税额增2310.1元、到手少2309.1元。此后直到B=38566.67元，净才追平34920元；中间约2566.67元是“多发反而少拿”的盲区。","③ 六道断崖：B恰好越过36000、144000、300000、420000、660000、960000元时，净收入分别瞬间少2309.1、13199.2、13749.25、19249.3、30249.35、87999.45元。盲区宽度依次约2566.67、16500、18333.33、27500、46538.46、160000元。这是单独计税的不连续，不是“税越收越多的自然法则”。","④ 断崖从哪来：单独公式每年先把B/12定档，再用奖金全额×该档税率−按月速算扣除数。税率跳档，但按月速算扣除数只是月表常数；等价于直接用月度表处理年度总额，速算扣除未按年化后的规模校正，门槛处不连续。并入按年度综合所得税率表，年度速算扣除让税额在档位边界连续。","⑤ 选择地图：固定B=100000，Y<33000元时并入更省，Y>33000元时单独更省；但并非“高收入永远单独赢”。Y=120000元时：B=100000元单独省7810元；B=160000元因落入断崖区反而并入省990元；B=300000元单独再省5010元。选法随B和Y跳动，必须两种都算。","⑥ 操作规则：政策执行至2027-12-31；单独计税一个纳税年度每人只能用一次；符合条件且在预扣时单独计税的奖金，年度汇算时通常可在个税APP选择并入。若预扣时已并入，后续能否选单独有地方口径提示不能；以主管税务机关和APP为准。季度奖、加班奖等不属全年一次性奖金。"]:
        y=para(y,s,10.15,16.25)
    y=para(y+5,"记住：10万元到手90210元是真实算式，不是唯一答案；多发1元少2309元是条件事实，不是每个人的命运。",col="#087c70")
    print("p1",round(y,1))
    page(2,"先把规则看清：两种算法，分母完全不同")
    sec(150,"1 年终奖单独计税：除以12定档，奖金全额计税");y=178
    y=para(y,"符合条件的居民个人全年一次性奖金（年度一次性发放、按全年经济效益/绩效兑现，不是季度奖、加班奖或当月工资），可以并入当年综合所得，也可选择单独计税。政策依据财政部、税务总局公告2023年第30号，执行至2027-12-31。单独公式：税额T_sep(B)=B×r(B/12)−q(B/12)，税率r和速算扣除q来自国家统一的“按月换算后的综合所得税率表”。注意公式文字以官方公告为准：奖金全额B乘税率、减一个固定的月速算扣除数，不是把奖金分成12份分别计税。")
    y=para(y+3,"月表：B/12≤3000元，3%、0；3000–12000元，10%、210；12000–25000元，20%、1410；25000–35000元，25%、2660；35000–55000元，30%、4410；55000–80000元，35%、7160；>80000元，45%、15160。10万元：100000/12=8333.33落在第二档，所以100000×10%−210=9790。官方另一例：24000/12=2000，税额24000×3%=720元。")
    y=para(y+3,"并入综合所得：年度应纳税所得额=全年收入额−6万元基本减除−专项扣除（三险一金等）−专项附加扣除（子女教育、赡养老人、住房贷款利息/租金等）−依法确定的其他扣除。令Y为“没有这笔奖金时已算好的其他综合所得应纳税所得额”（≥0），B并入后总额为Y+B。并入总税T_comb(Y,B)=T_annual(Y+B)，全年按年度综合所得税率表算；也可写成“工资原税＋奖金带来的增量税”。")
    # small official annual table as text blocks
    y0=y+6;panel_y=y0
    text(48,y0,"年度综合所得税率表（并入路径）：",10.5,"#087c70","Bold");y0+=20
    for s in ["≤36,000 元：3%，速算扣除0","36,000–144,000 元：10%，扣2,520","144,000–300,000 元：20%，扣16,920","300,000–420,000 元：25%，扣31,920","420,000–660,000 元：30%，扣52,920","660,000–960,000 元：35%，扣85,920",">960,000 元：45%，扣181,920"]:
        text(55,y0,"• "+s,10.2,"#102940");y0+=17
    y=y0+5
    y=para(y,"两个公式对照：单独总税T_sep(Y,B)=T_annual(Y)+T_sep(B)；并入总税T_comb(Y,B)=T_annual(Y+B)。决策不是看“哪条税率低”，而是比较两式。若T_sep<T_comb选单独，反之并入；相等随便。上式的Y不是税前工资！例如全年工资120000元、各项允许扣除共100000元（含基本减除60000元），Y=20000元，不是120000元。扣除越多、收入越低，Y越小。")
    sec(y+14,"2 为什么两个表看起来像，结果却差这么多？");y+=41
    y=para(y,"月度表本来是给按月取得综合所得/全年奖折算用的，其速算扣除是月尺度；单独奖金的公式却把月速算扣除直接减在全年总额×税率之后。档位内，它等于给奖金一个独立的分段税率；跨档时，上一元的税率和下一元的税率不同，但常数q没有随奖金年化放大，导致税函数跳变。年度综合所得税率表的速算扣除是按全年尺度设计的，档位处税函数连续，所以没有同样的断崖。这是制度参数造成的数学现象，不应偷换成“税制专门坑多发钱的人”。",col="#102940")
    print("p2",round(y,1))
    page(3,"第一道断崖：多1元，税后为何少2309元？")
    y=para(150,"先把话说到可核验：在单独计税且奖金从36000元变成36001元时，多出的不是“第二档税率占全部”的直觉，而是重新定档：36000/12=3000元≤3000，3%；36001/12=3000.0833元>3000，落到10%档。于是旧税=1080；新税=36001×10%−210=3390.1。税额增加2310.1元，超过新增的1元，所以税后从34920掉到32610.9。",col="#102940")
    y=fig(y+3,"bonus_cliff.png","图1　单独计税下税后奖金B−T_sep(B)。阶梯上冲来自公式重新定档，不是奖金少发；标注10万元→90210元。6个断崖详见报告表。",215)
    # blind zone table on page3
    sec(y+8,"六个“多发反少”的盲区（单独计税）");y+=34
    # table headers
    cols=[48,"临界税前",125,"边界到手",220,"多1元后到手",350,"瞬间少拿",457,"盲区上沿（约）"];text(48,y,"临界税前",9.5,"#087c70","Bold");text(140,y,"边界到手",9.5,"#087c70","Bold");text(250,y,"多1元后到手",9.5,"#087c70","Bold");text(368,y,"瞬间少拿",9.5,"#087c70","Bold");text(458,y,"盲区上沿（约）",9.5,"#087c70","Bold");y+=18
    vals=[("36,000","34,920.00","32,610.90","2,309.10","38,566.67"),("144,000","129,810.00","116,610.80","13,199.20","160,500"),("300,000","241,410.00","227,660.75","13,749.25","318,333.33"),("420,000","317,660.00","298,410.70","19,249.30","447,500"),("660,000","466,410.00","436,160.65","30,249.35","706,538.46"),("960,000","631,160.00","543,160.55","87,999.45","1,120,000")]
    for row in vals:
        text(48,y,row[0],9.8);text(140,y,row[1],9.8);text(250,y,row[2],9.8,"#b65f50");text(368,y,row[3],9.8,"#b65f50");text(458,y,row[4],9.8);y+=17.6
    y+=4
    y=para(y,"“盲区”指从临界值往前多发一段：虽然每一元税前在增加，但按单独公式算出的税后仍低于临界点时的最高税后，直到上沿才追平。例：B=38566.67元时税后≈34920元；超过该点，税后才重新创新高。表中数字是四舍五入到分，边界取开区间（例如36000元本身在3%档，36001元才落入下一档）。这些不连续只属于T_sep(B)；是否进入盲区也不自动决定你该选单独，因为并入路径可能更省，见下页。")
    print("p3",round(y,1))
    page(4,"同一笔钱的另一条路：并入综合所得为何没有断崖")
    y=para(150,"并入路径把奖金当成你年度综合所得的一部分：T_comb(Y,B)=T_annual(Y+B)。年度表的特点是每个档位的速算扣除按年尺度设置，税函数连续。固定Y时，多看1元奖金，最多按下一档税率缴税（相邻边际税率序列3%、10%、20%、25%、30%、35%、45%），税后奖金绝不会因跨档而突然下降。所以“断崖”不是所有计税方式共同特征，而是法条选择下的局部现象。",col="#102940")
    y=fig(y+3,"two_methods_cliff.png","图3（方法对照）　固定Y=2万元，比较B=33000…40000元时全年总税。B=36000：单独总税1680，并入3080；B=36001：单独3990.1，并入3080.1。多1元正好使最优方法从“单独”翻转为“并入”。",214)
    y=para(y+3,"所以，热搜里的“多发1元倒亏2309元”要加两个前提：(i)单位按全年一次性奖金单独计税预扣，且未在年度汇算改选并入；(ii)没有其他奖金/所得与扣除改变结果，只看该笔奖金的税后额。若改走并入，在这个简单例子里36001元税后净增长约0.9元，不会掉2309元。年度汇算时，若预扣按单独计税，通常可在个人所得税APP综合所得年度汇算的【工资薪金】→【奖金计税方式选择】里改为并入，APP会自动算出两种结果。若预扣阶段已并入，一些官方口径明确不能倒选单独；请以主管税务机关和APP为准。")
    y=para(y+3,"另外，10万元奖金单独计税到手90210元没有算错，但它也不是普适“最佳答案”。若其他综合所得Y=0：单独总税9790元；并入总税T_annual(100000)=7480元，反而多到手2310元。若Y=2万元：单独总税600+9790=10390元；并入T_annual(120000)=9480元，多到手910元。若Y=4万元：单独总税1480+9790=11270元；并入T_annual(140000)=11480元，此时才轮到单独省210元。同一笔10万元奖金，结论随Y变——这就是必须算、不能听一句口号的理由。",col="#102940")
    print("p4",round(y,1))
    page(5,"选哪种更省：年终奖与全年所得的两维地图")
    y=para(150,"把B与Y铺成网格，比较Δ(Y,B)=T_comb(Y,B)−T_sep(Y,B)=T_annual(Y+B)−T_annual(Y)−T_sep(B)。Δ>0：并入总税更高，选单独更省；Δ<0：并入更省；Δ=0相等。图2左是Y∈[0,30万]、B∈[0,20万]的选择地图，金色面积大体占多数，但青色的并入更省区不是“只属于低收入”——在B越过某个单独计税断崖后，高Y也可能进入青色窗口。例如Y=12万元：B=10万元单独省7810元；B=16万元（落入144000元起的第二道盲区）反而并入省990元；到B=30万元，单独又省5010元。",col="#102940")
    y=fig(y+3,"choice_map.png","图2　左：颜色=单独相对并入的节税/多缴金额（按官方公式全网格计算；白线附近的0轮廓为分界）。右：B=100000时，Y<33000元并入更省，Y>33000元单独更省。地图的用途是说明“必须两算”，不是个人税务意见。",217)
    y=para(y+3,"读图三点：第一，Y极小（扣除多、收入低）时，并入可让奖金先用年度3%/10%的低档，可能比单独更省。第二，Y较高时通常单独更省，因为单独税率只由B/12决定，可能低于加在Y上的最高边际档；但不是永远：在B=144001…160500等盲区里，单独奖金税过高，并入可能翻盘。第三，Y、B都高时重新由单独主导，因奖金单独税率仍有限而上层边际税高。实际Y含工资、劳务报酬、稿酬、特许权使用费、其他综合所得及所有依法扣除；本图只做居民个人、单笔符合条件的全年一次性奖金、没有复杂境外抵免的中央规则算术。")
    y=para(y+2,"家庭/两份奖金更复杂：一个纳税年度内每人单独计税办法只能用一次；多处/多笔“全年一次性奖金”年度汇算最多选一笔单独，其他计入综合所得。若拿不准，先把收入、已缴税额、专项附加扣除确认好，再用个人所得税APP按两种方式试算并留截图；发现多缴/错选可在规定年度汇算期依法更正或补充申报。不购买所谓“拆奖金省税秘笈”，不虚报扣除、不把工资伪装成报销，依法纳税才是最低风险。")
    print("p5",round(y,1))
    page(6,"把账算对，也把规则用过：结论、边界与来源")
    sec(150,"3 给普通读者的五句话");y=178
    for s in ["1）先对号：问财务/个税APP，这笔是否符合全年一次性奖金、预扣是按“单独”还是已并入。不是所有奖金都能单独算。","2）两个都试：先把自己的Y算清，再在官方APP分别选单独/并入，比较全年应纳税额、已缴税额和应补退税额。不要只看发放当月的工资条。","3）小心断崖但不是宿命：若你处于36000、144000、300000、420000、660000、960000元附近的危险区间，重点看并入是不是更省；税不是“多发必然倒霉”，方法切换可能规避。","4）不要为了省税牺牲真实利益：奖金、工资、社保、公积金、专项附加扣除都有合法条件和限额；不为凑档位改真实合同，不听信“工资拆报销”“阴阳合同”“虚假赡养/住房租金”等逃税办法。","5）政策有时限：单独计税优惠执行至2027-12-31；这不是永久制度。政策未定前不可把2028及以后按旧规则精确承诺。"]:
        y=para(y,s,10.5,17.2)
    sec(y+14,"4 局限与不适用情形");y+=42
    y=para(y,"本报告是税法公式的数学与算术演示，不是个人税务、财务、法律意见。不考虑非居民个人、经营所得、限售股、股权激励、境外所得抵免、企业年金等特殊项目；不处理单位不按规定申报、多地重复使用一次性奖金、其他名目奖金混用；未考虑单位承担税款（税后所得反推税前）等特殊约定。税率/扣除标准及年度汇算规则会变化；办理时以财政部、税务总局最新公告及个人所得税APP/主管税务机关为准。金额以元、两位小数列出；边界临界值按未四舍五入精确值计算，因此表中“盲区上沿”可能为循环小数。")
    y=para(y+3,"反常识再强调：10万元到手90210元是真实且有政策依据的单一算例，不等于每个人都应选单独；多发1元少2309元也是真实公式结果，不等于任何人多发1元都必然亏。同一事实只在其公式、假设和边界中才成立。最可靠的结论是：年终奖是最适合‘两种方法各算一遍’的题目，而不是让短视频替你二选一。")
    sec(y+13,"边界与来源");y+=37
    y=para(y,"主要来源：财政部、税务总局公告2023年第30号（执行至2027-12-31）；国家税务总局北京市税务局《全年一次性奖金如何计算个税更划算》（2026-03-10，含月表、年度表、两者举例）；国家税务总局厦门市税务局2026年2月热点问答；内蒙古税务局12366 2026-01-16、2026-12-01、2025-11-25答复（年度汇算选择、只能一笔单独、单独办法年度一次）；陕西省税务局2026-02-14政策解析。详细URL与适用原话见data/sources.json。所有推算使用model.py；独立检查见verify.py。",size=9.8,gap=15)
    text(48,800,"用数学看世界 · 所有税额为中央政策算例，不是个人税务意见；请以官方公告、个税APP和主管税务机关为准。",8.3,"#5c7183");doc.save();assert len(PdfReader(str(out)).pages)==6;print("PDF",out)

def main():
    fig_cliff();fig_choice();fig_methods();covers();make_pdf()
if __name__=="__main__":main()
