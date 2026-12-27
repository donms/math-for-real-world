"""Original charts, covers and six-page report: Shanghai ride-hailing queueing."""
from __future__ import annotations
import json,math,os,random,re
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
for x in(FIG,MEDIA,OUT,ROOT/"tmp"/"pdfs"):x.mkdir(parents=True,exist_ok=True)
import sys;sys.path.insert(0,str(ROOT));import model
S=json.loads((ROOT/"data"/"model_results.json").read_text(encoding="utf8"))
A=S["analytic"];MC=S["montecarlo_no_abandon"]
INK="#fff8ef";MU="#b4bfdd";GOLD="#ffd166";SKY="#6ee7f5";CORAL="#ff8290";LILAC="#cbb6ff";ROAD="#0a1526"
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
    r=6+8*y+12*x;g=12+19*y+18*x;b=27+30*y+28*x
    glow=np.exp(-(((x-.80)/.34)**2+((y-.20)/.4)**2))*18+np.exp(-(((x-.12)/.32)**2+((y-.8)/.35)**2))*9
    arr=np.stack([r+glow*1.4,g+glow*.75,b+glow*.55],axis=2)
    im=Image.fromarray(np.clip(arr,0,255).astype("uint8"));d=ImageDraw.Draw(im);rng=random.Random(seed)
    # city-map like roads, tiny lights
    for gx in range(0,w,120):d.line((gx,0,gx,h),fill="#10223a",width=1)
    for gy in range(0,h,120):d.line((0,gy,w,gy),fill="#10223a",width=1)
    for i in range(int(w*h/2500)):
        px=rng.randrange(w);py=rng.randrange(h);rr=rng.choice([0,0,0,1,1,2]);c=rng.choice(["#233552","#3e557b","#557092","#7487a4"])
        if rr:d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=c)
        else:d.point((px,py),fill=c)
    return im
def car(d,x,y,s=20,col=GOLD):
    # tiny stylized car / queue token
    d.rounded_rectangle((x-s,y-s*.56,x+s,y+s*.55),radius=max(4,int(s*.28)),fill=col)
    d.rounded_rectangle((x-s*.55,y-s,x+s*.58,y-s*.4),radius=max(3,int(s*.23)),fill=col)
    d.ellipse((x-s*.8,y+s*.22,x-s*.38,y+s*.64),fill="#091326");d.ellipse((x+s*.38,y+s*.22,x+s*.8,y+s*.64),fill="#091326")
def panel(d,box,fill="#101c30",outline="#43536f",width=2,r=22):d.rounded_rectangle(tuple(int(v) for v in box),radius=r,fill=fill,outline=outline,width=width)
def arrow(d,p1,p2,col=GOLD,width=5,head=14):
    x1,y1=p1;x2,y2=p2;d.line((x1,y1,x2,y2),fill=col,width=width);a=math.atan2(y2-y1,x2-x1)
    d.polygon([(x2,y2),(x2-head*math.cos(a-.5),y2-head*math.sin(a-.5)),(x2-head*math.cos(a+.5),y2-head*math.sin(a+.5))],fill=col)

def fig_tail():
    W,H=1500,760;im=bg(W,H,701);d=ImageDraw.Draw(im)
    lab(d,48,47,"平均只涨28%，为什么评论区像“崩了”？",39,INK,True,1410,"lm")
    lab(d,48,97,"稳态 M/M/c 的总接驾时长尾部：越接近满负荷，长尾越厚 · 示意标定，不是上海真实分布统计",21,MU,False,1410,"lm")
    L,R,T,B=100,1050,175,600
    fixed=model.FIXED_TRAVEL;states=[("baseline",100,SKY,"基准"),("drop_avg12.36",88,GOLD,"运力约−12%")]
    def vals(c,lam,mu):
        a=model.analytical(c,lam,mu);C=a["erlang_c"];gap=c*mu-lam
        return lambda t:C*math.exp(-gap*max(0,t-fixed))
    # axes
    for p in [0,.2,.4,.6,.8]:lab(d,L-18,B-(B-T)*p,f"{int(p*100)}%",22,MU,False,85,"rm");d.line((L,B-(B-T)*p,R,B-(B-T)*p),fill="#253958",width=1)
    for x in [15,20,30,40,50,60]:lab(d,L+(R-L)*(x-fixed)/(60-fixed),B+26,str(x),22,MU,False,80);d.line((L+(R-L)*(x-fixed)/(60-fixed),T,L+(R-L)*(x-fixed)/(60-fixed),B),fill="#1b2a42",width=1)
    lab(d,(L+R)//2,B+61,"总接驾时间（分钟） →",25,INK,True,460);lab(d,L-2,T-28,"超过该时长的概率",24,INK,True,430,"lm")
    d.line((L,B,R,B),fill="#8394b7",width=2)
    for key,c,col,nm in states:
        gap=c*model.MU-model.LAM;sv=vals(c,model.LAM,model.MU)
        pts=[(L+(R-L)*(x-fixed)/(60-fixed),B-(B-T)*sv(x)) for x in np.linspace(fixed,60,320)]
        # vertical mass at fixed
        # Draw the survival curve for t>fixed.
        d.line(pts,fill=col,width=6,joint="curve")
        # annotate 15min
        v15=sv(15);xx=L+(R-L)*(15-fixed)/(60-fixed);yy=B-(B-T)*v15
        d.ellipse((xx-7,yy-7,xx+7,yy+7),fill=col,outline=INK,width=2)
        lab(d,xx+32 if key=="baseline" else xx+36,yy-36 if key=="baseline" else yy-28,f">15分钟：{v15*100:.1f}%",24,col,True,300,"lm")
    lab(d,705,178,"运力−12%后",25,GOLD,True,240,"lm")
    # right cards
    panel(d,(1110,167,1453,311),outline=SKY);lab(d,1135,200,"基准",29,SKY,True,270,"lm");lab(d,1135,247,"平均总接驾 11.70 分钟",25,INK,True,285,"lm");lab(d,1135,284,">15分钟 ≈0.8%   >30分钟 ≈0",21,MU,False,295,"lm")
    panel(d,(1110,335,1453,494),outline=GOLD);lab(d,1135,369,"运力约−12%：示意标定",27,GOLD,True,285,"lm");lab(d,1135,416,"平均总接驾 14.98 分钟",25,INK,True,285,"lm");lab(d,1135,453,">15分钟 ≈30.7%",23,GOLD,True,280,"lm");lab(d,1135,481,">30分钟 ≈3.1%　（蒙特卡洛与解析接近）",17,MU,False,290,"lm")
    lab(d,48,708,"读法：曲线是 P（总接驾>t）；固定行驶约11.61分钟是示意拆分，不是官方口径。参数 c0=100、ρ0=.834为示意，不是上海实际。",20,MU,False,1410,"lm")
    lab(d,48,738,"平均相同，不代表体验相同：均值被大量短等待拉低，长尾里的乘客却在社交媒体上被集中看见。",20,INK,False,1410,"lm")
    im.save(FIG/"tail_ccdf.png")

def fig_peak():
    W,H=1500,760;im=bg(W,H,702);d=ImageDraw.Draw(im)
    lab(d,48,47,"全城均值很稳，为什么枢纽和晚高峰会“炸”？",39,INK,True,1410,"lm")
    lab(d,48,97,"同一示意标定：需求按倍数变化，运力分别取基准100和平均降幅后的88个等效并行服务单元",21,MU,False,1410,"lm")
    L,R,T,B=105,1010,160,540
    ymin,ymax=.60,1.20
    def X(m):return L+(R-L)*(m-.8)/.4
    def Y(r):return B-(B-T)*(r-ymin)/(ymax-ymin)
    for rr in [.6,.7,.8,.9,1.0,1.1,1.2]:
        d.line((L,Y(rr),R,Y(rr)),fill="#253958",width=1);lab(d,L-18,Y(rr),f"{rr:.1f}",22,MU,False,62,"rm")
    for m in [.8,.9,1.0,1.1,1.2]:lab(d,X(m),B+28,f"{m:.1f}×",22,MU,False,90)
    lab(d,(L+R)//2,B+63,"局部时段需求 ÷ 日均需求",25,INK,True,500)
    # shade rho>=1 red
    d.rectangle((L,T,R,Y(1.0)),fill="#2f1c35")
    d.line((L,Y(1.0),R,Y(1.0)),fill=CORAL,width=3)
    lab(d,R-155,Y(1.0)-24,"ρ=1：稳定边界",23,CORAL,True,300,"rm")
    for c,lam,col,nm in [(100,model.C0*model.MU*model.RHO0,SKY,"基准：100等效单元"),(88,model.C0*model.MU*model.RHO0,GOLD,"运力降到88个")]:
        pts=[]
        for m in np.linspace(.8,1.2,150):
            rho=m*model.LAM/(c*model.MU)
            if rho<=1.185:pts.append((X(float(m)),Y(min(rho,1.185))))
        d.line(pts,fill=col,width=6,joint="curve")
        lab(d,740 if col==SKY else 1120,184 if col==SKY else 216,nm,25,col,True,380,"lm")
    # marked points
    for m in [1.0,1.1]:
        for c,col in [(100,SKY),(88,GOLD)]:
            rho=m*model.LAM/(c*model.MU)
            if rho<=1.185:
                x=X(m);y=Y(rho);d.ellipse((x-7,y-7,x+7,y+7),fill=col,outline=INK,width=2)
                if m==1.1:lab(d,x+17,y-11 if c==100 else y+27,f"ρ={rho:.3f}",23,col,True,185,"lm")
                if m==1.0:lab(d,x-16,y+30,f"ρ={rho:.3f}",22,col,True,175,"rm")
    # right explanation
    panel(d,(1080,170,1455,360),outline=SKY);lab(d,1103,201,"日均需求 ×1.0",28,SKY,True,320,"lm");lab(d,1103,242,"基准ρ=.834 → 运力−12%后ρ=.948",23,INK,True,335,"lm");lab(d,1103,278,"平均总接驾从11.7到14.98分钟",23,INK,True,332,"lm");lab(d,1103,318,"仍然稳定，但等待上升。",22,MU,False,325,"lm")
    panel(d,(1080,382,1455,583),outline=GOLD);lab(d,1103,414,"枢纽高峰需求 ×1.1",28,GOLD,True,325,"lm");lab(d,1103,456,"基准ρ=.918：稳定，等待1.09分钟",22,INK,True,335,"lm");lab(d,1103,493,"运力−12%后ρ≈1.043：超过1",23,CORAL,True,335,"lm");lab(d,1103,533,"无放弃模型里无稳态，队列会累积。",22,MU,False,330,"lm");lab(d,1103,562,"现实靠取消、加价、改乘截断长队。",20,MU,False,330,"lm")
    lab(d,48,667,"同一组示意参数：c0=100、μ=1/30人/分、ρ0=.834。ρ≥1时没有无放弃稳态平均等待；图中不画超过边界的假稳态。",20,MU,False,1410,"lm")
    lab(d,48,708,"这说明：全市日均看似还行，单个枢纽／晚高峰／雨夜的瞬时需求只要比日均高一两成，就可能从“稳”翻到“过载”。",20,INK,False,1410,"lm")
    lab(d,48,738,"这是机制，不是上海实际时空预测；没有逐小时、分区需求数据，不能反推出真实ρ。",20,MU,False,1410,"lm")
    im.save(FIG/"peak_load.png")

def covers():
    for name,w,h in [("bilibili",1600,900),("xhs",1080,1440),("douyin",1080,1920)]:
        im=bg(w,h,seed=730+len(name));d=ImageDraw.Draw(im)
        # a queue of cars entering the frame edge
        rng=random.Random(762)
        if name=="bilibili":
            # B站 displays both 16:9 and a centered 4:3 crop (x=200..1400).
            # Keep every word and number inside that common center-safe band.
            lab(d,232,71,"用 数 学 看 世 界   /   QUEUEING   M A T T E R S",25,SKY,True,800,"lm")
            lab(d,232,226,"少了一成运力",110,GOLD,True,785,"lm")
            lab(d,232,361,"为什么排队像崩了？",82,INK,True,777,"lm")
            lab(d,232,462,"上海网约车整治里的排队数学",46,SKY,True,760,"lm")
            lab(d,232,524,"不是少了12%的车，就多12%的等待。",35,MU,False,750,"lm")
            # right graphic: big number & tail counters (all within x<1400)
            lab(d,1185,190,"运力",28,MU,False,330);lab(d,1188,287,"−12%",118,GOLD,True,365);lab(d,1185,362,"只是开始",27,MU,False,330)
            panel(d,(998,438,1372,598),fill="#101c30",outline=CORAL)
            lab(d,1030,477,"总接驾 >15分钟的比例",26,INK,True,330,"lm");lab(d,1030,542,"0.8%  →  32%",47,CORAL,True,324,"lm")
            lab(d,1005,642,"示意模型 · 不是上海真实统计",24,MU,False,350,"lm")
            for j in range(12):car(d,1110+j*21,759,12,CORAL if j>3 else GOLD)
            lab(d,232,847,"用数学看世界 · 排队论专题",24,MU,False,760,"lm")
        elif name=="xhs":
            lab(d,w*.5,99,"用 数 学 看 世 界 / QUEUEING",28,SKY,True,w-90)
            lab(d,w*.5,214,"少了一成运力",116,GOLD,True,w-70)
            lab(d,w*.5,358,"为什么排队",118,INK,True,w-90)
            lab(d,w*.5,495,"像崩了？",122,CORAL,True,w-90)
            lab(d,w*.5,606,"上海网约车整治的排队数学",40,SKY,True,w-94)
            lab(d,w*.5,681,"官方平均接驾15分钟，比上周+28%",30,MU,False,w-88)
            panel(d,(64,767,1016,1009),fill="#101c30",outline=GOLD)
            lab(d,95,810,"在线车较上周同期",30,INK,True,420,"lm");lab(d,95,907,"−11.1% ~ −14.4%",50,GOLD,True,430,"lm")
            lab(d,555,810,"示意模型：总接驾>15分钟",28,INK,True,430,"lm");lab(d,555,882,"0.8% → 32%",59,CORAL,True,430,"lm");lab(d,555,954,"均值11.7 → 14.98分钟",28,MU,False,430,"lm")
            lab(d,w*.5,1096,"平均数据，为什么遮不住队尾？",39,SKY,True,w-92)
            lab(d,w*.5,1154,"越接近满负荷，小扰动越会放大成长尾",31,MU,False,w-90)
            for j in range(11):car(d,300+j*43,1251,16,CORAL if j>4 else GOLD)
            lab(d,w*.5,1350,"用数学看世界 · 排队论专题",25,MU,False,w-90)
        else:
            lab(d,w*.5,126,"用 数 学 看 世 界 / QUEUEING",30,SKY,True,w-90)
            lab(d,w*.5,290,"少了一成运力",121,GOLD,True,w-70)
            lab(d,w*.5,460,"为什么排队",121,INK,True,w-88)
            lab(d,w*.5,612,"像崩了？",125,CORAL,True,w-90)
            lab(d,w*.5,737,"上海网约车整治的排队数学",41,SKY,True,w-94)
            lab(d,w*.5,820,"官方平均接驾15分钟，比上周+28%",32,MU,False,w-88)
            panel(d,(64,912,1016,1155),fill="#101c30",outline=GOLD)
            lab(d,95,958,"在线车较上周同期",32,INK,True,420,"lm");lab(d,95,1053,"−11.1% ~ −14.4%",48,GOLD,True,430,"lm")
            lab(d,555,958,"示意模型：总接驾>15分钟",29,INK,True,430,"lm");lab(d,555,1032,"0.8% → 32%",58,CORAL,True,430,"lm");lab(d,555,1100,"均值11.7 → 14.98分钟",28,MU,False,430,"lm")
            lab(d,w*.5,1260,"平均数据，为什么遮不住队尾？",40,SKY,True,w-92)
            for j in range(11):car(d,280+j*46,1411,17,CORAL if j>4 else GOLD)
            lab(d,w*.5,1540,"不是少了12%的车，就多12%的等待。",36,GOLD,True,w-98)
            lab(d,w*.5,1625,"越接近满负荷，小扰动越会放大成长尾",32,MU,False,w-96)
            lab(d,w*.5,1810,"用数学看世界 · 排队论专题",26,MU,False,w-90)
        im.save(MEDIA/f"{name}-cover.png")
    # Douyin's current upload form asks for two separate cover slots. Derive
    # both at their native ratios instead of letting the UI center-crop text.
    Image.open(MEDIA/"xhs-cover.png").save(MEDIA/"douyin-cover-3x4.png")
    Image.open(MEDIA/"bilibili-cover.png").crop((200,0,1400,900)).save(MEDIA/"douyin-cover-4x3.png")

def make_pdf():
    pdfmetrics.registerFont(TTFont("CN","C:/Windows/Fonts/msyh.ttc",subfontIndex=0));pdfmetrics.registerFont(TTFont("Bold","C:/Windows/Fonts/msyhbd.ttc",subfontIndex=0))
    out=OUT/"shanghai-ridehailing-queue.pdf";doc=canvas.Canvas(str(out),pagesize=(595,842));doc.setTitle("少了一成运力，为什么排队像崩了？");doc.setAuthor("用数学看世界")
    def text(x,y,s,size=11,col="#172039",face="CN"):
        assert x+pdfmetrics.stringWidth(s,face,size)<570,(s[:60],x,pdfmetrics.stringWidth(s,face,size));doc.setFillColor(HexColor(col));doc.setFont(face,size);doc.drawString(x,842-y,s)
    def page(i,head):
        if i>1:doc.showPage()
        text(48,44,"用数学看世界    /    QUEUEING MATTERS",10,"#4768a5","Bold");text(462,44,"2026.12.27",10,"#5c7183");doc.setStrokeColor(HexColor("#c9d9e7"));doc.line(48,785,547,785)
        hs=22
        while pdfmetrics.stringWidth(head,"Bold",hs)>499:hs-=.4
        text(48,110,head,hs,"#111a30","Bold");text(48,809,"研究札记    /    排队非线性 · 时空峰谷 · 长尾 · 影子替代",9,"#5c7183");text(514,809,f"0{i} / 06",9,"#4768a5")
    def sec(y,s):text(48,y,s,14.1,"#3a60a0","Bold")
    def para(y,s,size=10.5,gap=17.0,col="#172039"):
        buf=""
        for tok in re.findall(r"[A-Za-z0-9]+(?:[._:/+−–−-][A-Za-z0-9]+)*%?|\s+|.",s):
            if buf and pdfmetrics.stringWidth(buf+tok,"CN",size)>489 and tok not in "，。；、）？！：":
                text(48,y,buf.rstrip(),size,col);y+=gap;buf=""
                if tok.isspace():continue
            buf+=tok
        if buf:text(48,y,buf.rstrip(),size,col);y+=gap
        return y
    def fig(y,name,cap,h=212):
        from PIL import Image as _I
        iw,ih=_I.open(FIG/name).size;h=499*ih/iw
        doc.drawImage(str(FIG/name),48,842-y-h,499,h);return para(y+h+13,cap,8.8,12.8,col="#5c7183")
    def rp(x0,y0,x1,y1,fill="#eaf0f5",out="#839ab5",r=6):
        doc.setFillColor(HexColor(fill));doc.setStrokeColor(HexColor(out));doc.roundRect(x0,842-y1,x1-x0,y1-y0,r,stroke=1,fill=1)
    a=A["baseline"];avg=A["nominal_day_scenarios"]["2026-12-22"];p111=A["nominal_day_scenarios"]["2026-12-20"];p144=A["nominal_day_scenarios"]["2026-12-21"]
    mc=MC["drop_avg12.36"];mc0=MC["baseline"];mc111=MC["drop_11.1"];mc144=MC["drop_14.4"]
    page(1,"少了一成运力，为什么排队像“崩了”？")
    text(48,138,"上海网约车整治里的排队非线性：把平均、峰谷和队尾分开算。",11.5,"#455374")
    sec(172,"摘要")
    y=para(197,"2026年12月20日新版《上海市出租汽车条例》施行。上海市交通委通报：12月20—22日在线网约车10.2万、11.09万、11.49万辆，较上周同期下降11.1%、14.4%、11.6%，主要是不合规运力有序清退。同期平台抽样的订单应答率97%以上，平均接驾约15分钟、较上周同期增长28%；特惠低价订单量下降约60%，不含专车每公里运价上涨约0.2元。朋友圈与媒体却充满“排队200多位”“等一小时”的个案，甚至有人叫货运平台代步。只少十几个百分点，体感为什么这么剧烈？")
    y=para(y+2,"这篇不算“到底该不该整治”，而是用一个透明的排队模型拆四层：①利用率逼近1时，等待时间被分母放大，不是同比例变化；②平均值只涨28%，不代表尾部的比例只涨28%——示意模型里总接驾>15分钟的乘客从约0.8%升到约32%，>30分钟从近0升到约3%；③全市三天均值会抹平枢纽、晚高峰、雨天的局部峰值，需求只高到日均1.1倍就可能从“稳”翻到“过载”；④等待和价格变贵会催生转移，货运代步是段子也是广义成本比较，但有合规、安全、保险风险，不能作为解决方案。")
    sec(y+26,"结论先行")
    y=para(y+49,"① 不奇怪的算术：供给少十几个百分点，如果需求不变，利用率会从ρ升到ρ/(1−d)。离1越近，空闲余量越小，等待的增幅越大；排队论中根本不存在“容量−12%→等待+12%”的固定换算。")
    y=para(y+1,"② 更危险的是尾部：平均15分钟和“很多人在等长队”可以同时为真。官方没公开等待分布、分时、分区与取消率；平均值不是每个乘客的体验，也不是社交平台的晒单。")
    y=para(y+1,"③ 别把模型当证据本身：本报告核心模型是M/M/c稳态示意，参数由“对齐官方汇总”而来，不是从真实订单估计；它证明机制可能，不能证明上海实际ρ、不能做福利净损失或因果计量。")
    y=para(y+5,"一句话：少了的不是十二个百分点的体验，而可能是系统最后的余量。",col="#3a60a0")
    print("p1",round(y,1))
    page(2,"事实层：少的是在线车，体验分化不是单独一个原因")
    sec(152,"官方在这三天说了什么");y=181
    xs=[52,210,340,470]
    text(56,176,"指标",10.5,"#486286","Bold")
    for i,s in enumerate(["12/20","12/21","12/22"]):rp(xs[i+1],157,xs[i+1]+100,257,fill="#eaf0f5",out="#c2d2df",r=5)
    text(220,174,"12/20",10,"#486286","Bold");text(350,174,"12/21",10,"#486286","Bold");text(480,174,"12/22",10,"#486286","Bold")
    rows=[("在线网约车","10.2万辆","11.09万辆","11.49万辆"),("较上周同期","−11.1%","−14.4%","−11.6%"),("同比三天","","","")]
    for j,(nm,va,vb,vc) in enumerate(rows[:2]):
        yy=201+j*27;text(56,yy,nm,10.3);text(218,yy,va,10.3);text(348,yy,vb,10.3);text(478,yy,vc,10.3)
    y=para(279,"同一通报的体验与结构指标（12月20—22日）：① 订单应答率保持97%以上；平均接驾约15分钟，较上周同期平均增长28%；② 特惠低价订单量较上周同期下降约60%；不含专车每公里运价上涨约0.2元；③ 订单、车辆、人员合规率连续三日稳定在90%以上；2027年春节前计划新增投放约1万辆出租汽车运力。注：上述为官方/平台抽样汇总；原始样本、应答率定义、分时分区与等待分布未公开。15÷1.28≈11.72分钟只是由增速反推的上周均值，本报告示意取11.7分钟。",size=10.3,gap=16.7)
    sec(y+12,"声量与个案：能说明“有人经历”，不能估计总体比例");y+=38
    y=para(y,"新京报12月22日报道：有市民在虹桥站P9网约车等候点看到平台显示排队200余位，另一人在黄浦某时段看到190位，有人称等了近一小时、不加5元没人接单；报道也提到部分被清退司机可能转入顺风车。文汇报、央广网、央视等记录了关于打车难、运价与司机收入的争议；官方回应网传“一夜清退8万辆”不实，并将波动与岁末出行旺季、低温阴雨、合规运力重新分布等多重因素并列。")
    y=para(y+2,"“打货拉拉代步、背包当货人当押运官”主要在社交平台热传，价格和经历未经独立核验；货运车辆载客存在合规、安全与保险风险。它可以作为“影子替代”的社会现象，不能拿来做替代率、平均等待或安全事件率的分母。")
    sec(y+13,"必须先排除的几种误读");y+=37
    for s in ["① 在线车辆不等于全部保有车辆，也不等于活跃接单司机；“较上周同期”是三个日度快照，不是政策前后的长期因果比较。","② 官方归因“主要是不合规运力有序清退”是权威说明，但仍与天气、旺季、司机重新分布、平台调度同时发生，不能全归单一政策。","③ 平均接驾15分钟、+28%与“排队200位”不是谁真谁假：三者可以分别是均值、比例、非随机个案；缺的是可代表总体的分布。","④ 97%以上应答率≠97%的人瞬间有车，也不保证长尾短；它也不能告诉你3%未应答是谁、在哪里、等了多久。"]:
        y=para(y,s,10.2,16.1)
    print("p2",round(y,1))
    page(3,"第一层：运力少10%，等待为什么能多一倍？")
    sec(152,"先看最简单的排队：越接近满负荷，空余越值钱");y=180
    y=para(y,"设单位时间有λ个需求到达，有c个等效并行服务单元，每个单元平均服务时间1/μ（服务率μ）。系统利用率是：")
    text(100,y,"ρ = λ / (cμ)；若需求不变而容量下降d： ρ′ = ρ / (1−d)。",12,"#2e558f","Bold");y+=24
    y=para(y,"当ρ远离1，等待多半很短；当ρ逼近1，新来者找到空闲服务单元的概率急降。对最简单的单服务台M/M/1，平均排队等待为")
    text(145,y,"Wq = λ / [μ(μ−λ)] = ρ / [μ(1−ρ)]",12,"#2e558f","Bold");y+=23
    y=para(y,"若ρ从.8升到.9（服务率不变，相当于需求＋12.5%或容量−10%的负荷效应），Wq从4/μ变成9/μ，涨到2.25倍，不是1.1倍。直觉：原来每10个时间槽有8个占用、2个空余；后来只剩1个空余。碰到空槽的概率大减，排队时间比容量数字跳得快。")
    y=para(y+2,"更完整的M/M/c（c个等效并行服务单元）用Erlang-C公式：到达要等待的概率C(c,ρ)是",)
    text(90,y,"C(c,ρ)=[a^c/(c!(1−ρ))] / [Σ(k=0…c−1) a^k/k! + a^c/(c!(1−ρ))]，a=cρ",10.3,"#2e558f","Bold");y+=22
    y=para(y,"平均等待 Wq=C(c,ρ)/(cμ−λ)。注意分母是余量：接近饱和时，它趋近0。公式并不预测上海，只说明“非线性”是排队系统自带的，不是修辞。")
    sec(y+13,"第二层预告：平均不是一个人的体验");y+=38
    y=para(y,"Erlang-C还给出：当排队存在时，等待时间近似指数分布。条件等待均值为1/(cμ−λ)，均值越大、尾部越厚；当余量缩成一条缝，长等待从极少数意外变成一批人的日常。社交平台放大的正是这个尾部。下一页把这套式子落到一组可复现的示意标定上。")
    # small explanatory boxes
    rp(48,515,287,621,fill="#e8f4f3",out="#9ac2b5");text(62,543,"别把排队当水管",12,"#225b65","Bold");text(62,570,"−12%供给 → −12%流量",11,"#244b55");text(62,596,"不成立：排队时间有分母",11,"#244b55","Bold")
    rp(305,515,547,621,fill="#fff1dd",out="#ddb574");text(319,543,"更接近的直觉",12,"#8e5d18","Bold");text(319,570,"利用率越接近满格，",11,"#60451f");text(319,596,"等待的“非线性杠杆”越长",11,"#60451f","Bold")
    y=para(656,"适用范围：排队论模型假设需求、服务分布等可稳态；网约车是空间匹配、动态调度、价格响应系统，这里采用M/M/c作透明的机制类比，而非声称真实订单是泊松流。",size=9.8,gap=15,col="#536783")
    print("p3",round(y,1))
    page(4,"把式子跑起来：透明示意标定 + 随机模拟")
    y=para(150,"为了不让“ρ=.83很危险”变成空口，我们固定一组自洽的示意参数：C0=100个等效并行服务单元、μ=1/30人/分（每单占用一个单元平均30分钟）、基准到达λ=2.7804人/分，因此ρ0=λ/(C0μ)=.834。再把总接驾时间拆成“排队等可用车”与固定接驾行驶11.6086分钟；这两个数字是为对齐而设的示意，不是官方拆分：基准总时长11.70分钟≈15/1.28，平均降幅后模型给14.98分钟。",size=10.2,gap=16.3)
    y=fig(y+1,"wait_amplification.png","图1　A：Erlang-C解析的平均总接驾（排队等待＋固定行驶）；B：5个独立随机种子的M/M/c事件模拟（每种约20万到达），尾部是模拟中总接驾>15或>30分钟的比例。模型只是机制演示，不是上海实际预测。")
    y=para(y+3,"解析与随机模拟相互校验：基准平均排队等待为0.091分钟；3个近似降幅下，解析为2.36／3.37／8.08分钟，蒙特卡洛为2.47／3.55／8.49分钟（5种子间标准误.15／.22／.66）。重尾使高负载模拟方差更大，量级与Erlang-C一致。注意：−12.37%四舍五入为100→88个等效单元（−12%）；整数化造成小幅阈值效应，故每日数值只能当情境，不是逐日预测。",size=10.1,gap=16.1)
    y=para(y+2,"图中把官方3日平均15分钟刚好放在−12%左右的曲线上：这说明一个温和的示意标定已能解释“只少十几个百分点却平均+28%”；但同一组汇总也可被别组参数拟合，故不能反推上海真实ρ或c。",col="#3a60a0")
    print("p4",round(y,1))
    page(5,"第二层：平均15分钟，和三分之一人超过15分钟")
    y=para(150,"在上一页标定下，总接驾时间分布有极重的右尾。由Erlang-C，排队等待Wq>0的概率为C(c,ρ)，给定已等待则尾概率为exp[−(cμ−λ)t]；因此总接驾>t（t≥固定行驶）的概率是C·exp[−(cμ−λ)(t−固定行驶)]。固定行驶以下不可能完成，所以在图上曲线从固定时长处开始。",size=10.3,gap=16.8)
    y=fig(y+1,"tail_ccdf.png","图2　P(总接驾>t)示意曲线：基准约0.8%超过15分钟；容量平均降幅后约30.7%（MC约32.2%）超过15分钟、约3.1%（MC约3.3%）超过30分钟。解析曲线与MC点估计量级一致；不是官方实际比例。")
    y=para(y+4,"读法：平均15分钟并不等于“大多数人在15分钟内到”。基准下大多数人几乎立刻匹配，但5.06%的人需要排队（条件均等待约1.81分钟）；余量变薄后，等待概率从5.06%升到51.5%，条件等待均值约6.54分钟，分布向右拖。即使均值只多28%，被拉长的尾部会制造大量“等了很久”的经历与传播。官方只公布了均值；没有公开等待分位数、取消和放弃率，平均值因此既真实又不完整。",size=10.1,gap=16.0)
    sec(y+10,"“但网上那么多”也是选择效应");y+=34
    y=para(y,"每天数万、数十万次正常出行通常不会发帖，200位的截图会。长尾人群更可能在社交平台聚集，所以评论区不等于随机样本；但选择效应能放大感知，不能证明长尾不存在。三天的汇总也无从回答枢纽还是住宅区、雨夜还是平时。应该要求公开分时、分区、分位数与取消率——把“有没有”变成“在哪儿、谁承担”。",size=10.2,gap=16.3)
    print("p5",round(y,1))
    page(6,"第三、四层：峰谷、价格、影子替代与治理")
    y=para(150,"全市日均是“平均了时间和空间”的平稳化产物。同一示意模型里，如果某个枢纽/雨夜时段的即时需求是日均的1.1倍，基准利用率从.834升到.918，仍小于1；运力下降后它变成约1.043>1，在“没人放弃”的模型里没有稳态，队列持续累积。现实靠取消、加价、改乘和空车重新分布把它截断——所以我们看到的只是汇总后的结果。",size=10.1,gap=16.1)
    y=fig(y+1,"peak_load.png","图3　同一示意标定的利用率ρ与局部峰值。虚线ρ=1是“无放弃稳态”的边界；ρ≥1时等待发散，不能给有限稳态均值。实际系统由需求放弃、动态价格与空间调度调节。")
    y=para(y+2,"第四层是替代。把一次出行广义成本写成 G≈车费+时间价值×等待+舒适/安全/合规风险。网约车涨价、排队变长，货运平台若仍显得更便宜更快，部分边际需求会溢出；社交媒体“打货拉拉”是段子也是价格信号。但货运车载客不合规，安全与保险外部性没有算进乘客的下单价格，因此不能把影子替代当政策答案。",size=10.1,gap=16.1)
    sec(y+6,"怎么用这套数学，而不是被它吓住");y+=27
    y=para(y,"① 报告平均值的同时，公开总接驾的分时、分区中位数/高分位（如P90）、取消率与最长等待；② 调度与补贴瞄准高峰、枢纽和低供给区，而非只均摊；③ 评估合规、司机收入、安全与乘客时间损失的整体权衡，而非把“等待”和“放车”任选一端。",size=9.8,gap=15.5)
    y=para(y+1,"边界：主模型是稳态M/M/c、需求固定、无放弃；不预测真实上海ρ/车队或政策福利。c=100、μ=1/30、ρ=.834、固定行驶11.61分钟均是示意；平均15分钟/+28%、在线车下降等是官方平台三日的汇总，另一些排队与加价数字来自非随机个案和社交平台。若加放弃/取消、需求价格响应或分区校准，结果会变。来源：上海市交通委2026-12-24通报，观察者网/央视/央广网2026-12-23，上海市政府2026-12-21，新京报2026-12-22，文汇报/上游新闻2026-12-22至23，社交帖仅作现象观察；完整链接与边界见data/sources.json与README。",size=8.5,gap=12.4,col="#536783")
    print("p6",round(y,1))
    doc.save();assert len(PdfReader(str(out)).pages)==6;print("PDF",out)

def main():
    fig_tail();fig_peak();covers();make_pdf()
if __name__=="__main__":main()
