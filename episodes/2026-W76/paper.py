"""Three figures, covers, and six-page report for the 3FS cache-economics episode."""
from __future__ import annotations
import json, math, os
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
S=json.loads((ROOT/"data"/"summary.json").read_text(encoding="utf8")); B=S["conversions"]; M=S["cost_model"]
navy,teal,orange,red,blue,gold,muted,line,bg,ink="#122940","#007e79","#c75a20","#9c3433","#286fb0","#bb8419","#536b80","#d3dfe8","#f4f8fb","#17324d"

@lru_cache(64)
def font(sz,bold=True):
    for n in (["msyhbd.ttc","simhei.ttf"] if bold else ["msyh.ttc","simhei.ttf"]):
        p=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/n
        if p.exists(): return ImageFont.truetype(str(p),int(sz))
    raise FileNotFoundError("CJK font")
def lab(d,x,y,s,size=30,col=navy,bold=True,width=1200,anchor="mm"):
    while size>12 and font(size,bold).getlength(s)>width: size-=1
    d.text((int(x),int(y)),s,fill=col,font=font(size,bold),anchor=anchor)

def fig_scale():
    W,H=1500,650; im=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(im)
    lab(d,55,54,"三个大数字，换成人话",38,navy,True,1350,"lm")
    lab(d,55,99,"100万亿是每天的服务量；100PiB只是1EiB总存储的一部分。TiB/PiB/EiB按1024进制。",24,muted,False,1390,"lm")
    cards=[("100 万亿 Token / 天","平均 ≈ 11.57 亿 Token / 秒",teal),("1 EiB 总存储","≈ 115.29 万 TB（十进制）",blue),("100 PiB KV Cache","≈ 11.26 万 TB；占总量 9.77%",gold)]
    for i,(a,b,c) in enumerate(cards):
        x=60+i*470; d.rounded_rectangle((x,142,x+445,310),radius=20,fill="#e5eef5",outline=c,width=2)
        lab(d,x+222,198,a,42,c,True,415); lab(d,x+222,263,b,28,navy,True,415)
    # Storage bar
    lab(d,60,355,"把 1 EiB 想成 1024 份 PiB：KV Cache 占 100 份",29,navy,True,1000,"lm")
    bx,by,bw=60,391,1380; d.rounded_rectangle((bx,by,bx+bw,by+49),radius=10,fill="#cadbe8")
    cw=bw*100/1024; d.rounded_rectangle((bx,by,bx+cw,by+49),radius=10,fill=gold)
    lab(d,bx+cw+18,by+25,"缓存之外：约 924 PiB",29,muted,True,700,"lm")
    lab(d,bx+cw/2,by+67,"KV Cache 100 PiB",27,"#77530b",True,cw+70)
    # Bandwidth strip
    d.rectangle((60,493,1440,586),fill="#e5eef5")
    lab(d,77,539,"读带宽：平均 6.3 TiB/s，峰值 10.8 TiB/s → 平均是峰值的 58.3%",33,navy,True,1356,"lm")
    lab(d,60,618,"同一专用实例：300 台存储节点 · 中位读延迟 14.7 ms · 周均命中率 95.0%–97.6%",25,muted,False,1400,"lm")
    im.save(FIG/"scale.png")

def fig_cost():
    W,H=1500,650; im=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(im)
    lab(d,55,53,"为什么 95%→99% 不是省 80%，而是约 57%？",37,navy,True,1380,"lm")
    lab(d,55,99,"模型：C(h)=αh+(1−h)。未命中重算成本=1；命中取数成本=α；用论文给出的 57% 反解 α≈0.0198。",23,muted,False,1400,"lm")
    x0,wmax=110,1130; y1,y2=227,377; hbar=90
    # bar lengths relative to C(0.95)=1
    f95=M["hitcost_share_at95"]; m95=M["misscost_share_at95"]
    f99=M["hitcost_share_at99"]*M["ratio_C99_C95"]; m99=M["misscost_share_at99"]*M["ratio_C99_C95"]
    # full at h=.95 normalised to 1: bar95 hit segment alpha*.95 / C95 ; miss segment .05/C95
    lab(d,60,y1-40,"命中率 95%：总成本归一为 1",30,navy,True,700,"lm")
    d.rounded_rectangle((x0,y1,x0+wmax*f95,y1+hbar),radius=14,fill=teal); d.rounded_rectangle((x0+wmax*f95,y1,x0+wmax,y1+hbar),radius=14,fill=orange)
    lab(d,x0+wmax*f95/2,y1+hbar/2,"缓存取数 27.3%",29,"white",True,wmax*f95-10)
    lab(d,x0+wmax*(f95+m95/2),y1+hbar/2,"未命中重算 72.7%",34,"white",True,wmax*m95-10)
    lab(d,60,y2-40,"命中率 99%：总成本只剩 43%",30,navy,True,700,"lm")
    d.rounded_rectangle((x0,y2,x0+wmax*f99,y2+hbar),radius=14,fill=teal); d.rounded_rectangle((x0+wmax*f99,y2,x0+wmax*(f99+m99),y2+hbar),radius=14,fill=orange)
    lab(d,x0+wmax*f99/2,y2+hbar/2,"命中的取数成本",27,"white",True,wmax*f99-10)
    lab(d,x0+wmax*(f99+m99/2),y2+hbar/2,"未命中",24,"white",True,wmax*m99+15)
    lab(d,x0+wmax+28,y1+hbar/2,"总成本 100%",28,muted,True,230,"lm")
    lab(d,x0+wmax*(f99+m99)+28,y2+hbar/2,"43%",48,orange,True,220,"lm")
    # arrows explanation
    d.line((x0,522,x0+wmax,522),fill=line,width=3)
    lab(d,x0+wmax/2,561,"未命中比例：5%→1%（少 80%）　｜　总成本：100%→43%（少 57%）",34,navy,True,1200)
    lab(d,x0+wmax/2,615,"α≈0.0198：命中一次的成本≈重算一次的 2%。重算贵约50.6倍，但取数成本不为零。",25,orange,True,1350)
    im.save(FIG/"cost.png")

def fig_sens():
    W,H=1500,650; im=Image.new("RGB",(W,H),bg); d=ImageDraw.Draw(im)
    lab(d,55,53,"缓存越贵，57% 的甜点越难拿",37,navy,True,1370,"lm")
    lab(d,55,99,"把命中率固定在 95%→99%，只改变 α（一次命中取数成本÷一次未命中重算成本）。",24,muted,False,1380,"lm")
    L,R,T,B=170,1340,180,505; amax=.2; rmax=.8
    def X(a): return L+(R-L)*a/amax
    def Y(r): return B-(B-T)*r/rmax
    for r in (0,.2,.4,.57,.8):
        d.line((L,Y(r),R,Y(r)),fill=line,width=2); lab(d,L-25,Y(r),f"{int(round(r*100))}%",26,muted,False,85,"rm")
    for a in (0,.05,.10,.15,.20): lab(d,X(a),B+32,f"{a:.2f}",26,muted,False)
    lab(d,(L+R)/2,581,"α = 命中时取数成本 / 未命中时重算成本",29,navy,True,800)
    lab(d,72,T-24,"成本降幅",27,navy,True,140,"lm")
    pts=[]
    for i in range(401):
        a=amax*i/400; lo=modelcost(.95,a); hi=modelcost(.99,a); pts.append((X(a),Y(1-hi/lo)))
    d.line(pts,fill=orange,width=7)
    # reported anchor
    ra=M["alpha_derived"]; rr=M["reduction_model"]; xx=X(ra); yy=Y(rr)
    d.ellipse((xx-15,yy-15,xx+15,yy+15),fill=navy,outline="white",width=3)
    d.line((L,Y(.57),R,Y(.57)),fill=teal,width=2)
    lab(d,xx+27,yy-43,"论文所述：α≈0.0198 → 省57%",34,orange,True,620,"lm")
    # annotations endpoints
    lab(d,R-10,Y(.8)-10,"α=0：免费用缓存才会省80%",28,teal,True,620,"rm")
    lab(d,X(.1)+22,Y(.365)-44,"α=0.10：只省约37%",29,muted,True,480,"lm")
    lab(d,60,625,"曲线由 C(h)=αh+(1−h) 计算；α 为说明用参数，不是DeepSeek经审计的成本结构。",23,muted,False,1400,"lm")
    im.save(FIG/"sensitivity.png")

def modelcost(h,a): return a*h+(1-h)

def make_figures(): fig_scale(); fig_cost(); fig_sens()

def make_covers():
    import numpy as np
    for name,w,h in [("bilibili",1600,900),("xhs",1080,1440),("douyin",1080,1920)]:
        yy,xx=np.mgrid[:h,:w].astype("float32"); gx,gy=xx/w,yy/h
        r=6+9*gy+5*gx; g=17+24*gy+12*gx; b=32+37*gy+22*gx
        glow=np.exp(-(((gx-.82)/.42)**2+((gy-.16)/.5)**2)); r+=glow*7; g+=glow*22; b+=glow*29
        im=Image.fromarray(np.clip(np.stack([r,g,b],axis=-1),0,255).astype("uint8"),"RGB"); d=ImageDraw.Draw(im); cx=w//2
        lab(d,cx,int(h*.07),"用 数 学 看 世 界     /     C A C H E   E C O N O M I C S",29 if w>1200 else 24,"#61e4d2",True,w-80)
        if name=="bilibili":
            lab(d,cx,170,"DeepSeek 3FS vnext · 100万亿 Token/日",49,"#ffbd63",True,w-100)
            lab(d,cx,326,"95% 都从缓存取",130,"#fff7e8",True,w-100)
            lab(d,cx,483,"为什么只省 57%？",123,"#ffbd63",True,w-100)
            lab(d,cx,622,"命中率95%→99% · 未命中少80% · 总成本只降57%",46,"#61e4d2",True,w-100)
            lab(d,cx,754,"一笔 AI 存储账，一道一元一次方程",46,"#ffad7d",True,w-100)
        elif name=="xhs":
            lab(d,cx,186,"DeepSeek 3FS vnext 论文",42,"#ffbd63",True,w-100)
            lab(d,cx,335,"每天 100 万亿",117,"#fff7e8",True,w-70)
            lab(d,cx,482,"Token",143,"#ffbd63",True,w-100)
            lab(d,cx,650,"95% 从缓存取",104,"#61e4d2",True,w-90)
            lab(d,cx,790,"为什么只省 57%？",88,"#ffad7d",True,w-95)
            lab(d,cx,970,"95% → 99%",125,"#ffbd63",True,w-100)
            lab(d,cx,1110,"未命中少 80%",80,"#fff7e8",True,w-100)
            lab(d,cx,1224,"总成本却只降约 57%",79,"#fff7e8",True,w-100)
            lab(d,cx,1350,"反解：命中成本≈重算的 2%",54,"#61e4d2",True,w-90)
        else:
            lab(d,cx,225,"DeepSeek 3FS vnext",60,"#ffbd63",True,w-90)
            lab(d,cx,410,"每天",90,"#a9c3d9",True,w-100)
            lab(d,cx,555,"100 万亿",176,"#fff7e8",True,w-70)
            lab(d,cx,725,"Token",142,"#ffbd63",True,w-100)
            lab(d,cx,908,"95% 从缓存取",105,"#61e4d2",True,w-80)
            lab(d,cx,1110,"95% → 99%",120,"#ffbd63",True,w-80)
            lab(d,cx,1275,"为何只省 57%？",101,"#ffad7d",True,w-90)
            lab(d,cx,1450,"未命中少80%",80,"#fff7e8",True,w-100)
            lab(d,cx,1555,"总成本只降约57%",80,"#fff7e8",True,w-100)
            lab(d,cx,1720,"反解：命中成本≈重算的 2%",54,"#61e4d2",True,w-92)
        im.save(MEDIA/f"{name}-cover.png")

def make_pdf():
    pdfmetrics.registerFont(TTFont("CN","C:/Windows/Fonts/msyh.ttc",subfontIndex=0)); pdfmetrics.registerFont(TTFont("Bold","C:/Windows/Fonts/msyhbd.ttc",subfontIndex=0))
    out=OUT/"deepseek-3fs.pdf"; doc=canvas.Canvas(str(out),pagesize=(595,842)); doc.setTitle("每天100万亿Token，95%从缓存取：DeepSeek 3FS的存储成本算术"); doc.setAuthor("用数学看世界")
    def text(x,y,s,size=11,col=navy,face="CN"):
        assert x+pdfmetrics.stringWidth(s,face,size)<570,(s[:24],x,pdfmetrics.stringWidth(s,face,size))
        doc.setFillColor(HexColor(col)); doc.setFont(face,size); doc.drawString(x,842-y,s)
    def page(i,head):
        if i>1: doc.showPage()
        text(48,46,"用数学看世界    /    CACHE ECONOMICS",10,teal,"Bold"); text(455,46,"2026.12.20",10,muted)
        doc.setStrokeColor(HexColor(line)); doc.line(48,782,547,782); text(48,107,head,22,navy,"Bold"); doc.line(48,788,547,788)
        text(48,809,"研究札记    /    DeepSeek 3FS vnext · KV Cache · 存储成本",9,muted); text(511,809,f"0{i} / 06",9,teal)
    def sec(y,s): text(48,y,s,14.2,teal,"Bold")
    def para(y,s,size=10.8,gap=18.6,col=navy):
        import re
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
    # 01
    page(1,"每天100万亿Token，95%从缓存取：一笔AI存储账")
    text(48,137,"命中率从95%到99%：未命中少80%，为什么总成本只降约57%？",12.4,muted); sec(177,"摘要")
    y=para(204,"2026年12月18—19日，DeepSeek把分布式文件系统3FS的vnext分支设为GitHub默认，并随分支发布15页系统论文。论文不是发布新模型，而是公开AI基础设施的存储底座：数据预处理、训练检查点和推理KV Cache。论文报告：DeepSeek日均服务超过100万亿Token，3FS合计存储约1EiB数据，其中约100PiB专门存KV Cache；300台存储节点，平均聚合读带宽6.3TiB/s、峰值10.8TiB/s，单请求中位读延迟14.7ms。一周生产观测里，V4-Flash平均命中率约95.0%，V4-Pro约97.6%。论文称命中率从95%提高到99%可让用户输入成本再降约57%。本文只做公开数字的算术：换算规模、解释KV Cache是什么、用两成本模型拆开57%，并标出模型边界。",10.55,18.2)
    sec(y+15,"五个关键数字")
    y+=42
    for s in ["① 100万亿Token/日÷86400秒≈11.57亿Token/秒。","② 1EiB=2^60字节≈115.29万TB；100PiB≈11.26万TB，占总量9.77%。","③ 命中率：V4-Flash周均≈95.0%（最低>92%），V4-Pro≈97.6%（最低>96.3%）。","④ 读均6.3、峰10.8TiB/s；写均530GiB/s；中位读延迟14.7ms。","⑤ 论文：命中率95%→99%，用户输入成本约−57%。"]:
        y=para(y,s,size=10.6,gap=17.4)
    y=para(y+3,"所有数字是DeepSeek自家生产集群的报告值（来源[1]），非独立第三方审计。本文不把‘论文报告’写成‘外部验证’。",col=muted)
    print("page1",round(y,1))
    # 02
    page(2,"先换算：Token、字节和带宽不是一个单位"); sec(149,"1  把大数字放回数量级")
    y=176
    y=para(y,"100万亿/日是吞吐，不是‘每天生成100万亿字’。Token是模型处理单位；论文说serving over 100 trillion tokens per day，包含重复前缀的命中部分。平均到秒是1.157×10^9 Token/s；平均到毫秒约115.7万Token/ms。这只是把日总量线性均摊，真实流量一定有峰谷，不能据此推单卡吞吐或峰值时延。")
    y=fig(y+8,"scale.png","图1　日吞吐与容量换算：100PiB是缓存池容量，1EiB是总存储；6.3TiB/s是平均读带宽，10.8TiB/s是峰值。",210)
    y=para(y+2,"二进制前缀：1KiB=1024B、1MiB=1024KiB、1GiB=1024MiB、1TiB=1024GiB、1PiB=1024TiB、1EiB=1024PiB。所以100PiB/1EiB=100/1024=9.765625%，不是10%。媒体把1EiB约写成115万TB，用的是十进制TB（10^12字节）；工程里须标清TiB与TB，否则约10%误差会让‘平均值’看起来对不上。")
    y=para(y+2,"带宽同理：平均读6.3TiB/s×86400秒=544320TiB≈531.6PiB/日，超过100PiB缓存池容量5倍多。这不矛盾：容量是同时可装多少，带宽是一天可搬多少。平均6.3是峰值10.8的58.3%，峰值/平均≈1.714；论文还给了写平均530GiB/s、峰值858GiB/s，读写量级差了约10倍，说明这是读多写少的推理负载。",col=navy)
    print("page2",round(y,1))
    # 03
    page(3,"KV Cache不是‘AI记住你’，是少算重复前缀"); sec(149,"2  缓存、命中率与观测条件")
    y=175
    y=para(y,"自回归大模型每生成一个新Token，都要让当前上下文经过注意力层。相同前缀之前的Keys与Values，在数学上还是同一批张量；把它们保存下来，下次同一段前缀出现时不重算，这就叫KV Cache复用。它像把‘已经读过的资料在每一步的读书笔记’留在大容量SSD里，而不是把整本书重读。缓存按块管理，论文举V4-Flash粒度约440KiB；vnext专用KVCache客户端直接走chunk API，绕过目录文件接口，减少元数据开销。")
    y=para(y+2,"工作负载为什么需要大池子？论文表1：至少一半请求上下文超过9K Token，超过10%超过150K，有些到1M。表2：聊天工作负载的块复用间隔P99超过12小时；API的P99超过20分钟，P999仍超过13小时。重用的尾巴很长：删早了会miss并重算，留着又占容量。100PiB专用池配LRU，只在满时淘汰——论文不设固定TTL，观测到的驱逐间隔下界一周至少2.7天（API）、7.7天（聊天）。‘至少’是观测下界，不是对用户的永久保存承诺。")
    y=para(y+2,"命中率读法要精确：论文图7的一天数据中，V4-Flash全天高于94.1%、V4-Pro高于96.2%；一周数据中，Flash高于92.0%、周均约95.0%，Pro高于96.3%、周均97.6%。新闻常把95.0%–97.6%写成区间，它其实是两个模型周均值；晴天与高峰、API与聊天要分开。高均值不代表每次请求都95%，短请求可能完全不复用；长上下文、重复文档/代码库和agent多轮才更容易从大缓存受益。")
    y=para(y+2,"缓存命中不是‘模型记忆’。KV Cache是随模型、上下文、层/位置相关的中间激活张量，不是可直接阅读的聊天原文；也不保证跨版本模型通用。缓存张量仍可能泄露用户信息，需访问控制、隔离、加密和淘汰策略。LRU满时淘汰最久未用；论文的容错与纠删码解决的是缓存丢失后重算/命中下降，而非无限存储。",col=muted)
    print("page3",round(y,1))
    # 04
    page(4,"核心悖论：命中率95%→99%，为什么不是省80%？"); sec(149,"3  两成本模型：从57%反解α")
    y=174
    y=para(y,"论文称命中率从95%升到99%，用户输入成本约降57%。初看：未命中从5%降到1%，只剩五分之一，应该降80%。差在哪？缓存取数不是免费：要读SSD、走网络、占内存与调度。把每一次未命中后重新做前缀计算的成本归一为1；命中时读KV并完成后续推理的相对成本记为α。若平均用户输入成本可用线性两项模型 C(h)=αh+(1−h) 表示，h为命中率，则：")
    y=para(y+3,"C(0.95)=0.95α+0.05； C(0.99)=0.99α+0.01。论文降幅57%意味着 C(0.99)/C(0.95)=1−0.57=0.43。交叉相乘：0.99α+0.01=0.43(0.95α+0.05)=0.4085α+0.0215，故0.5815α=0.0115，α≈0.019776。即这个最简模型中命中取数成本约为重算的1.98%；反过来说，一次未命中重算约贵1/α≈50.6倍。",14,22,col=ink)
    y=fig(y+9,"cost.png","图2　两成本模型。95%命中时，仅5%的未命中却占成本72.7%；到99%，总成本43%，未命中仍占33.8%。",210)
    y=para(y+3,"代回：C95=0.95×0.019776+0.05=0.068788，C99=0.99×0.019776+0.01=0.029579，比值恰0.43。95%时命中取数占比27.3%、未命中72.7%；99%时分别为66.2%、33.8%。从95升至99，未命中重算量少80%，但命中通道仍占大头，总成本只降57%。57%是论文按其服务定价估算的结果（引用DeepSeek Models and Pricing，不是审计数据）；α是我们为解释这个比值所设的自拟示意参数，不是公司公布的真实内部单位成本。",col=muted)
    print("page4",round(y,1))
    # 05
    page(5,"敏感性、工程实现和论文没有告诉我们的"); sec(149,"4  假设换掉会怎样")
    y=174
    y=para(y,"固定95→99%，画出降幅随α曲线：免费缓存α=0给80%；α=0.05约47%；α=0.10约37%；到α=0.2只剩约29%。现实算法/硬件不同、命中与miss的划分不同、读写与其他系统成本混杂，真实成本曲线不会刚好是我们的一条直线。敏感性不是‘预测DeepSeek成本’，而是提醒：57%依赖两个输入——剩余miss仍贵（便宜取数）、初始miss占比够高。高命中率是存储系统用容量与带宽买来的，不是免费。")
    y=fig(y+8,"sensitivity.png","图3　两成本模型的敏感性曲线：α=0时才算‘省80%’；报告57%对应α≈0.0198。",210)
    y=para(y+3,"工程上为何做得到？vnext把纠删码做成存储一等公民：V4的KV Cache用10+2 EC，V4.1-Flash用4+2 EC，数据/校验块均>32KiB；BIBD数据布局均衡故障后的流量。KV块粒度约440KiB，适合大块随机读。存储节点同构，约300节点承担100PiB；平均读6.3TiB/s，大量SSD与RDMA并发。专用KVCache客户端直接chunk访问，绕过元数据账本直接读写块，提高吞吐。")
    y=para(y+2,"trade-off同样清楚（IT之家/论文讨论）：为吞吐优化的大块随机I/O，不会自动让海量小文件高频增删低延迟；普通数据预处理、checkpoint、KV Cache是三种很不同负载。对短对话、一次性请求、几乎无重复前缀的任务，命中率天然低，百PiB池的收益不适用。跨机房副本、SSD故障、纠删码修复带宽、缓存失效与一致性都是成本。",col=muted)
    print("page5",round(y,1))
    # 06
    page(6,"边界、诚实性与可以带走的五句话"); sec(149,"5  只把论文报告当作论文报告")
    y=176
    y=para(y,"① 来源：官方15页论文[1]与3FS vnext GitHub[2]。我们核对了PDF正文：100 trillion tokens/day、1EiB、100PiB、300节点、6.3/10.8TiB/s、14.7ms、周命中率、TTL、57%均可在摘要/§1/§4/§6找到。IT之家等只是传播。② 非独立审计：数据是DeepSeek生产自报，没有第三方基准、原始逐时段日志或成本账单。论文的57%引用自家API定价文档；我们α模型是教学用恒等式反推。③ ‘服务Token’含命中复用的流量，不等同新增计算量、生成字数或收入。④ TTLO观测下界与LRU不作永久保存/隐私保证；KV张量含用户上下文信息，安全与合规是工程外议题。⑤ 不构成投资建议。")
    sec(y+21,"最后五句话")
    y+=51
    for s in ["1. 100万亿Token/日≈11.57亿Token/秒；1EiB≈115.29万TB，100PiB占9.77%。","2. 命中率V4-Flash周均95.0%、V4-Pro97.6%；均值、最低与单日数不要混。","3. 读均6.3TiB/s、峰10.8TiB/s；中位14.7ms；缓存池100PiB、300节点。","4. C(h)=αh+(1−h)；用95→99省57%反解α≈0.0198，未命中重算约贵50.6倍。","5. 高命中率≠零成本；省下的不是记忆，而是重复前缀的算力。"]:
        y=para(y,s,size=10.7,gap=18.0)
    text(48,y+18,"资料来源（本机data/sources.json含完整清单与抓取日期2026-12-20）",10.3,teal,"Bold")
    refs=[("[1] DeepSeek-AI. Deployed System: 3FS: A High-Bandwidth Distributed File System for AI Infrastructure. 3FS vnext docs/3fs_paper.pdf, 15pp.","https://github.com/deepseek-ai/3FS/blob/vnext/docs/3fs_paper.pdf"),
          ("[2] deepseek-ai/3FS, vnext branch README (MIT licence): erasure coding + dedicated KVCache client.","https://github.com/deepseek-ai/3FS/tree/vnext"),
          ("[3] IT之家：DeepSeek更新自研分布式文件系统3FS，首次公开系统论文，2026-12-19。","https://www.ithome.com/1/044/502.htm"),
          ("[4] Pandaily: DeepSeek Open-Sources 3FS vnext Storage Architecture and System Paper, 2026-12-19.","https://pandaily.com/deepseek-open-sources-3fs-vnext-storage-architecture-system-paper")]
    for i,(s,url) in enumerate(refs):
        yy=y+36+i*14; text(48,yy,s,7.55,muted); link(url,yy)
    text(48,796,"公式与全部换算见 model.py；原论文为第三方成果，本文仅作公开数字札记。",8.2,muted)
    print("page6",round(y,1)); doc.save(); assert len(PdfReader(str(out)).pages)==6; print("PDF",out)

def main():
    make_figures(); make_covers(); make_pdf()
if __name__=="__main__": main()
