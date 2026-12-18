"""Figures, covers and six-page research note for the 270 K superconductor story."""
from __future__ import annotations
import json, math, os, re
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parent; FIG=ROOT/"figures"; MEDIA=ROOT/"media"; OUT=ROOT/"output"/"pdf"
for d in (FIG,MEDIA,OUT,ROOT/"tmp"/"pdfs"): d.mkdir(parents=True,exist_ok=True)
S=json.loads((ROOT/"data"/"summary.json").read_text(encoding="utf-8")); CV=S["conversions"]; ISO=S["isotope"]
navy,teal,orange,red="#142d45","#007b77","#c45e24","#9d3a34"; blue,gold,muted,line,bg="#2a70a8","#c48a19","#536b80","#d2dfe8","#f3f7fa"; dgold="#875d0b"
ink="#17324d"

@lru_cache(maxsize=64)
def font(size,bold=True):
    for n in (["msyhbd.ttc","simhei.ttf"] if bold else ["msyh.ttc","simhei.ttf"]):
        p=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/n
        if p.exists(): return ImageFont.truetype(str(p),int(size))
    raise FileNotFoundError("CJK font")
def lab(d,x,y,s,size=30,col=navy,bold=True,width=1000,anchor="mm"):
    while size>12 and font(size,bold).getlength(s)>width: size-=1
    d.text((int(x),int(y)),s,fill=col,font=font(size,bold),anchor=anchor)
def rr(d,b,fill,outline=None,r=16,w=2): d.rounded_rectangle(tuple(int(x) for x in b),radius=r,fill=fill,outline=outline,width=w)

def make_temperature():
    W,H=1500,650; im=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(im)
    lab(d,60,58,"270K 在哪里？温度上来了，但还在冰点以下",37,navy,True,1350,"lm")
    lab(d,60,102,"开尔文与摄氏只差273.15；常用室温按25℃=298.15K。图中点是各研究成果的近起始尺度。",24,muted,False,1380,"lm")
    L,R=140,1370; xmin,xmax=235,310; y=310
    def X(t): return L+(R-L)*(t-xmin)/(xmax-xmin)
    # cold-blue to warm background strip
    for i in range(240):
        t=xmin+(xmax-xmin)*i/239; sh=xmin+(xmax-xmin)*(i+.5)/240
        q=(sh-xmin)/(xmax-xmin); col=(int(61+183*q),int(136+44*q),int(170-60*q))
        d.rectangle((X(t),y-15,X(t)+(R-L)/240+1,y+15),fill=col)
    for t in (250,270,273.15,298.15):
        xx=X(t); d.line((xx,y-20,xx,y+20),fill=ink,width=3)
    lab(d,X(250),y+54,"250K\n旧纪录 约250K",30,teal,True,240)
    lab(d,X(270),y+52,"270K\n−3.15℃",30,orange,True,180)
    d.line((X(273.15),y+22,X(273.15),y+90),fill=blue,width=2)
    lab(d,X(273.15)+24,y+112,"273.15K 冰点0℃",29,blue,True,270,"lm")
    lab(d,X(298.15),y+54,"298.15K\n25℃ 室温",30,red,True,240)
    # two gap brackets
    lab(d,60,470,"从270K到25℃室温：",29,navy,True,340,"lm"); lab(d,400,470,"还差 28.15 K，只到室温绝对温度的 90.56%",30,orange,True,860,"lm")
    rr(d,(70,515,1430,597),"#e6eef5",line)
    lab(d,750,555,"对应实验压力约 187–272 GPa ≈ 184.5万–268.4万 个大气压，是最深约海沟的1700–2470倍",29,navy,True,1300)
    lab(d,60,622,"所以准确说法是“高压下近冰点的超导转变”，不是常温常压超导；且270K是起始温度附近的约数。",23,muted,False,1390,"lm")
    im.save(FIG/"temperature.png")

def make_definitions():
    W,H=1500,650; im=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(im)
    lab(d,58,58,"同一个“270K”，三种测量口径",37,navy,True,1320,"lm")
    lab(d,58,102,"起始转变、最高零电阻、降温/升温路径是不同量；横向为温度，颜色区分起始与零电阻。",24,muted,False,1380,"lm")
    L,R,top,step=485,1355,205,108; xmin,xmax=230,295
    def X(t): return L+(R-L)*(t-xmin)/(xmax-xmin)
    for t in (230,240,250,260,270,280,290):
        xx=X(t); d.line((xx,190,xx,top+3*step+5),fill=line,width=2); lab(d,xx,top+3*step+28,str(t),24,muted,False)
    lab(d,R,top+3*step+62,"温度 (K)",24,muted,False); 
    rows=[("吉大刘广韬团队","onset>270; zero cool262; zero warm287",orange),("吉大黄晓丽团队","onset>270; zero cool≈236",teal),("马普/中科院国际团队","onset258–267; zero≈243",blue)]
    for i,(name,key,col) in enumerate(rows):
        y=top+i*step; lab(d,60,y-10,name,30,navy,True,390,"lm")
        if i==0:
            d.line((X(270),y,X(291),y),fill=dgold,width=10); arrowhead(d,X(291),y,dgold)
            lab(d,X(291)-8,y-37,"起始 >270K",28,dgold,True,260,"rm")
            d.ellipse((X(262)-14,y+26,X(262)+14,y+54),fill=orange); lab(d,X(262)+23,y+40,"零电阻降温最高262K",26,orange,True,370,"lm")
        elif i==1:
            d.line((X(270),y,X(291),y),fill=dgold,width=10); arrowhead(d,X(291),y,dgold)
            lab(d,X(291)-8,y-37,"起始 >270K（约273K）",28,dgold,True,420,"rm")
            d.ellipse((X(236)-14,y+24,X(236)+14,y+52),fill=teal); lab(d,X(236)+23,y+38,"零电阻最高≈236K",28,teal,True,380,"lm")
        else:
            d.line((X(258),y,X(267),y),fill=dgold,width=12)
            d.line((X(258),y-10,X(258),y+10),fill=dgold,width=4); d.line((X(267),y-10,X(267),y+10),fill=dgold,width=4)
            lab(d,X(267)+20,y,"起始 258–267K",28,dgold,True,300,"lm")
            d.ellipse((X(243)-14,y+24,X(243)+14,y+52),fill=blue); lab(d,X(243)+23,y+38,"零电阻最高≈243K",28,blue,True,390,"lm")
    lab(d,60,625,"数据按三篇论文摘要/新闻稿（刘团队另有升温零电阻最高287K）；只画约数范围，不能用横线直接排名。",21,muted,False,1400,"lm")
    im.save(FIG/"definitions.png")

def arrowhead(d,x,y,col):
    d.polygon([(x,y),(x-18,y-12),(x-18,y+12)],fill=col)

def make_isotope():
    W,H=1500,650; im=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(im)
    lab(d,58,58,"把氢换成氘：72K 降幅像一条同位素“斜率”",37,navy,True,1370,"lm")
    lab(d,58,102,"模型 Tc ∝ M^(−α)，M为氢同位素质量；取报道约数 TH≈270K、降约72K、MD/MH≈1.998。",24,muted,False,1380,"lm")
    L,R,T,B=145,1050,190,520; mmin,mmax=1,2.05; tmin,tmax=185,280
    def X(m): return L+(R-L)*(m-mmin)/(mmax-mmin)
    def Y(t): return B-(t-tmin)/(tmax-tmin)*(B-T)
    for t in (190,200,220,240,260,280):
        d.line((L,Y(t),R,Y(t)),fill=line,width=2); lab(d,L-20,Y(t),str(t),25,muted,False,70,"rm")
    for m in (1.0,1.2,1.4,1.6,1.8,2.0):
        lab(d,X(m),B+28,f"{m:.1f}",25,muted,False)
    lab(d,(L+R)/2,590,"相对原子质量 M / mH（氢=1，氘≈1.998）",30,navy,True,700)
    lab(d,L-10,T-25,"Tc (K)",30,navy,True,200,"lm")
    # measured two-point power-law alpha effective
    a=ISO["alpha_eff"]; mr=ISO["mass_ratio_D_over_H"]; TH=ISO["TH_K"]
    pts=[(X(m),Y(TH*m**(-a))) for m in [1+i*.001 for i in range(1001)]]
    d.line(pts,fill=orange,width=7)
    # harmonic BCS alpha=.5 comparison
    pb=[(X(m),Y(TH*m**(-.5))) for m in [1+i*.001 for i in range(1001)]]
    d.line(pb,fill=teal,width=4)
    # dotted styles ignored; label ends
    d.ellipse((X(1)-13,Y(TH)-13,X(1)+13,Y(TH)+13),fill=orange,outline=ink,width=3)
    d.ellipse((X(mr)-15,Y(198)-15,X(mr)+15,Y(198)+15),fill=orange,outline=ink,width=3)
    lab(d,X(1)+25,Y(TH)-33,"H：约270K",34,orange,True,290,"lm")
    lab(d,X(mr)-20,Y(198)+39,"D：约198K",34,orange,True,280,"rm")
    lab(d,X(mr)+15,Y(ISO["bcs_predicted_drop_K"])-24,"BCS α=0.5 → 预测约191K",27,teal,True,410,"lm")
    # right explanation card
    rr(d,(1080,212,1440,500),"#e7f0f6",line,r=22)
    lab(d,1260,250,"两点估算",31,navy,True,300)
    lab(d,1260,310,"α≈0.448",57,orange,True,320)
    lab(d,1260,363,"TH用273K：α≈0.442",29,muted,False,310)
    lab(d,1260,410,"观测降幅≈72K",32,orange,True,300)
    lab(d,1260,460,"谐波BCS α=0.5：降约79K",29,teal,True,320)
    lab(d,60,627,"只是用报道近似值做的量级检验：72K没有给出误差棒，不能把0.448当精密常数；与0.5同量级≠证明全部机制。",23,muted,False,1390,"lm")
    im.save(FIG/"isotope.png")

def make_figures(): make_temperature(); make_definitions(); make_isotope()


def make_pdf():
    pdfmetrics.registerFont(TTFont("CN","C:/Windows/Fonts/msyh.ttc",subfontIndex=0)); pdfmetrics.registerFont(TTFont("Bold","C:/Windows/Fonts/msyhbd.ttc",subfontIndex=0))
    out=OUT/"superconductor-270k.pdf"; doc=canvas.Canvas(str(out),pagesize=(595,842)); doc.setTitle("270K超导：温度纪录、百万大气压与同位素斜率"); doc.setAuthor("用数学看世界")
    def text(x,y,s,size=11,col=navy,face="CN"):
        assert x+pdfmetrics.stringWidth(s,face,size)<570,(s[:24],x,pdfmetrics.stringWidth(s,face,size))
        doc.setFillColor(HexColor(col)); doc.setFont(face,size); doc.drawString(x,842-y,s)
    def page(i,head):
        if i>1: doc.showPage()
        text(48,46,"用数学看世界    /    HIGH-PRESSURE SUPERCONDUCTOR",10,teal,"Bold"); text(462,46,"2026.12.18",10,muted)
        doc.setStrokeColor(HexColor(line)); doc.line(48,782,547,782); text(48,107,head,22,navy,"Bold"); doc.line(48,788,547,788)
        text(48,809,"研究札记    /    La–Sc–H · 高压 · 声子",9,muted); text(511,809,f"0{i} / 06",9,teal)
    def sec(y,s): text(48,y,s,14.2,teal,"Bold")
    def para(y,s,size=10.8,gap=18.6,col=navy):
        buf=""
        for tok in re.findall(r"[A-Za-z0-9]+(?:[._:/+−-][A-Za-z0-9]+)*|\s+|.",s):
            if buf and pdfmetrics.stringWidth(buf+tok,"CN",size)>489 and tok not in "，。；、）？！：":
                text(48,y,buf.rstrip(),size,col); y+=gap; buf=""
                if tok.isspace(): continue
            buf+=tok
        if buf: text(48,y,buf.rstrip(),size,col); y+=gap
        return y
    def fig(y,name,cap,h=210):
        doc.drawImage(str(FIG/name),48,842-y-h,499,h); return para(y+h+7,cap,9.2,14,col=muted)
    def link(url,y): doc.linkURL(url,(48,842-y-4,546,842-y+10),relative=0)
    ctx={"NAVY":navy,"TEAL":teal,"GOLD":dgold,"ORANGE":orange,"MUTED":muted}
    # 1
    page(1,"270K 超导刷屏：先别喊“常温常压”")
    text(48,137,"从三篇 La–Sc–H 氢基超导论文看温度、压力和一条同位素数学题",12.4,muted); sec(177,"摘要")
    y=para(204,"2026 年 12 月 17 日，新华社报道吉林大学刘广韬、黄晓丽两个团队在高压氢基超导取得进展：分别独立观测到 270K（约 −3℃）及以上的超导转变，两项成果以独立论文同期发表于《自然》。同一天，马普所/中科院物理所等国际团队也在《自然》报告 La–Sc–H 在高压下的超导起始转变温度 258–267 K。三支团队的工作指向同一个三元富氢体系，但温度的定义、最高零电阻值与测量路径并不相同。本文只做三件事：把温度与压力换算清楚；把“起始、零电阻、升温/降温”分开；用氢氘替换的 72K 降幅估算同位素指数，并说明它和 BCS 声子图像的相似与边界。结论是：这是高压下接近冰点的真实科学进展，不是常温常压超导已经实现，也不能仅凭一个 270K 标题推断产业化。",10.55,18.3)
    text(48,y+12,"关键词    超导    /    氢化物    /    高压    /    同位素效应    /    声子",10,muted); sec(y+55,"1   三篇论文说了什么")
    y+=84
    y=para(y,"刘广韬团队制备六方结构 LaSc2H24，在 13 组独立样品中重复观测到 270K 以上转变；黄晓丽团队研究立方三元 La–Sc–H，报道约 273K、氢氘替换降约 72K，并用金兹堡–朗道模型外推上临界场约 130T。国际团队用聚焦离子束原位制备/转移 LaSc2 微结构，在 240–260 GPa 得到起始 258–267K、最高零电阻约 243K。不同论文各有侧重点，不能把三篇的峰值、起始、零电阻混成一个单一纪录口径。")
    y=para(y+2,"报道的历史坐标：此前二元 LaH10 保持约 250K（−23℃）纪录；这次 270K 附近把它提高约 20K，黄晓丽团队称同压力下比 LaH10 最高提升约 35K。Nature 新闻与 Science News 都同时强调：三支独立团队、结果大致相近，提高了可信度；但高压氢化物领域过去有争议甚至撤稿案例，仍须严格复核。",col=muted)
    print("page1",round(y,1))
    # 2
    page(2,"温度与压力：270K到底有多“室温”？"); sec(149,"2   两道单位换算")
    y=177
    y=para(y,"开尔文与摄氏刻度只差常数：T(℃)=T(K)−273.15。所以 270K=−3.15℃，272K=−1.15℃，273K=−0.15℃，273.15K=0℃。常用“25℃室温”等于 298.15K，270K 比它低 28.15K，只到其绝对温度的 90.56%；比 20℃（293.15K）低 23.15K。Physically 270K 是“接近冰点”，并非严格室温。")
    y=para(y+2,"压力：1 GPa=10^9 Pa=9.8692×10^5 atm。三篇论文涉及的 187–272 GPa 约等于 184.5万–268.4万 个大气压；就按论文主区间 195–268 GPa 也是约192.5万–264.5万 atm。以 110 GPa≈0.11 GPa 的深海海沟压力作比不恰当：吉帕不是百帕；准确地说比约0.11 GPa的深海沟高约1700–2470倍。")
    y=fig(y+12,"temperature.png","图 1　开尔文与摄氏的刻度换算：270K 低于冰点，25℃室温还差28.15K；三篇报告的实验压力约187–272GPa。")
    y=para(y+7,"注意“270K”作为起始温度的近似尺度常与“>270K”的表述并用；不是每个样品在270K都保持零电阻。把开头标题的‘−3℃’当成精确测量值也不对，它是270K换算出的约数。")
    print("page2",round(y,1))
    #3
    page(3,"同一个270K，为什么零电阻温度不一样？"); sec(149,"3   起始、零电阻与热滞回")
    y=175
    y=para(y,"把电阻对温度画一条曲线，通常不会在某个温度垂直跳成零：先出现偏离正常电阻的‘起始’温度，电阻继续下降，再到‘零电阻’温度。文章表头抓哪一个点，结果可以差几十K。三篇论文摘要的公开值并不完全一样：")
    y=fig(y+14,"definitions.png","图 2　三篇 Nature 论文公开摘要中的温度口径。仅按摘要/团队新闻稿绘制约数与范围；刘广韬团队还报道升温零电阻最高287K，未画在条上。不同温度不是可直接排名的实测点集。")
    y=para(y+8,"看数字：刘团队起始>270K，降温最高零电阻262K、升温287K；黄团队起始>270K（校方新闻稿写273K），最高零电阻约236K；国际团队起始258–267K、最高零电阻约243K。头两条的“起始270K”与“零电阻236K”差至少34K。升温287K又高于起始>270K，看似矛盾，可能来自热滞回、判据与扫描方向；没有原始曲线和统一协议，不能硬拼成一个异常喜讯。")
    y=para(y+2,"物理上，这种宽过渡带常与样品不均匀、相纯度、接触电阻、局部超导区先后连通有关。起始温度对局部区域极敏感；零电阻要跨样品形成连通超导通路，所以后者通常更低。不同团队、不同压力与合成路线会改变这条过渡带宽度。这里不是证实某一种微观解释，只说明比较时先问‘哪个温度’。",col=muted)
    print("page3",round(y,1))
    #4
    page(4,"氢换成氘，为什么超导温度掉72K？"); sec(149,"4   同位素指数的两点估算")
    y=175
    y=para(y,"黄晓丽团队的证据链之一是同位素替换：把氢替换成质量约两倍的氘后，超导转变温度降低约72 K。若同位素效应可用单指数幂律近似 Tc∝M^(−α)，对氢/氘两点取对数：α = −[ln(T_D/T_H)]/[ln(M_D/M_H)]。取报道的起始约270K，替换后约198K，原子质量比1.99846，得 α≈0.448。若将TH取273K（团队新闻稿的约值），TD≈201K，得α≈0.442。")
    y=fig(y+14,"isotope.png","图 3　两点估算 Tc∝M^(−α)：橙色为按约270K→约198K拟合的α≈0.448；青线为简单谐波BCS预期的α=0.5（从270K下降到约191K）。72K是报道约数，没有误差条；这不是高精度拟合。")
    y=para(y+8,"在简单弱耦合 BCS 图像中，Tc∝ω_D，而晶格振动频率ω_D∝M^(−1/2)，所以α≈0.5，270K会降到约191K，即降约79K。报道的72K对应α约0.44–0.45，和0.5同一量级、方向正确，但比0.5小约10%。这给‘氢晶格振动（声子）参与电子配对’提供了强支持，却不能仅凭两个数证明整个配对机制；真实材料有非谐性、电子结构随同位素变化、相结构/压力误差等，都会让有效α偏离0.5。")
    y=para(y+2,"另一个常见误区：α里的 M 是发生同位素替换的氢原子质量，不是把整个 La–Sc–H 式量乘2。若错用总式量，质量只变约1%，会算出α约50这种荒谬数字。同位素效应只直接替换某一元素，且氢在晶格中的非简谐运动会让简单质量律成为有效近似。",col=muted)
    print("page4",round(y,1))
    #5
    page(5,"为什么超导：声子、磁场与高压证据链"); sec(149,"5   机制图像与实验旁证")
    y=176
    y=para(y,"常规 BCS 直觉：电子经过晶格时吸引正电离子实，晶格畸变传播；第二个电子被畸变吸引，两个电子形成一个较松的库珀对。电子—声子耦合越强、特征声子频率越高，Tc往往越高。氢是最轻元素，氢笼化合物有高频振动；三元 La–Sc–H 中，钪与镧价电子构型相近但更轻更小，可调局域结构并软化某些声子模式，改善电声耦合。2024年的 LaSc2H24 理论预测随后被刘广韬团队实验验证，是‘设计—合成—测量’的一条完整闭环。")
    y=para(y+2,"光看到电阻掉下去还不够，研究还做了磁场下测量：磁场增强时Tc被压低，符合第二类超导体的磁场响应。黄晓丽团队用金兹堡–朗道模型外推，上临界场约130T。要强调：130T是超导被磁场压制的临界场尺度，不是器件平时要工作在130T；用MRI的1.5–7T来类比能说明它很强，但不能推出成产品。")
    y=para(y+2,"高压合成也不简单：把La–Sc合金与氨硼烷等前驱体装入金刚石对顶砧，激光加热反应；同步辐射X射线衍射验证六方晶格与预测吻合。国际团队还用聚焦离子束制作微米级LaSc2前驱体并原位转移。证据从零电阻、磁场抑制、同位素位移到结构衍射相互支撑，比单条电阻曲线更扎实。")
    sec(y+24,"6   三支独立团队、历史争议与可重复性")
    y+=53
    y=para(y,"高压氢化物超导过去有争议甚至造假案例，所以这次三组在12月16日同时发表、不同样品和实验路线给出相近结果，对可信度非常重要。但‘有问题就撤稿’的历史提醒我们：仍需原始电阻曲线、压力标定、实验细节与独立复现。本文对数字只做摘要级复算，没拿原始数据拟合过渡曲线，因此把270K称‘报告的近起始尺度’，不称‘公认室温超导材料’。")
    print("page5",round(y,1))
    #6
    page(6,"它改变了什么，又没有改变什么"); sec(149,"7   离应用还差哪几步")
    y=178
    y=para(y,"若真正实现常压高温超导，潜在用途包括低损耗输电、强磁场磁体、医疗成像、电机、磁悬浮、聚变磁体等。但这项工作的条件仍是187–272GPa、微米样品、实验室激光加热装置；零电阻温度和起始温度也有差别。离电网、医院、磁悬浮的商业部署很远。它是常温常压超导研究的重要一步，不是已实现‘室温超导’的工程突破，不构成投资建议。")
    y=para(y+2,"下一步看四个硬指标：①把压力从百万大气压降到可工程化甚至常压；②让零电阻温度也能超过室温并稳定；③样品宏量、可重复、纯相；④临界电流、上临界场、交流损耗与成本。只追标题的起始K数是算术；把材料能否离开金刚石对顶砧讲清才是工程。")
    sec(y+24,"8   可以带走的四句话")
    y+=54
    for s in ["① 270K=−3.15℃，到25℃室温还差28.15K；不是常温常压超导。",
              "② 实验压力约187–272GPa，等于184.5万–268.4万个大气压，约深海沟的1700–2470倍。",
              "③ 同称270K：起始、降温/升温、最高零电阻是不同量；有报236K/243K/262K，另有升温287K。",
              "④ H→D约降72K，用Tc∝M^(−α)得α≈0.44–0.45，与BCS的0.5同量级，支持声子参与但非完整证明。"]:
        y=para(y,s,size=10.8,gap=18.2)
    txt="资料来源"; text(48,y+17,txt,10.3,teal,"Bold")
    refs=[("[1] 新华社：我国科研团队刷新超导转变温度纪录，2026-12-17。","https://tech.cnr.cn/gstj/20261217/t20261217_527906814.shtml"),
          ("[2] Liu et al. Evidence for superconductivity above 270 K… Nature (2026). s41586-026-11438-y","https://www.nature.com/articles/s41586-026-11438-y"),
          ("[3] Huang et al. Evidence for superconductivity onset at about 270 K… Nature (2026). s41586-026-11437-z","https://www.nature.com/articles/s41586-026-11437-z"),
          ("[4] Du et al. Evidence for superconductivity onset close to 270 K… Nature (2026). s41586-026-11367-w","https://www.nature.com/articles/s41586-026-11367-w"),
          ("[5] 中科院物理所：与德国马普所合作发现LaSc₂H₂₄近室温超导体，2026-12-17。","https://www.iop.cas.cn/xwzx/kydt/202612/t20261217_8326281.html"),
          ("[6] Nature News / Science News；报告口径、上临界场等团队新闻稿见 data/sources.json。","https://www.nature.com/articles/d41586-026-04102-y")]
    for i,(s,url) in enumerate(refs):
        yy=y+36+i*13.5; text(48,yy,s,8.1,muted); link(url,yy)
    text(48,791,"全部换算、假设、边界与代码见 superconductor-270k/README.md；原始电阻曲线未用于拟合。",8.3,muted)
    print("page6",round(y,1))
    doc.save(); assert len(PdfReader(str(out)).pages)==6; print("PDF",out)


def make_covers():
    import numpy as np
    for name,w,h in [("bilibili",1600,900),("xhs",1080,1440),("douyin",1080,1920)]:
        yy,xx=np.mgrid[:h,:w].astype("float32"); gx,gy=xx/w,yy/h
        r=8+18*gy+10*gx; g=20+28*gy+12*gx; b=35+38*gy+22*gx
        glow=np.exp(-(((gx-.85)/.45)**2+((gy-.48)/.45)**2)); r+=glow*48; g+=glow*28; b+=glow*6
        im=Image.fromarray(np.clip(np.stack([r,g,b],axis=-1),0,255).astype("uint8"),"RGB"); d=ImageDraw.Draw(im); cx=w//2
        lab(d,cx,int(h*.07),"用 数 学 看 世 界     /     H I G H - P R E S S U R E",29 if w>1200 else 25,"#61e4d2",True,w-90)
        if name=="bilibili":
            lab(d,cx,178,"《自然》三篇论文 · La–Sc–H 高压超导",46,"#ffbd63",True,w-100)
            lab(d,cx,326,"270K 超导刷屏",139,"#fff7e8",True,w-100)
            lab(d,cx,489,"先别喊“常温常压”",119,"#ffbd63",True,w-100)
            lab(d,cx,622,"−3.15℃  ·  约187–272 GPa  ·  氢换氘降约72K",51,"#61e4d2",True,w-100)
            lab(d,cx,755,"温度纪录是真的，百万大气压也是真的",43,"#ffad7d",True,w-100)
        elif name=="xhs":
            lab(d,cx,190,"《自然》三篇论文 · La–Sc–H",39,"#ffbd63",True,w-100)
            lab(d,cx,344,"270K 超导",138,"#fff7e8",True,w-80)
            lab(d,cx,514,"刷屏了",151,"#ffbd63",True,w-100)
            lab(d,cx,680,"但先别急着喊",84,"#61e4d2",True,w-100)
            lab(d,cx,798,"“常温常压”",100,"#ffad7d",True,w-100)
            lab(d,cx,970,"−3.15℃",115,"#ffbd63",True,w-100)
            lab(d,cx,1100,"约184万–268万个大气压",67,"#fff7e8",True,w-100)
            lab(d,cx,1230,"氢换氘，Tc降约72K → α≈0.45",52,"#61e4d2",True,w-95)
            lab(d,cx,1350,"温度是真的；压力也是真的。",42,"#a9c3d9",False,w-100)
        else:
            lab(d,cx,228,"《自然》三篇论文 · 高压超导",47,"#ffbd63",True,w-95)
            lab(d,cx,417,"270K 超导",195,"#fff7e8",True,w-100)
            lab(d,cx,627,"刷屏了",182,"#ffbd63",True,w-100)
            lab(d,cx,827,"先别急着喊",97,"#61e4d2",True,w-100)
            lab(d,cx,969,"“常温常压”",113,"#ffad7d",True,w-100)
            lab(d,cx,1170,"−3.15℃",142,"#ffbd63",True,w-100)
            lab(d,cx,1332,"约两百万个大气压",80,"#fff7e8",True,w-95)
            lab(d,cx,1483,"氢换氘降约72K",72,"#61e4d2",True,w-95)
            lab(d,cx,1630,"真进步，但不是常温常压超导",51,"#a9c3d9",True,w-95)
        im.save(MEDIA/f"{name}-cover.png")

def main():
    make_figures(); make_pdf(); make_covers(); print("figures, PDF and covers written")

if __name__=="__main__": main()
