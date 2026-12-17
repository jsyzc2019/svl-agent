# 一手源抓取说明（微信文章）

- URL: https://mp.weixin.qq.com/s/3S4NteJnBpayAxx6RpG_lw
- 标题: M4 作者解读｜MiniMax Sparse Attention 2：从硬件第一性原理到超长上下文训推与 Agent RL 系统
- 公众号: 机器学习算法与自然语言处理（来源 | 青稞AI，作者 | Xunhao.Lai）
- 发布日期: 2026-12-16
- 抓取时刻: 2026-12-17 22:43 CST

## 抓取方式与保真

- curl 直连（article.html, SHA `ee0761ad…`, 18164B）为反爬验证页，正文仅 65 字符"环境异常…去验证"，**不可用**。
- 正文经 WebFetch 渲染通道提取（可越过反爬），完整落盘为 `article_body.txt`。这是本轮可用的一手正文源。
- 交叉验证源：论文 arXiv:2612.07395v1《MiniMax Sparse Attention 2》(MSA2) HTML 全文 `paper.html`, SHA `5454224b…`(870811B, 含 `</html>`)；文章明确引用该论文为其技术来源。

## 可信度声明

文章为作者署名的技术解读（"我是 MiniMax-M4 的 Attention 架构的作者"），含大量具体设计决策与实验数字。所有工程数字（3.09×/4.41×/1.4×–2.5×/66%/69%/25%–83%/16-token block 等）均为 self-reported，按 KB-RSI07 折价：只借结构诚实语义，不背书任何性能断言、不声称复现。
