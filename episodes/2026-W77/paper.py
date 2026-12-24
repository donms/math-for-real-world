"""Original path-forest figures, covers and six-page report for retirement-paths."""
from __future__ import annotations
import csv,json,math,os,random
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parent;FIG=ROOT/"figures";MEDIA=ROOT/"media";OUT=ROOT/"output"/"pdf"
for d in(FIG,MEDIA,OUT,ROOT/"tmp"/"pdfs"):d.mkdir(parents=True,exist_ok=True)
S=json.loads((ROOT/"data"/"summary.json").read_text(encoding="utf8"))
NAVY="#081527";INK="#fff7e5";MU="#a7b9cc";GOLD="#ffd166";TEAL="#58e0cd";ORANGE="#ff966b";RED="#ff6f84";PURP="#b7a6ff";GRID="#20394d"
@lru_cache(64)
def font(sz,bold=True):
    for n in(["msyhbd.ttc","simhei.ttf"] if bold else ["msyh.ttc","simhei.ttf"]):
        p=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/n
        if p.exists():return ImageFont.truetype(str(p),int(sz))
    raise FileNotFoundError("CJK font")
def lab(d,x,y,s,size=30,col=INK,bold=True,width=1000,anchor="mm"):
    while size>9 and font(size,bold).getlength(s)>width:size-=1
    d.text((int(x),int(y)),s,font=font(size,bold),anchor=anchor,fill=col)
def night(w,h):
    yy,xx=np.mgrid[:h,:w].astype("float32");x=xx/w;y=yy/h
    r=5+8*y+5*x;g=12+17*y+9*x;b=31+27*y+22*x
    gl=np.exp(-(((x-.82)/.32)**2+((y-.18)/.38)**2))*12+np.exp(-(((x-.12)/.35)**2+((y-.3)/.45)**2))*5
    arr=np.stack([r+gl,g+gl*.75,b+gl*.8],axis=2)
    im=Image.fromarray(np.clip(arr,0,255).astype("uint8"));d=ImageDraw.Draw(im);rng=random.Random(77)
    for i in range(int(w*h/3000)):
        px=rng.randrange(w);py=rng.randrange(h);rr=rng.choice([0,0,1,1]);d.ellipse((px-rr,py-rr,px+rr,py+rr),fill=rng.choice(["#345770","#5b7396","#8a96c6"]))
    return im

def trajectories():
    z=np.load(ROOT/"data"/"paths_sample.npz");R=z["acc_r"];N=len(R);W=np.zeros((N,36));val=np.zeros(N)
    for k in range(35):val=(val+12000)*(1+R[:,k]);W[:,k+1]=val
    return W

def fig_certainty():
    W,H=1500,650;im=night(W,H);d=ImageDraw.Draw(im)
    lab(d,50,48,"同一笔1000元，长成不同的曲线",38,INK,True,1400,"lm")
    lab(d,50,94,"25岁到60岁，每月初存1000元；以下收益率均已扣掉通胀，是固定年实际收益率假设。",23,MU,False,1400,"lm")
    L,R,T,B=103,1020,175,518
    def X(a):return L+(R-L)*(a-25)/35
    def Y(v):return B-(B-T)*v/1200000
    for v in [0,200000,400000,600000,800000,1000000,1200000]:
        d.line((L,Y(v),R,Y(v)),fill=GRID,width=2);lab(d,L-18,Y(v),("0" if v==0 else f"{v/10000:.0f}万"),23,MU,False,86,"rm")
    for a in [25,30,35,40,45,50,55,60]:lab(d,X(a),B+25,f"{a}岁",23,MU,False)
    vals=S["deterministic"];ser=[("0",ORANGE),("0.01",GOLD),("0.02",TEAL),("0.03",PURP),("0.05","#d8f5ff")];endpoints={}
    for rr,col in ser:
        r=float(rr);rm=(1+r)**(1/12)-1;pts=[]
        for m in range(421):
            v=1000*((1+rm)**m-1)/rm*(1+rm) if rm else 1000*m;pts.append((X(25+m/12),Y(v)))
        d.line(pts,fill=col,width=5,joint="curve")
        v=S["deterministic"][rr]["fv"];yy=Y(v);d.ellipse((pts[-1][0]-7,yy-7,pts[-1][0]+7,yy+7),fill=col);endpoints[rr]=(pts[-1][0],yy)
    lab(d,1130,149,"到60岁的账户余额",26,INK,True,340,"lm")
    slots={"0.05":195,"0.03":250,"0.02":305,"0.01":360,"0":415}
    for rr,col in reversed(ser):
        ex,ey=endpoints[rr];r=float(rr);sy=slots[rr];d.line((ex+7,ey,1094,ey,1094,sy,1112,sy),fill=col,width=2,joint="curve")
        v=S["deterministic"][rr]["fv"];lab(d,1126,sy,(f"实际{int(r*100)}%：" if r else "实际0%：")+f"约{v/10000:.1f}万",30,col,True,350,"lm")
    lab(d,1130,500,"这是平滑的确定性算术，",24,MU,False,340,"lm");lab(d,1130,535,"不是对收益的承诺。",24,MU,False,340,"lm")
    lab(d,52,625,"月复利：FV = 1000×[((1+r_m)^420−1)/r_m]×(1+r_m)，r_m=(1+r)^(1/12)−1；单位：今日购买力。",21,MU,False,1410,"lm")
    im.save(FIG/"certainty.png")

def fig_forest():
    W,H=1500,650;im=night(W,H);d=ImageDraw.Draw(im);paths=trajectories()
    lab(d,50,48,"现实不是一条平滑的曲线",38,INK,True,1400,"lm")
    lab(d,50,94,"示意模型：年存1.2万元，实际回报均值3%、标准差12%，独立抽样；5万条路径中的360条用于绘图。",23,MU,False,1400,"lm")
    L,R,T,B=100,1210,170,535
    def X(yrs):return L+(R-L)*yrs/35
    def Y(v):return B-(B-T)*min(v,2300000)/2300000
    for v in [0,500000,1000000,1500000,2000000]:
        d.line((L,Y(v),R,Y(v)),fill=GRID,width=2);lab(d,L-17,Y(v),(f"{v/10000:.0f}万"),23,MU,False,85,"rm")
    for a in [25,30,35,40,45,50,55,60]:lab(d,X(a-25),B+25,f"{a}岁",23,MU,False)
    ends=paths[:,-1];lo,hi=np.percentile(ends,[5,95])
    # translucent-looking ribbons approximated by solid darker fills on RGB night
    q=np.percentile(paths,[5,25,50,75,95],axis=0)
    d.polygon([(X(j),Y(q[0,j])) for j in range(36)]+[(X(j),Y(q[4,j])) for j in range(35,-1,-1)],fill="#142f43");d.polygon([(X(j),Y(q[1,j])) for j in range(36)]+[(X(j),Y(q[3,j])) for j in range(35,-1,-1)],fill="#193b4c")
    for i,row in enumerate(paths[:180]):
        enh=ends[i];t=(enh-150000)/1600000;t=max(0,min(1,t))
        if enh>=hi:col="#b8f1f2"
        elif enh<=lo:col="#c26566"
        else:col="#316079" if i%2 else "#5f7f9f"
        pts=[(X(j),Y(row[j])) for j in range(36)];d.line(pts,fill=col,width=2 if enh<=lo or enh>=hi else 1,joint="curve")
    cols=[ORANGE,PURP,TEAL,INK];qnames=["5%","25%","50%","75%","95%"]
    for qi,col in zip([0,1,2,3,4],cols):
        pts=[(X(j),Y(q[qi,j])) for j in range(36)];d.line(pts,fill=col,width=5 if qi==2 else 3,joint="curve")
    # right labels staggered; leaders connect each label to the actual endpoint
    for qi,col,txt,sy in zip([4,3,2,1,0],[INK,TEAL,PURP,ORANGE,RED],["95%：144.1万","75%：90.8万","50%：66.8万","25%：49.6万","5%：32.7万"],[250,310,370,430,490]):
        ey=Y(q[qi,-1]);d.ellipse((X(35)-5,ey-5,X(35)+5,ey+5),fill=col);d.line((X(35)+6,ey,1233,ey,1233,sy,1245,sy),fill=col,width=2)
        lab(d,1250,sy,txt,27,col,True,245,"lm")
    lab(d,66,151,"到60岁的账户余额（元）",25,MU,True,460,"lm");lab(d,100,588,"5万条路径的终点分位数；示意图只画了360条；依赖独立同分布等强假设，不是收益预测。",22,MU,False,1360,"lm")
    im.save(FIG/"forest.png")

def fig_survival():
    W,H=1500,650;im=night(W,H);d=ImageDraw.Draw(im)
    lab(d,50,48,"每月取3000元，这笔钱能陪你到几岁？",38,INK,True,1400,"lm")
    lab(d,50,94,"只算这笔个人储蓄，不含基本养老金与其他资产；60岁起每年初取钱，退休期仍假设实际回报均值3%、标准差12%。",23,MU,False,1400,"lm")
    L,R,T,B=104,800,177,512
    def X(a):return L+(R-L)*(a-60)/35
    def Y(p):return B-(B-T)*p
    for p in [0,.25,.5,.75,1]:
        d.line((L,Y(p),R,Y(p)),fill=GRID,width=2);lab(d,L-16,Y(p),f"{int(p*100)}%",23,MU,False,65,"rm")
    for a in [60,65,70,75,80,85,90,95]:lab(d,X(a),B+25,str(a),23,MU,False)
    lab(d,(L+R)/2,590,"年龄（岁）",25,INK,True,400)
    lab(d,57,143,"仍有余额的路径占比",25,MU,True,340,"lm")
    dd=S["drawdown"];order=[("1500",TEAL),("2000",GOLD),("3000",ORANGE),("4000",RED)]
    for k,col in order:
        pts=[(X(60),Y(1))]+[(X(int(a)),Y(v)) for a,v in dd[k]["survival_by_age"].items()]
        d.line(pts,fill=col,width=5,joint="curve")
        for xx,yy in pts:d.ellipse((xx-4,yy-4,xx+4,yy+4),fill=col)
        yat=dd[k]["survival_by_age"]["90"];lab(d,X(90)+14,Y(yat),f"月取{int(k)}元→{round(yat*100)}%",25,col,True,360,"lm")
    # right callout
    d.rounded_rectangle((1130,170,1455,566),radius=22,fill="#10263a",outline="#355367",width=2)
    lab(d,1292,207,"基准：月取3000元",29,INK,True,280);lab(d,1292,261,"到90岁仍有余额",25,MU,False,270);lab(d,1292,326,f"{dd['3000']['success_to90']*100:.1f}%",61,ORANGE,True,265)
    lab(d,1292,393,"在“会花完”的路径里",23,MU,False,280);lab(d,1292,431,"耗尽年龄中位数",23,MU,False,280);lab(d,1292,484,f"{dd['3000']['median_depletion_age_if_fails']:.0f} 岁",45,ORANGE,True,230)
    lab(d,1292,536,"不是现实破产概率",22,MU,False,280)
    lab(d,54,625,"条件性模型结果：只用于比较假设，不是个人寿命预测、收益承诺或理财建议。活着且钱在，才是真保障。",21,MU,False,1420,"lm")
    im.save(FIG/"drawdown.png")

def make_covers():
    paths=trajectories()
    for name,w,h in [("bilibili",1600,900),("xhs",1080,1440),("douyin",1080,1920)]:
        # suminagashi path forest behind text
        yy,xx=np.mgrid[:h,:w].astype("float32");x=xx/w;y=yy/h
        arr=np.stack([6+8*y+6*x,14+13*y+8*x,32+23*y+22*x],axis=2)
        gl=np.exp(-(((x-.82)/.24)**2+((y-.38)/.42)**2))*10
        for c,m in enumerate([.55,.9,1.0]):arr[:,:,c]+=gl*m
        im=Image.fromarray(np.clip(arr,0,255).astype("uint8"));d=ImageDraw.Draw(im)
        rng=random.Random(189)
        # two fans: accumulation opening like a luminous tree; decorative future fan below
        basex=w*.08;basey=h*.85;span=w*.85;top=h*.22
        for i,row in enumerate(paths[:150]):
            v=row[-1]/max(paths[:150,-1]);# raise high outcomes upward
            col=[TEAL,GOLD,PURP,INK][min(3,int(v*4))] 
            pts=[]
            for j in range(36):
                a=j/35;px=basex+span*a;norm=min(1,row[j]/1500000);py=basey-(basey-top)*(norm**.72);pts.append((px,py))
            # darken palette for behind-title readability
            cv=tuple(int(int(col[k:k+2],16)*.58) for k in [1,3,5]);d.line(pts,fill=cv,width=2,joint="curve")
            if i%13==0:d.ellipse((pts[-1][0]-4,pts[-1][1]-4,pts[-1][0]+4,pts[-1][1]+4),fill=col)
        # faint foreground branches/leaves not covering the title centre too much
        for i in range(90):
            r=random.Random(900+i);sx=r.uniform(w*.45,w*.98);sy=h*.92;hmax=r.uniform(h*.08,h*.37);cur=[(sx,sy)]
            for k in range(1,16):
                cur.append((sx+r.uniform(-1,1)*w*.035*k/syx if False else sx+r.uniform(-w*.002,w*.002)*k,sy-hmax*k/15))
            d.line(cur,fill=r.choice(["#254f63","#465b88","#665c87"]),width=1)
        if name=="bilibili":
            lab(d,w/2,56,"用 数 学 看 世 界     /     R E T I R E M E N T   P A T H S",28,TEAL,True,w-85)
            lab(d,w/2,153,"5.68分 · 59.01%的未退休受访者低于6分",39,GOLD,True,w-100)
            lab(d,w/2,290,"每月存1000元",113,INK,True,w-105)
            lab(d,w/2,425,"到60岁，够吗？",131,GOLD,True,w-90)
            lab(d,w/2,566,"从一条复利曲线，到五万条人生路径",51,TEAL,True,w-110)
            lab(d,w/2,754,"你不需要被一个分数吓倒，也值得更好的规则",37,MU,False,w-115)
        elif name=="xhs":
            lab(d,w/2,150,"用数学看世界 / 退休准备",28,TEAL,True,w-85)
            lab(d,w/2,310,"每月存1000元",109,INK,True,w-90)
            lab(d,w/2,450,"到60岁",109,INK,True,w-95)
            lab(d,w/2,590,"够吗？",166,GOLD,True,w-95)
            lab(d,w/2,760,"五万条路径的森林",70,TEAL,True,w-100)
            lab(d,w/2,896,"同样的平均数",70,INK,True,w-100)
            lab(d,w/2,1001,"不同的人生结局",70,GOLD,True,w-100)
            lab(d,w/2,1170,"复利不是承诺",61,PURP,True,w-95)
            lab(d,w/2,1286,"稳定，是给未来多留几条路",51,MU,False,w-100)
            lab(d,w/2,1366,"不是理财建议",32,MU,False,w-100)
        else:
            lab(d,w/2,147,"用数学看世界 / 退休准备",29,TEAL,True,w-90)
            lab(d,w/2,330,"每月存1000元",108,INK,True,w-95)
            lab(d,w/2,469,"到60岁",105,INK,True,w-95)
            lab(d,w/2,615,"够吗？",165,GOLD,True,w-95)
            lab(d,w/2,801,"5万条路径",99,TEAL,True,w-95)
            lab(d,w/2,924,"一条条走给你看",74,PURP,True,w-95)
            lab(d,w/2,1110,"同样的平均数",73,INK,True,w-95)
            lab(d,w/2,1206,"不同的晚年",91,GOLD,True,w-95)
            lab(d,w/2,1378,"早一点 · 多一点 · 留退路",56,MU,True,w-90)
            lab(d,w/2,1480,"更要制度的网兜底",59,ORANGE,True,w-95)
            lab(d,w/2,1760,"用数学看世界",38,MU,False,w-100)
        im.save(MEDIA/f"{name}-cover.png")

def make_pdf():
    pdfmetrics.registerFont(TTFont("CN","C:/Windows/Fonts/msyh.ttc",subfontIndex=0));pdfmetrics.registerFont(TTFont("Bold","C:/Windows/Fonts/msyhbd.ttc",subfontIndex=0));out=OUT/"retirement-paths.pdf";doc=canvas.Canvas(str(out),pagesize=(595,842));doc.setTitle("每月存1000元，到60岁够吗？");doc.setAuthor("用数学看世界")
    def text(x,y,s,size=11,col="#102940",face="CN"):
        assert x+pdfmetrics.stringWidth(s,face,size)<570,(s[:28],x,pdfmetrics.stringWidth(s,face,size));doc.setFillColor(HexColor(col));doc.setFont(face,size);doc.drawString(x,842-y,s)
    def page(i,head):
        if i>1:doc.showPage()
        text(48,44,"用数学看世界    /    RETIREMENT PATHS",10,"#087f85","Bold");text(465,44,"2026.12.22",10,"#5c7183");doc.setStrokeColor(HexColor("#cbdce7"));doc.line(48,785,547,785)
        hs=22
        while pdfmetrics.stringWidth(head,"Bold",hs)>500:hs-=.4
        text(48,112,head,hs,"#0a2033","Bold");text(48,810,"研究札记    /    退休准备 · 复利 · 随机路径 · 长寿风险",9,"#5c7183");text(511,810,f"0{i} / 06",9,"#087f85")
    def sec(y,s):text(48,y,s,14.2,"#087f85","Bold")
    def para(y,s,size=10.7,gap=18.1,col="#102940"):
        import re
        buf=""
        for tok in re.findall(r"[A-Za-z0-9]+(?:[._:/+−–-][A-Za-z0-9]+)*|\s+|.",s):
            if buf and pdfmetrics.stringWidth(buf+tok,"CN",size)>489 and tok not in "，。；、）？！：":
                text(48,y,buf.rstrip(),size,col);y+=gap;buf=""
                if tok.isspace():continue
            buf+=tok
        if buf:text(48,y,buf.rstrip(),size,col);y+=gap
        return y
    def fig(y,name,cap,h=209):
        doc.drawImage(str(FIG/name),48,842-y-h,499,h);return para(y+h+7,cap,9.1,13.4,col="#5c7183")
    page(1,"每月存1000元，到60岁够吗？");text(48,141,"从一张年底缴存提醒，到五万条路径的森林。",11.8,"#486173")
    sec(181,"摘要")
    y=para(207,"2026年末，个人养老金年度缴存进入最后窗口；清华经管与同方全球人寿发布的退休准备指数为5.68（满分10），未退休受访者中59.01%低于6分。但指数衡量的是责任意识、规划认知、计划、储蓄自评等，不是“59%的人会破产”的预测。本文从25岁每月存1000元到60岁的具体问题出发：先算确定性年金，再用均值实际收益3%、年波动12%的五万条随机路径做积累与支取模拟，比较月取1500至4000元到90/95岁的存活比例，并做多存、早存、晚退的敏感性。所有收益参数为示意假设，不是预测、收益承诺或理财建议；模型只算个人储蓄篮子，不含基本养老金等制度保障。")
    sec(y+16,"五个关键结果")
    y+=43
    for t in ["① 确定性月存1000元35年：不计收益本金42万元；实际收益1%/2%/3%时约为50.26/60.64/73.73万元。平滑曲线依赖固定回报假设。","② 示意随机模型到60岁余额：中位数66.77万元；25–75%区间49.55–90.84万元；5%与95%分位约32.66与144.11万元。均值3%不等于人人拿3%。","③ 只靠这个账户、60岁后月取3000元：到90岁仍有余钱的路径约占36.3%；会耗尽的路径中耗尽年龄中位数77岁。这是条件模型结果，不是现实破产概率。","④ 同组市场路径，月存从1000升到1500/2000/3000元，到90岁仍有余钱的比例约64.3%/81.0%/94.4%；25岁开始比35岁开始成功率高，65岁退休高于60岁。","⑤ 报告显示灵活就业平均指数5.43；基本生活缺口22.9%，加重大疾病升至41.6%，加失能照护43.2%。长寿、市场、疾病、照护与就业风险叠加，需公共养老金、医保、年金、个人账户与照护保障共同兜底。"]:
        y=para(y,t,10.45,16.8)
    y=para(y+5,"结论：别只问“够不够”，还要问“哪条路更稳、谁与我一起走”。",col="#087f85")
    print("p1",round(y,1))
    # p2
    page(2,"先把“准备不足”说清楚：不是一场破产判决")
    sec(150,"1  5.68分与59.01%是什么口径");y=178
    y=para(y,"2026年11月26日，清华大学经济管理学院中国保险与风险管理研究中心联合同方全球人寿发布《2026中国居民退休准备指数调研报告》。指数满分10分：8–10为高准备、6–8为中等、低于6为低准备。2026年为5.68，较2025年5.49升0.19，仍落在低准备区间。未退休受访者中低于6分的比例为59.01%，2025为64.88%；所以这是调查分层，不是“全体中国居民59%会破产”，也不是一份个人信用评分。")
    sec(y+14,"认知醒着，行动还没跟上")
    y+=40
    for s in ["认知维度：退休责任意识7.77、财务规划认知7.63、财务问题理解6.30。","行为维度：退休计划完善度4.04、退休储蓄充分度3.86、取得期望收入的信心4.86。","这意味着：大家知道该准备，却缺具体计划、储蓄和信心。指数本身也是自评/态度题加权，“低准备”不等于口袋空，也不等于未来必然贫困。"]:
        y=para(y,s,10.5,17)
    y=para(y+4,"报告聚焦灵活就业：其平均指数5.43，低于一般居民5.68。按年龄、婚姻、收入重比后，储蓄充分度差距从约0.44缩到0.06，但退休责任意识与规划认知差距仍突出：不是一句“你不自律”。研究团队做客观财务测算：基本生活情景22.9%灵活就业家庭有缺口；含常规医疗25.1%；含重大疾病41.6%；含失能照护43.2%。不同就业形态、年龄组有差异。样本与权重、抽样方式细节见报告；媒体报道不能替代原报告方法学审查。",col="#102940")
    sec(y+14,"税收工具：年末提醒到底提醒什么")
    y+=40
    y=para(y,"个人养老金是自愿参加、个人账户、市场化运营的补充制度；2026年度缴费12月31日截止，每年上限12000元，可按月分次一次性，当年未用额度不结转，不是账户资产“清零”。按现行政策缴费在限额内税前扣除、投资收益暂不征税、领取时单独按3%计税。对适用税率高于3%的人税优更有意义；对税率3%或无个税者，税优很小，且资金封闭、投资有风险、不能随时取，不能因为银行礼品或“额度清零”就冲动缴存。税收政策如有变化以主管部门最新口径为准。",col="#102940")
    print("p2",round(y,1))
    # p3
    page(3,"同一笔1000元，为什么会长出不同的数字")
    sec(150,"2  确定性年金：把每个假设都写在明面")
    y=178
    y=para(y,"25岁到60岁共35年、每月留1000元、月初投入。若不计任何收益，本金42万元。若扣掉通胀后的年实际收益恒为r，名义月利率r_m=(1+r)^(1/12)−1，在第420个月末的余额为：FV=1000×[((1+r_m)^420−1)/r_m]×(1+r_m)。这假设每月按时存、收益固定、无费用无税、资金不动用。它算的是条件结果，不是预测。")
    y=fig(y+4,"certainty.png","图1　固定实际收益率0%、1%、2%、3%、5%的确定积累路径；数字均为假设下的终值，不表示可实现投资回报。收益全在通胀后，单位今日购买力。",209)
    y=para(y+3,"数字差很多：1%约50.3万元、2%约60.6万元、3%约73.7万元。再看拿钱：如果60岁时手里有约73.7万元，之后仍按年实际3%的固定收益，月初取款，25年到85岁约可取3517元/月；30年到90岁约3126元/月；要取到95岁则约2854元/月。若每月取4000元，则按该确定模型约在81岁耗尽。注意这些都是“单一账户、固定3%、无其他收入/费用”的算术；3%不是今天的保证利率。",col="#102940")
    sec(y+14,"从“一条线”到“一片森林”")
    y+=40
    y=para(y,"真实收益有波动。即使每年平均回报3%，结果也会因收益高低和出现顺序不同。下面改用年度随机路径：每年初存1.2万元，年实际收益独立服从均值3%、标准差12%的正态分布（把低于−80%的想法截断，概率极小但仍非现实收益模型）。随机抽样5万条，不用一个平均数代替所有命运。",col="#102940")
    print("p3",round(y,1))
    # p4
    page(4,"同一平均数，五万条不同路径")
    sec(150,"3  随机积累模型：分布比点估计更诚实");y=178
    y=para(y,"路径递推：W_{t+1}=(W_t+12000)(1+R_t)，t=0,…,34，W_0=0；R_t iid近似N(0.03,0.12²)，截断下界−0.80。随机种子固定可复现。5万条路径到60岁的均值约74.75万元（与固定3%年复利74.73万元接近），但中位数只有66.77万元：分布右偏，少数极高收益拉高均值；且波动大时复利几何均值会被波动拖低（波动拖累）。只用平均数规划，会让一半以上路径达不到那个“平均数”。")
    y=fig(y+4,"forest.png","图2　5万条路径中的360条抽样；深色带为5–95%与25–75%分位区间，粗线为中位数。回报均值3%、波动12%只是教学参数，不是股票/基金/任何产品的收益预测，路径独立同分布假设也省略了估值、均值回归、胖尾与费用。",209)
    y=para(y+3,"关键分位：5%分位32.66万元；25%49.55万元；中位66.77万元；75%90.84万元；95%144.11万元。90%的路径落在32.66万到144.11万之间，跨度超100万元。风险有两个方向：怕低收益，也让高收益成为可能。少看一个“平均年化多少”的标题，多问：坏年份先来会怎样？最大回撤多大？费用多少？本金能否承受？",col="#102940")
    print("p4",round(y,1))
    # p5
    page(5,"每月取3000元，这笔钱能用到90岁吗？")
    sec(150,"4  从积累转为支取：长寿与耗尽的赛跑");y=178
    y=para(y,"假设60岁积累路径接上独立的新一组同分布收益，月初每年取12×月支出，余额先扣生活费再投资：B_{a+1}=(B_a−12m)(1+R_a)；若B_a<12m则当年耗尽。5万条路径、月取3000元：到90岁（完成30次年度支取）仍有余额的仅36.3%，到95岁为29.9%。会耗尽的路径中，耗尽年龄中位数77岁；耗尽年龄第25–75百分位约73–84岁。这里的“成功”只是模型里账面未耗尽，未考虑基本养老金、医保、配偶收入、住房、遗产等；不是个人寿命预测或现实破产概率。")
    y=fig(y+4,"drawdown.png","图3　月取1500/2000/3000/4000元时各年龄仍有余钱的路径比例。1500元到90岁81.0%，2000元64.3%，2500元48.8%，3000元36.3%，4000元19.4%。所有数字依赖同一组强假设；不能据此决定个人消费或投资。",209)
    y=para(y+3,"为什么不直接说“你该月取多少”？因为合理支出取决于住房是否自有、基本养老金替代率、医疗支出、失能照护、家庭支持、税费和个人偏好。WHO/国家卫健委的人均预期寿命79.25岁是人口期望指标，不是你的寿命表；退休规划要看尾部长寿风险。这里把到90/95岁作为压力情景，不是断言你能活多久。用一条平滑线算复利容易，把长寿、疾病与照护放进来才更接近真实。",col="#102940")
    print("p5",round(y,1))
    # p6
    page(6,"多存、早存、晚退，也要制度托底")
    sec(150,"5  同一组市场路径，只改变一个选择");y=178
    y=para(y,"敏感性固定其他条件、月取3000元至90岁：月储蓄1000/1250/1500/2000/3000元对应成功比例36.3%/51.8%/64.3%/81.0%/94.4%。同样月存1000元，25/30/35岁开始，成功比例36.3%/21.6%/9.0%；晚10年开始，过去的时间无法追回。若把退休从60推迟到65（多5年积累、少5年支取），同样月存/月取下成功率59.6%。这证明行动有价值，但更证明起点不平等：收入、照护负担和健康差的人，可能再“自律”也难补上。")
    sec(y+14,"6  退休不是一个人的算术题")
    y+=41
    y=para(y,"报告提示风险是层叠的：灵活就业家庭在基本生活情景的缺口22.9%，遇重大疾病41.6%，遇失能照护43.2%。所以不要只给年轻人一句“少喝咖啡”；也不能把低指数道德化。可行的制度与个体动作：①公共养老金、医保、企业年金、个人养老金与长期护理保险的多支柱，别让一个账户承担全部；②提高中低收入者参保和缴费可及性，让灵活就业可缴纳、可携带、可查；③金融产品透明费用、适配风险、简单测算，避免拿历史高收益当保证；④早规划、应急金、保险、分散、定期复核；个人养老金税优对高税率者更大，流动性与风险要一起看。")
    sec(y+14,"边界与来源")
    y+=41
    y=para(y,"来源：清华大学经管学院2026-12-02发布会稿；中国经济时报/中国产业经济信息网2026-12-02冯润桓解读；新京报2026-11-27；新浪财经2026-11-26；中国经济周刊2026-12-18、广州市人社局2026-12-15、广西税务2026-07-01、国家卫健委《2025年我国卫生健康事业发展统计公报》。详表见data/sources.json。边界：指数是调研自评，非个人财务审计；模型不是预测、不构成投资/税务/法律建议；收益独立正态/波动固定/无费用无税无通胀变化等假设不真实；未计基本养老金、医保等会低估退休安全性；也未计医疗照护支出会低估风险；模型不是因果关系，敏感性只作机制说明。")
    sec(y+12,"五句话带走")
    y+=42
    for s in ["1. 59.01%是未退休受访者的自评低准备比例，不是会破产的比例；指数是描述工具不是预言。","2. 确定3%下月存1000的终值约73.7万；现实5万条路径中位66.8万、5–95%约32.7–144.1万。","3. 同一账户月取3000元至90岁，示意模型36.3%的路径还有余额；失败路径耗尽年龄中位77岁。","4. 多存、早存、晚退能改变概率，但疾病、失能照护、就业与收入冲击不是个人自律能解决。","5. 别只问够不够，要问哪条路更稳、谁托底：个人账户、公共养老金、医保、年金与照护保障缺一不可。"]:y=para(y,s,10.3,16.6)
    y=para(y+5,"你不需要被一个分数吓倒，也值得更好的规则。",col="#087f85")
    text(48,800,"模型为示意与教学，不是理财建议。详细故事、数据与复现见zhihu.md与README.md。",8.3,"#5c7183");doc.save();assert len(PdfReader(str(out)).pages)==6;print("PDF",out)

def main():fig_certainty();fig_forest();fig_survival();make_covers();make_pdf()
if __name__=="__main__":main()
