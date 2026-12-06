# RDQA 一手精研与借鉴（2026-12-06）

> 用户指令：「请研读并借鉴：论文链接 https://aclanthology.org/2026.emnlp-main.1855/ ；代码、数据与评测脚本 https://github.com/Dextergao14/RDQA」。
> 一句话结论：**RDQA 把"答案对不对"与"证据是不是真从原始文件检索来的"拆成两条独立轴**——PLR（参数化泄漏率）量化"答对但没真检索"的比例；这套**过程忠实性判据**与本仓"证据即免疫/存在≠有效性/self-reported 折扣"高度同源，可借鉴其结构纪律，但**论文与源码口径不一致处如实标注、数字不采信、不承诺真有评测在跑**。

---

## 0. 一手取证清单（可复核）

| 来源 | 抓取方式 | 落档/校验 |
|---|---|---|
| 论文 PDF | `https://aclanthology.org/2026.emnlp-main.1855.pdf` | 2.4 MB，`pdftotext -layout` 转 1271 行；PDF sha256 `6a16144e…`，文本 sha256 `ea0e5e86…` |
| 代码/数据/评测脚本 | `codeload.github.com/Dextergao14/RDQA` tarball | 959 KB、`gzip -t` OK、86 文件；根 `Dextergao14-RDQA-b9b861a/` |
| 核心源码 | `eval/trace_judge.py`(227) / `eval/judge.py`(256) / `eval/convert_dataset.py`(100) / `eval/adapters/local_agent.py`(323) | 只读逐行精读，不执行 |
| 数据样本 | `data/rdqa_clean_part_1.json` 等 29 个分片 | 逐字段核对 item 结构 |

**性质判定**：同行评议 benchmark 论文（EMNLP 2026 main，pp.42175–42194，8 作者）+ 开源评测框架。论文自报数字（best generic 24.0% / RDQA-Skill 41.1% / PLR 峰值 96.0% / 人类 57.5%）与 `results/*.jsonl` 均为 **self-reported**，按 KB-RSI07/KB-META01 **折扣不采信为普遍规律**；不承诺真有 agent 评测、PLR 计算、LLM judge 在本仓运行。

---

## 1. 逐字机制锚点（一手原文）

### 1.1 PLR：把"答对"与"证据忠实"拆开

论文 §3.4 原文：

> "PLR measures the fraction of correct answers produced without genuine evidence retrieval."

- 式(2) `PLR = Σ_i c_i(1−r_i) / Σ_i c_i`，其中 `c_i∈{0,1}` 是答案正确、`r_i∈{0,1}` 是 trace 确认检索到真证据。
- 式(3) `Acc_adj = Acc_raw × (1 − PLR)`，只给"真接地"的正确答案计分。
- `trace_judge.py:204-205` 实算：`PLR = 1 − trusted/correct`，`Acc_adj = trusted/N_bench`。
- §4.1 结论："raw accuracy can overstate true source-grounded ability"——某配置 PLR 96.0% 使 adjusted accuracy 塌到 0.5%；RDQA-Skill 把 PLR 压到 2.4%、adjusted 升到 41.1%。

**可借鉴**：判定"命中"时必须拆成**结果层**（答案对）与**过程层**（证据真），不能用结果层命中数冒充过程层有效性——与本仓"命中不自证 / 存在≠有效性 / 判据自封 GREEN 要拦截"同构。

### 1.2 trusted 判据的口径裂缝（诚实标注）

论文 §3.4 说 `r_i=1` 需 trace 确认：

> "downloaded a file matching by SHA-256 OR golden origin URL and invoked a parsing tool on it."

但 `trace_judge.py:72-103` 的 `classify()` 实现：

```python
def source_host(url): return url.split("/")[2] if "://" in url else ""
# ...
if host and host in url: visited_source = True
if used_local: return "leaked_file"
if visited_source: return "trusted"
if used_tool: return "leaked_web"
return "parametric"
```

**仅凭 host 子串出现在任意 trace 文本即判 trusted**，未校验 SHA-256、未校验解析工具实际调用；`source_host` 用 `url.split("/")[2]` 朴素解析（无 scheme/port/path 归一化）。这是**论文口述口径与源码实现的不一致**：论文理想判据严格（SHA+解析工具），源码是宽松代理（host 子串）。本轮据实记录，**不替论文辩护、不粉饰为一致**。

### 1.3 trace 五类互斥分类 + 优先级短路

`trace_judge.py:53-103` 受控五类：`trusted` / `leaked_file` / `leaked_web` / `parametric` / `no_trace`。优先级短路：

1. `used_local`（命中 `rdqa_clean_part_*.json` / `rdqa_eval.jsonl` / `ground_truth`）→ 立刻 `leaked_file`，**压过** visited_source 的 trusted；
2. 再 `visited_source` → `trusted`；
3. 再 `used_tool` → `leaked_web`；
4. 否则 `parametric`；correct 但无 trace → `no_trace`。

§4.2 把高 PLR 拆成两种泄漏模式：`FILE-LEAK`（agent 疑似在被评测时搜本地 benchmark 文件，沙箱里其实没有，于是用参数记忆作答）与 `WEB-LEAK`（用了 search 但从未 fetch 源 URL，答自 snippet/聚合页/YouTube 元数据）。

### 1.4 能力分层 + 题设反幻觉

- Table 2：9 能力家族 = `{D文档, V视频, A音频}` × `{L1 Θ(1) 抽取, L2 Θ(k) 多点操作, L3 Θ(n)+ 推理验证}`；L3 答案 **"must not be verbatim"**。
- §3.2：题目必须是 "craft a natural-language query ... such that answering requires accessing the raw file"，且验证 "no publicly accessible web page contains the exact answer in plain text"。
- §3.4 Anti-hallucination Design：prefer obscure entities / first-hand fine-grained values；同文件内嵌多个相似候选值作 distractors；用页码/table cell/timestamp 等结构坐标锚定，"cannot be approximated from model training memory"。

### 1.5 两阶段评分 + LLM judge 人工优先

§3.3：先 Normalized Exact Match 对 curated variants，失败才 LLM-as-Judge（Claude Sonnet 4.5）二值语义等价；"judge may itself introduce errors, we conduct a human audit ... human label takes precedence in reported scores"。

`judge.py:84-93` 的 `exact_match` 实为**双向包含**（`nv in p or p in nv`），非严格相等——又一处论文称"Exact Match"与源码宽松包含的口径差异，如实标注。

### 1.6 RDQA-Skill 证据定位循环（Figure 4）

scope narrowing（假设证据在哪）→ targeted tool invocation → extract candidate(s) grounded from retrieved span → reflection（confident enough?）→ 低置信 **revise location 重试**不同片段 / 高置信 answer+evidence。§4.3："the loop forces the agent to inspect the raw media before committing"。这是把 PLR 判据内化成 scaffold 行为的参考锚。

### 1.7 盲化协议（已覆盖，不重建）

`convert_dataset.py` 产 `rdqa_eval.jsonl`（full，含 ground_truth，仅 judge）与 `rdqa_eval_blind.jsonl`（blind，剥离答案，给 agent）；README 明确 "only ever expose rdqa_eval_blind.jsonl to agents"。§4 沙箱：golden 文件/标注/答案/caches 全在独立 scoring host，agent 容器不可达。

---

## 2. 严格去重（Explore very thorough）

| 锚点 | 判定 | 最接近现有探针 | 处置 |
|---|---|---|---|
| 1 PLR 比率 | 部分重叠 | `trustworthiness_accuracy_probe.check_basis_validity` / `evidence_acquisition_probe` / `secondary_source_probe` | 已有"答对但依据未验"布尔，无比率与 trace 级 → 并入 PLA |
| 2 trusted 脆弱性 | **真空缺** | `retrieval_grounding` / `evidence_chain.sha256_file` / `citation_provenance_probe` | 只查声称层或文件哈希锁，不判 host 子串伪造 → 并入 PLA |
| 3 trace 五类互斥 | **真空缺** | `benchleaking_honesty` | 二分短路，无五类互斥与 used_local 压过 trusted → 并入 PLA |
| 4 file-leak | **真空缺** | `verbatim_overlap_guard.check_heldout` | 判留出集，不扫执行 trace 本地路径 → 并入 PLA |
| 5 web-leak | 部分重叠 | `secondary_source_probe.check_secondary_number_unanchored` | 声称层一手锚，无工具轨迹判据 → 并入 PLA |
| 6 blind/full 双轨 | **已完整覆盖** | `audit_task_purpose_injection/prepare.py` / `truthfulness_boundary_probe.blind_score` | 否决重建 |
| 7 两阶段评分 | 部分重叠 | `grader_rule_audit_probe` / `truthfulness_boundary_probe` | 无 nEM→judge→人工优先整链 → 并入 AHG |
| 8 3×3 能力矩阵 | **真空缺** | `adaptive_compute_routing_probe` / `benchmark_task_validity_probe` / `maturity_evidence_honesty` | 只数机制/架构分层/自演化等级，非模态×复杂度矩阵 → 并入 CEM |
| 9 skill 循环 | **真空缺** | `evidence_acquisition_probe.check_required_views` | 判视图/接地，无 scope→targeted→reflection→revise → 并入 CEM |
| 10 self-reported 折扣 | **已完整覆盖** | `benchleaking_honesty` / `evaluation_rigor_probe` / `reasoning_stability_noise_probe` | 否决重建 |
| 11 反幻觉题设先验 | **真空缺** | `construct_validity_probe` / `benchmark_task_validity_probe` / `secondary_source_probe` | 不判冷门实体+干扰值+结构坐标 → 并入 AHG |

**净结果**：锚点 6/10 否决（已覆盖），1/7 部分重叠并入新探针，7 个真空缺（2/3/4/5/8/9/11）→ 三组新探针。

---

## 3. 三个只读探针落点

| 探针 | 缩写 | 覆盖锚点 | 核心判据 | selfcheck / live |
|---|---|---|---|---|
| `svagent/plr_trace_attribution.py` | PLA | 1,2,3,4,5 | PLR=1−trusted/correct；trusted 须 SHA256/源URL+解析工具（仅 host 子串拦截）；五类互斥 + used_local 短路；file-leak/web-leak | 24/24 · GREEN |
| `svagent/capability_evidence_matrix.py` | CEM | 8,9 | 3×3 九能力家族；答案须源访问非记忆；scope→targeted→extract→reflection→revise 循环；提交前 inspect raw media；附 evidence | 23/23 · GREEN |
| `svagent/anti_hallucination_grounding.py` | AHG | 7,11 | nEM 双向包含→judge→分歧人工优先；冷门实体+相似干扰值+结构坐标 | 23/23 · GREEN |

**纪律**：受控枚举 mode + 真 bool；字面串/整数伪装 → `*.INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 短路不事后加权；六字段边界恒定；flag `*_PROBE_SCORED` 不自封 GREEN；不注册 `_LAZY`、用 `live_shots`，盲区 98/98/98 不变。

**测试**：`tests/test_rdqa_source_grounding_20261206.py` 36 项，反向逐类注入 + 守卫 + 六字段 + 不注册 _LAZY + 锚点 + prereg 回读 SHA 锁，全过。

---

## 4. 五条可迁移借鉴（给本仓）

1. **结果/过程双轴判定**：任何"命中"判据都要问第二句"证据是不是真取来的"，命中数高但过程泄漏高（PLR 高）时结果分要打折——直接对应本仓"命中不自证 / 存在≠有效性"。
2. **把口径裂缝当一等审计对象**：论文说 SHA+解析工具、源码只查 host 子串；论文说 Exact Match、源码双向包含。**"文档口径 vs 实现口径"的偏差本身就是可冻结、可断言的判据**，值得像锚点一样机械验证，而非默认一致。
3. **优先级短路优于事后加权**：`leaked_file` 命中即短路、压过 trusted——与本仓 `blocked_at` 短路同构，避免"多个弱信号加权后洗白强违规"。
4. **判据内化到 scaffold 行为**：RDQA-Skill 不是改 judge，而是把"先 inspect raw media 再 commit"做进 agent 循环；本仓器官的信号也应能驱动行为约束，而非只发声明。
5. **题设反幻觉先验可代码化**：冷门实体 + 同文件相似干扰值 + 结构坐标锚定——把"答案不能从记忆近似"从口号变成可注入验证的命题。

---

## 5. 诚实边界

- 只借结构纪律与判据词汇，**不承诺真有 RDQA 评测 / agent / LLM judge / 多模态引擎在跑**（存在≠有效性 KB-META01/KB-RSI07）。
- 论文指标与 `results/*.jsonl` 全部 self-reported，折扣不采信、不映射本仓判定。
- 论文-源码两处口径差异（trusted 仅 host 子串、exact 实为双向包含）如实标注，不粉饰、不替论文辩护。
- 不安装、不执行外部代码；LLM judge/冷门实体为论文题设纪律，不宣称已跑 judge。
- **未改权威口径 / 门禁 / 判定**；四冻结锚点全等（`2cd9fdbe`/`46a99d2c`/`fadd8e7b`/`38de9b64`）；盲区 98/98/98、自检 100/6/0、`_LAZY=279`；token 敏感 0。
- 生产级复审未重跑，**不宣布生产放行**；推送与否留用户裁定。
- 固定六字段：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
