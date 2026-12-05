# VerifyMAS 一手精研与借鉴报告

- 日期：2026-12-05
- 论文：arXiv:2605.17467《VerifyMAS: Hypothesis Verification for Failure Attribution in LLM-based Multi-Agent Systems》
- 作者：Hezhe Qiao, Hanghang Tong, Ee-Peng Lim, Bing Liu, Guansong Pang
- 机构：上海人工智能实验室、新加坡管理大学（SMU）等
- 版本：v1 2026-05-17 / v3 2026-10-30；NeurIPS 2026 accepted；45 页级全文（PDF 1646 行文本）
- 分类：cs.CL；DOI 10.48550/arXiv.2605.17467
- 代码：github.com/mala-lab/VerifyMAS（MIT）

## 一、一手取证（S1）

| 来源 | 类型 | 取证方式 | SHA/规模 |
|---|---|---|---|
| arXiv:2605.17467v3 PDF | S1 一手全文 | curl 下载 + pdftotext 1646 行逐段精读 | sha256 `3b60353fe78901dc…`（2,523,367 B） |
| arXiv abs 页 | S1 一手摘要 | WebFetch 逐字摘要（作者/版本/评论/方法） | — |
| mala-lab/VerifyMAS main | S1 一手仓库 | codeload 整包（首次 180s 超时，480s 重试成功，gzip -t 通过） | sha256 `fdffa6147ddc2899…`（8,711,382 B，665 文件） |
| baselines/prompt.txt + prompt_cot.txt + error_first 推理脚本 | S1 一手 prompt/代码 | 直接精读 | 结构化错误 taxonomy 与 error-first 指令原文 |

**取证诚实边界**：README badge 写 arXiv:2605.08715，与 abs 页/论文 PDF 的 2605.17467 不一致——以 abs 页与论文 PDF 为准。huggingface/项目页仅作链接定位，机制与数字一律以一手 PDF 与一手仓库为准。

## 二、论文核心命题（一手逐字锚点）

论文针对 LLM 多智能体系统（MAS）失败归因：现有方法（直接预测 agent-error 对、agent-first 归因）依赖 agent 局部日志，漏掉只有在完整交互轨迹才显现的全局失败（cross-step inconsistencies、inter-agent coordination errors），且直接预测带来大组合搜索空间。

VerifyMAS 的答案（摘要 §3）：

1. **error-first 假设验证**：
   > "we formulate and verifies failure hypotheses against full trajectories... decomposes attribution into trajectory-level error validation and fine-grained agent localization, providing an error-first attribution approach that captures global failure patterns while substantially reducing the search space."

   一手 prompt 原文：**"Do NOT start by judging each agent independently."**

2. **三路验证 entail/neutral/contradict**（§3.1）：
   > "we formulate this step as a three-way hypothesis validation problem, where the predicted label is selected from zₘ ∈ {A, B, C}, with A, B, and C denoting entail, neutral, and contradict."
   > "We adopt a three-way formulation rather than a binary one because many failure hypotheses cannot be confidently verified or rejected from the trajectory alone. The neutral class captures cases with weak, incomplete, or ambiguous evidence... This avoids forcing uncertain cases into either positive or negative labels."
   > "Only hypotheses predicted as entail are passed to the agent attribution stage."

3. **全局 vs 局部**：
   > "many failure modes are not evident from a single agent's local log, but only emerge when considering the full trajectory, including cross-step dependencies, inter-agent interactions, and the final task outcome."

4. **结构化 taxonomy + 候选集受限**（一手 prompt.txt + §3.1）：
   - 错误 taxonomy：FM-1.x（任务执行 5 类）、FM-2.x（沟通协调 6 类）、FM-3.x（质量验证 3 类），共 14 类；"You MUST use the exact error codes provided below."
   - "The responsible agents must be selected from the current candidate set Aᵢ, rather than from a fixed global agent vocabulary."

5. **结论**：Aegis-Bench 与 Who&When 上持续提升 Qwen 与 GPT backbone，不牺牲长轨迹推理效率。

## 三、方法学纪律（本仓可借鉴的真空缺）

本仓不做 MAS 训练，故不映射任何模型数字/错误码到判定。借的是三条**可代码化的纪律**：

| 纪律 | 一手依据 | 本仓落点 |
|---|---|---|
| **三路证据留白** | A/B/C = entail/neutral/contradict；neutral 捕获 weak/incomplete/ambiguous；不强塞二值；只 entail 进下游 | `three_way_verification`（TWV） |
| **错误优先两阶段门控** | Do NOT judge agents independently first；先轨迹级检测错误存在再定位 agent；跨步/协调错误须看完整轨迹；未验证不归因 | `error_first_attribution`（EFA） |
| **结构化 taxonomy + 候选集受限** | taxonomy 生成假设 + 固定错误码；agent 从当前轨迹候选集选，非固定全局词表 | `taxonomy_grounded_hypothesis`（TGH） |

另有 hypothesis-based SFT 数据构造（entail 配 agent 监督、contradict 配空标签）属训练域，本仓不代码化。

## 四、严格去重（全仓 grep，命中不重建）

| 候选方向 | 去重结论 | 相邻探针与边界 |
|---|---|---|
| verifier 三值/abstain | 部分覆盖 | `verifier_collapse_probe.check_abstain_triad` 判 verifier 自身输出 pass/fail/abstain 且用于不确定——verifier 自身演化/坍缩语境；TWV 判失败假设对完整轨迹的 entail/neutral/contradict 证据三值语义，不同层 |
| 候选集 | 部分覆盖 | `candidate_set_probe` 判 listwise 排序 judge 的候选敏感性/decoy/chance control；TGH 判归因时 agent 从当前轨迹候选集选 + taxonomy 生成假设，不同层 |
| 失败归因 | 部分覆盖 | `component_attribution` 判归到 Prompt/Memory/Skill/Harness 执行组件；`failure_causal_identifiability` 判内在缺陷 vs 上游级联三元干预；EFA 判错误存在性验证前置到 agent 定位，互补 |
| 增益三分 | 已覆盖 | `gain_attribution_probe` 判过拟合/测试算力/残差三分，非失败归因顺序 |
| 判据来源 | 已覆盖 | `criterion_register_probe` / `criterion_origin_honesty` 判评估判据来源，非错误 taxonomy 生成假设 |
| hypothesis verification | 零命中 | 全仓无专判"假设验证"的探针；三方向确为真空缺 |

## 五、代码化产物（三个只读探针）

严格沿用本仓模式：受控枚举 + 真 bool，字面串/整数伪装→`INVALID_INPUT`；中文锚点集中 `_A`；短路返回；六字段边界固定；flag 带 `SCORED` 不自封 GREEN；不注册 `_LAZY`、用 `live_shots()` 不定义 `live_regression`。

| 探针 | 判据（论文锚点） | selfcheck | live |
|---|---|---|---|
| `three_way_verification.py`（TWV） | entail/neutral/contradict 三值 + neutral 真用于证据不足 + 模糊证据不强判正/负 + 只 entail 触发下游 | 17/17 | GREEN |
| `error_first_attribution.py`（EFA） | 先轨迹级验证错误再定位 agent + 跨步/协调/长程须看完整轨迹非局部日志 + 未验证不归因 | 16/16 | GREEN |
| `taxonomy_grounded_hypothesis.py`（TGH） | 假设基于预定义 taxonomy + 固定错误码 + agent 从当前轨迹候选集选非固定全局词表 | 16/16 | GREEN |

六字段固定声明（三探针一致）：
```python
{"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
 "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
```

## 六、验证

- 新增测试 `tests/test_verifymas_20261205.py` 37 项（含 parametrize 展开），覆盖三类反向注入、字面串/整数守卫、边界锁定、不注册 `_LAZY`、无 `live_regression`、盲区/自检/冻结锚点/prereg 回读。
- 全量 pytest：新增后 collected 由 6699 → 6736（+37），最终稳定态 EXIT=0、0 failed。
- manifest verify OK；prereg 完整性 90/90/0；盲区 98/98/98；自检 100/6、边界违例 0；`_LAZY`=279 且三新模块未注册；账本前 2400 行冻结哈希 `b7a34ffd…` 未变。

## 七、边界与纪律声明

- 只借方法学纪律，不映射论文任何模型数字（Aegis-Bench/Who&When 分数、14 类错误码、效率数字等）到本仓判定；数字/错误码仅作证据引述，不作能力真值承诺（KB-META01）。
- 论文 taxonomy 的 14 类错误码是 MAS 域专用，本仓探针只取"结构化 taxonomy + 固定错误码 + 候选集受限"的结构纪律，不硬编码这些错误码。
- 未改权威口径/门禁/判定，未自封 L5、未解锁 GATED、未开 WMA；生产级复审未重跑，不宣布生产放行。
- 本轮未授权推送，且本地 `/workspace` 非 git 仓库（`.git` 未挂载），未推送 GitHub。终局裁定权在用户。
