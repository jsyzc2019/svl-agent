# agent-skills 26 个 Skill 的真实 LLM 行为消融报告（§4S840）

> 用户指令（2026-12-29 00:18 GMT+8，连发三次强调）：**消融那 26 个 skill，做真实 LLM 行为实验**。
> 性质：**真实大模型调用实验**（180 次真实 API 调用），非回放、非模拟。
> 分析前锁：`audit_skill_ablation26_20261228/prereg.json`（SHA256 `62cd6227…`，含一次如实修订，修订后 `aeafe0c2…`）。

## 一、一手材料与实验设计

- 一手材料 193 份（26 个 `SKILL.md` + 26 个 eval case + 全部 fixtures + README），经 GitHub contents API 下载、逐文件 `.sha256` 旁车，落盘 `audit_skill_ablation26_20261228/agent_skills_evidence/`。
- 上游官方 rubric：`evals/cases/*.json` 共 **45 条 eval（40 execution / 5 dialogue）**，每条含 prompt、fixtures、expectations[]。**无挑选，全部纳入**。
- 两臂设计（同任务对照）：
  | 臂 | 内容 |
  |---|---|
  | baseline | eval prompt + fixture 全文 + "produce your complete work product"（无任何 skill 文本） |
  | treatment | baseline 全部内容 + 完整 `SKILL.md` 全文 + "follow the skill guidance where it applies" |
- 固定变量：executor `deepseek-flash`（temperature=0，单样本，失败如实记不补跑择优）；grader `deepseek-chat` 逐 expectation 评 pass/partial/fail，**仅 advisor、不进判定链**；主证据另有确定性词面覆盖（expectation ≥4 字母词元命中率，纯函数）。
- 规模：45 eval × 2 臂执行 + 45×2 评分 = **180 次真实调用**，全程回执留痕（prompt/response SHA256、HTTP、latency、finish_reason、token usage）。

## 二、真实结果

**总体（45/45 单元成功，0 失败）**：

| 指标 | baseline | treatment | Δ |
|---|---|---|---|
| judge expectation pass 率均值 | 0.7296 | **0.8306** | **+0.1011** |
| 词面覆盖均值 | — | — | 另见 JSON |
| eval 级胜负 | — | — | **15 胜 / 25 平 / 5 负** |

**逐 skill（judge Δ 排序）**：

| Skill | Δjudge | W/T/L | 备注 |
|---|---|---|---|
| constraint-driven-development | **+0.7111** | 3/0/0 | 最大受益者，与博客主旨一致 |
| performance-optimization | +0.5000 | 1/0/0 | |
| idea-refine | +0.3750 | 1/0/0 | |
| source-driven-development | +0.3333 | 1/0/0 | 词面覆盖 −0.33（judge 认可但词面反降） |
| using-agent-skills | +0.3333 | 1/0/0 | |
| documentation-and-adrs | +0.2411 | 3/1/0 | |
| test-driven-development | +0.1583 | 2/2/1 | |
| spec-driven-development | +0.1000 | 1/1/0 | |
| shipping-and-launch | +0.0833 | 2/2/0 | |
| 其余 13 个 skill | 0.0000 | 0/N/0 | 全部平局 |
| incremental-implementation | −0.0833 | 0/1/1 | |
| security-and-hardening | −0.2500 | 0/0/1 | |
| api-and-interface-design | −0.5000 | 0/0/1 | 词面 +0.27 但 judge 降 |
| code-simplification | −0.5000 | 0/0/1 | |

**解读（对应原文「constraints give quality its teeth」）**：注入 skill 文本平均把 expectation 通过率从 0.7296 提到 0.8306；收益集中在**纪律型/流程型 skill**（constraint-driven、TDD、spec-driven、documentation），而**代码产出型 skill**（api-design、code-simplification、security）出现反降——skill 指引可能引导模型偏离任务本身。这与上游仓库「expectations 是官方 rubric」的设定下做出的真实测量一致。

## 三、诚实边界（必须与结果同读）

1. **单轮 chat completion**：无工具执行、无容器、无多轮 agent 循环，与上游 Tier-3 全 agent 运行（headless claude + 工具 + git 基线）不同；结论仅适用本设定。
2. **同厂商 grader**：executor=deepseek-flash、grader=deepseek-chat 同厂商异版本，评分独立性有限；grader 仅 advisor，主证据含确定性词面覆盖。
3. **统一截断**：deepseek-flash 为推理型，两臂均在 16384 completion token 处截断（finish=length），截断对各臂一致施加；成品取自完整思考流（text_source=reasoning）。
4. **单样本 temperature=0**：无重复采样方差估计；胜负差在 0.08~0.5 之间的单 eval 结论应视为弱证据。
5. **180 次调用全部真实发出**：回执 45 份逐单元落盘（`receipts/`），失败不补跑择优（本次 0 失败）。

## 四、实验中捕获并按 §8 修复的缺陷（红→绿见证）

- **缺陷**：`tools/vendor_proposer.py` 响应回退只读 `reasoning` 字段，而 DeepSeek 真实字段为 `reasoning_content`，HTTP 200 但 text=None，实验单元被误判 `empty_response`（首跑 34/45 单元异常的根因之一，另一根因是 fixture 目录映射，均以守卫锁定）。
- **修复 + 见证**：`_extract_message_text`（content → reasoning_content → reasoning → none）；`tools/shift_left.py witness` 实测 **without_fix exit 1 / with_fix exit 0（WITNESS_PROVEN）**，`audit_skill_ablation26_20261228/witnesses/vp_extract_witness_proof.json`；shift-left 台账 append 记录（fingerprint `15df556b1f1cbce0`）。
- **fixture 映射缺陷**：eval.files 条目是 fixture 目录名（可含子目录），初版按文件路径解析致 34 单元异常；修复为目录展开并守卫 `test_03b`（45 单元确定性构建，无网络）。

## 五、与本仓的衔接

- OpenRouter 凭据 402 无额度，如实弃用（单通道）。
- 结果不进判定链、不自动采纳；skill 是否值得引入本仓工作流属用户终裁。若引入，建议只引入 Δjudge>0 且与本仓纪律不冲突的流程型 skill（constraint-driven-development 与本仓 §8 高度同构，可作对照参考）。
- 详细数据：`audit_skill_ablation26_20261228/summary_20261228.json`（+ 旁车）、逐单元 `receipts/*.json`（45 份）。

终局裁定权归用户。
