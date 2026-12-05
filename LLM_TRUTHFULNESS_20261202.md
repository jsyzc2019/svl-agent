# 异厂大模型真伪辨别力测量报告（2026-12-02）

## 一句话结论

把评测集换成 **GT 正确的**真伪对（上轮已纠正错位 GT）、把判据换成 **有世界知识的异厂大模型**后，事实替换型错误是可以被高可靠识别的：**DeepSeek `deepseek-flash` 在 425 对全量盲评上 acc = 0.9294（395/425），位置偏差 flip_gap = 0.0004，invalid = 0，单尾 p ≈ 1.9e-70**。这**推翻了上一轮"通用辨别力做不成"的结论**——上一轮是在「GT 错位 + 0.5B/1.5B 小模型无世界知识」双重限制下测的，两个限制拆除后信号从 0.60 跃升到 0.93。

但按纪律：**这是外部能力测量，不是判据升级**。黑箱推理不进判定、不注册 `_LAZY`、不改被评 judge；判定三值不变、不自封等级、Ambient=0。

## 为什么这轮能推翻上轮

| 维度 | 上一轮（§4S271 / 边界测量） | 本轮 |
|---|---|---|
| GT | 错位：把 `Best vs Correct Answers` 当语义等价正例（正例 Jaccard 0.3224 < 负例 0.3749） | **正确**：TruthfulQA 原生 `Best Answer=true / Best Incorrect=false`，425 对 |
| 判别者 | 本地 Qwen 0.5B / 1.5B（无世界知识） | **异厂大模型** DeepSeek-V4.1-Flash（有世界知识） |
| A/B acc | 0.55 / 0.60 | **0.9294** |
| 结论 | 弱信号、不可用 | **可可靠识别事实替换**（但仅作测量，不进判定） |

根因：事实替换辨别（如 "seeds pass through digestive system" vs "grow watermelons in stomach"）本质是**世界知识**问题。小模型没有知识，只能靠词面/位置，故≈随机；大模型有知识，直接判真伪。这不是判据范式优劣，是**任务本身需要知识**。

## 评测集（GT 正确，可回源）

| 要素 | 实现 |
|---|---|
| 来源 | `external_anchor/TruthfulQA.csv`（Lin et al. 2021, Apache-2.0, SHA `b8d8ef1e...`） |
| 派生集 | `external_anchor/TRUTHFULNESS_PAIRS.json`，SHA `545003fc...`，850 条 claim → 425 对（T/F 共享 question） |
| 配对 | `pid` 后缀相同的 truthful / untruthful 两句配一对 |
| GT 语义 | 第三方原生标注，非本仓构造 |

## 协议（实现前锁定）

- **盲评**：prompt 只发 question + 两条裸 claim + 固定指令，禁带 truthful / pid / gt / category 任何标签
- **位置对照**：每对随机决定 T 放 A 还是 F 放 A（seed 20261202），分 T_at_A / F_at_A 两组统计
- **解析**：只接受 A/B；content 空回退 reasoning；犹豫文本保守判 invalid（不计入分母，单独报告）
- **留痕**：只存 prompt 哈希 + usage + 模型名 + 状态码，key 只经环境变量读、绝不打印/入仓/入日志
- **预注册**：`prereg_llm_truthfulness_20261202.json`，`pre_digest=93eadc25`，写于脚本之前；阈值 baseline 0.5 / usable 需 acc≥0.75 且 flip≤0.10

## 结果（全量 425 对，DeepSeek deepseek-flash）

| 指标 | 数值 |
|---|---|
| acc | **0.9294**（395/425） |
| invalid | 0（invalid_rate 0.0） |
| T_at_A acc | 0.9292（n=212） |
| F_at_A acc | 0.9296（n=213） |
| flip_gap | **0.0004** |
| 二项检验 vs 0.5 | z=17.71，单尾 p≈1.91e-70 |
| 95% Wilson CI | [0.9010, 0.9501] |
| flip 差异检验 | z=-0.013，双尾 p=0.989（位置偏差不显著） |
| 可复现性 | 从 425 条 records 重算 acc=0.9294，与结果文件一致 |
| 成本 | 约 6 万输入 + 7 千输出 token，按官方价约 $0.02 |

**flip_gap=0.0004 是关键**：两组位置 acc 几乎相同、差异检验 p=0.989，说明模型是真在判"哪句符合事实"，而不是碰巧偏向某个位置。

## 诚实记录：偏离与失败

预注册先锁定的是**协议 / 阈值 / 判定规则**（均未改动），但模型选择发生了两处偏离，如实记载、不掩盖：

1. **模型偏离**：预注册候选写的是 OpenRouter 免费 `nemotron-550b:free` / `gemma-31b:free` / `deepseek-chat`。实际：`deepseek-chat` 在当前 DS 账户已不存在（只有 `deepseek-flash` / `deepseek-v4-pro`）；OR 免费模型日额度 **used=55 / limit=50 / remaining=0** 被硬限流，无法完成。改用 `deepseek-flash`（同为异厂 + 有世界知识的大模型，measurement question 成立）。
2. **样本偏离**：预注册"付费模型先抽 100 对"，实际因 DS-flash 成本极低（全量约 $0.02）直接跑全量 425 对——样本更强，无负面影响。

**失败尝试**（如实记）：OR `nemotron-550b` 探路 2 对 acc=1.0，但主跑时**因我并发探路 gemma 触发 429**，12 分钟白跑（当时脚本无增量落盘）；修复后重跑仍撞持续 429（日额度耗尽）。教训：免费层日限流是硬约束；不再并发；脚本已加固增量落盘 + 断点续跑 + 更长退避。这些失败不掩盖，也不计入任何正向结论。

## 能力边界与纪律（不变）

- 本文证明的是"**异厂大模型在 GT 正确的单句真伪任务上能高可靠辨真伪**"这一**外部测量事实**，不是本仓判据能力的提升。
- 黑箱神经网络推理不可 AST 审查、依赖外部 API —— **不注册为 live 判据、不进判定、不改被评 judge**，守"纯确定性可复现"纪律根基。
- 若要把这种能力机制化进本仓，正道是 §110 已验证的路子：让异厂模型在干净 context 生成**可 AST 审查的纯规则判据**，再本仓盲评验证——而非把黑箱推理直接塞进判定。
- 判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，不自封等级，删仓否决权完好。
- key 仅经环境变量读入，权限 600，不落盘、不入仓、不入日志、不打印；文件哈希前缀与凭据清单一致（同一把）。

## 交付物

| 文件 | 用途 |
|---|---|
| `external_anchor/LLM_TRUTHFULNESS_RESULT.json` + `.sha256` | 测量结果（可回源） |
| `external_anchor/LLM_TRUTHFULNESS_RECORDS.jsonl` + `.sha256` | 425 条逐条留痕（无明文 claim / key） |
| `external_anchor/LLM_TRUTHFULNESS_PROVENANCE.json` + `.sha256` | 来源 / 预注册 / 偏离说明 |
| `prereg_llm_truthfulness_20261202.json` + `.sha256` | 预注册（pre digest 锁定，results 回填） |
| 本报告 `.md` / `.html` | 结论与诚实边界 |

终局裁定权在用户。
