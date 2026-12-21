# 每天100万亿Token，95%从缓存取：DeepSeek 3FS的成本算术

本仓库对应 **2026-W76** 期：**每天100万亿Token，95%从缓存取——DeepSeek 3FS的成本账，为什么不是省80%？**

2026年12月18—19日，DeepSeek将开源分布式文件系统3FS的vnext设为GitHub默认，并公开15页系统论文。本期基于论文正文的公开数字做可复算札记：把Token、容量和带宽换成同一种尺度，用两成本模型解释命中率95%→99%为什么只带来约57%输入成本下降。**不是新模型发布，不是独立审计。**

## 结论

- 论文报告DeepSeek日均服务超过 **100万亿Token**；3FS合计存储约 **1EiB**，其中约 **100PiB** 是KV Cache；专用缓存实例 **300个存储节点**。
- 平均读 **6.3TiB/s**、峰值 **10.8TiB/s**；单请求取齐KV Cache的中位读延迟 **14.7ms**。一周V4-Flash命中率均约 **95.0%**、V4-Pro约 **97.6%**。命中率观测及TTL是自家生产集群的一周数据，不是独立基准。
- **换算**：100万亿/日÷86400≈**11.57亿Token/s**；1EiB≈**115.29万TB**（十进制），100PiB≈11.26万TB，占9.765625%；平均读×一天≈531.6PiB/日，是100PiB池容量的五倍多。
- **两成本示意模型**：设一次未命中重算成本1，命中取数成本α，C(h)=αh+(1−h)。论文说95%→99%成本降约57%，即C(.99)/C(.95)=.43，解得 **α≈0.019776**（命中取数约未命中的1.98%，重算贵约50.6倍）。95%时未命中占总成本 **72.7%**，99%时仍占 **33.8%**；未命中量少80%而总成本只降57%，因为取缓存也有成本。
- **α、成本占比为说明用的教学模型，不是DeepSeek内部成本**；57%是论文按其Models and Pricing服务定价的估算，未经独立审计。论文的TTL是观测下界，LRU满时淘汰，不是永久保存承诺。
- 工程：vnext加入纠删码与专用KVCache客户端（chunk API）；V4 10+2 EC、V4.1-Flash 4+2 EC；KV块约440KiB。为AI大块高吞吐随机读优化，不适合海量小文件高频增删。

完整推导、敏感性、证据边界见 [知乎长文](zhihu.md) 与 [六页研究札记](output/pdf/deepseek-3fs.pdf)。官方论文：[3FS vnext docs/3fs_paper.pdf](https://github.com/deepseek-ai/3FS/blob/vnext/docs/3fs_paper.pdf)。

## 目录

```
episodes/2026-W76/
  README.md             本期说明
  model.py              吞吐/容量换算、两成本模型与α反解
  paper.py              三张图、六页PDF、封面生成
  verify.py             SciPy独立求根、PDF与数字校验
  data/                 sources.json、summary.json、cost_sensitivity.csv等
  figures/              scale.png、cost.png、sensitivity.png
  output/pdf/           deepseek-3fs.pdf
  zhihu.md              长文
  _logs/踩坑.md          纠正的问题与边界
```

## 复现

```powershell
pip install -r requirements.txt
python model.py
python paper.py
python verify.py
```

`model.py`标出论文报告值与本项目的派生模型。`verify.py`用SciPy独立求α并校验成本比、换算与PDF。音视频与配音脚本为本地传播版，按仓库 `.gitignore` 不提交（`*.mp4`、`*.wav`）；GitHub只保留论文、代码、数据和图。配音使用IndexTTS2与作者授权本机声音，私人模型、参考录音不入库。

## 来源与诚实性声明

来源清单见`data/sources.json`。数据来自DeepSeek官方论文、3FS GitHub及IT之家等公开报道；没有使用非公开数据。论文报告值、本项目的教学模型、以及未独立审计的边界必须一起引用；不构成投资建议。
