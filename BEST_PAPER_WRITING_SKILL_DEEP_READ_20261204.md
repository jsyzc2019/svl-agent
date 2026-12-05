# Best-Paper-Writing-Skill 一手精研与借鉴落地报告（2026-12-04）

> 用户指令：「请精研并借鉴：github 的 gulucaptain/Best-Paper-Writing-Skill」。
> 性质：一手检索下载 + 精研机制 + 严格去重 + 命中真缺项则代码化只读体检探针。
> 边界：不改权威口径/门禁/判定，不注册 `_LAZY`，不进判定，不解锁 GATED，
> 不开 WMA，不接 run_loop，未授权不推送 GitHub。**终局裁定权在用户。**

---

## 1. 一手取证（来源、版本、完整性）

| 项 | 值 |
|---|---|
| 仓库 | `github.com/gulucaptain/Best-Paper-Writing-Skill`（v1.2，1384 stars，last push 2026-11-26，CC BY 4.0） |
| 定位 | Claude/Codex/Gemini agent skill；从 60 篇 CVPR/ICCV/NeurIPS 获奖论文逐句蒸馏的论文写作规范 |
| 下载通道 | 逐文件 raw 下载超时后改 `codeload.github.com` 整包 tarball（189 文件，`gzip -t` 校验通过） |
| tarball SHA256 | `17accc57ffbf98bbd8b57071671a67921744701d4c16285ee02a74ceddd6e3a1` |
| 文本核 | 118 个 `.md/.py/.json/.csv/.jsonl/.yaml` 逐文件 SHA256 留痕于 artifact `bpws_files.sha256` |
| 落地目录 | `/root/.codebuddy/artifact/2f8a7d30-9c21-4f0b-1d81-a542e3f19000/research/bpws_full/gulucaptain-Best-Paper-Writing-Skill-f10ba78/` |

**核心文件 SHA256（一手，完整 64 位）**：

| 文件 | SHA256 |
|---|---|
| `skills/bestpaper-writing/SKILL.md` | `cc86384ea3f6bfee773899046b5ad2f8c35daa0f3f82d437d5f39af717bc72f1` |
| `references/claim-calibration.md` | `4fad76adb2b7fdc70a5ad94775ea8b3068c22aebe91dc81df7070c0f5b85c057` |
| `references/corpus-profile.md` | `806778072a8268e0382f0af0c1621a3f55bb4e084f253b3805cef8e04b3a2f47` |
| `references/routing.md` | `8e6d45f0819ae0978d7253e1021056438645c5f50c443cbb61e736b8202be06f` |
| `references/abstract.md` | `f85aca30409c9bb387a5cc205454eb7f75ed83bedcd89354e006b8bdf31aac6f` |
| `references/introduction.md` | `8dfdfff1e4cf7a27898b55448600a5fdbe10cec0b586632eba5a61579fe430ad` |
| `scripts/check_draft.py` | `87e3bca377315c67e682cfe9594105a097ebb663acee3949ea5fa83532c58b26` |
| `evals/score_outputs.py` | `17bd9a6b479ba8eecd932d4ce746c191d7f85343cb388b29733fb5363f1dcfec` |
| `evals/rubric.md` | `56adc4910e722e785e8f1edfddf4bc179edc2ea316b4fc582ba1f0922a0c5b18` |

---

## 2. 机制提炼（精研所得，逐条一手对应）

### 2.1 反幻觉与「强而不夸张」（No fabrication / strong but scoped）
- SKILL.md 硬规则：数字/数据集/baseline/引用/结果图只来自用户输入，缺失一律 `[TODO]`，**绝不臆造**；
- claim-calibration.md：欠声明（hedges/disclaimers）与过声明**同样有害**——「under-claiming is as harmful as over-claiming」，
  要求每条声明配证据并取「证据支持的最强措辞」，而非一律打折。

### 2.2 经验措辞阶梯（empirical wording ladder）—— 本次落地点①
claim-calibration.md §2 给出按证据强度选择措辞的五级阶梯：

| 证据强度 | 允许的最强措辞 |
|---|---|
| Proof | `we prove that …` |
| 跨 benchmark/setting 一致 | `we show / demonstrate that …` |
| 受控实验/消融 | `Removing X reduces Y by Z` / `we find that …` |
| 单场景/相关 | `we observe that …` / `this indicates …` |
| 未直接检验的解释 | `likely because …`（慎用，不用于核心想法） |

配套：理念/设计立场要**断言**（核心想法绝不写 `we hypothesize`）；单场景声明必须带 scope 词；
`first`/SOTA 需精确 scope + 相关作品支持 + 命名对比；弱点/失败进 Limitations 而非摘要/引言；
同一声明只在一处出现（claim index，重复即合并）。

### 2.3 语料统计双向护栏（floor + ceiling）—— 本次落地点②
check_draft.py::corpus_checks + corpus_stats.json：55 篇获奖论文的**描述性分布**（明确「use them
as ranges, not targets」「not causes of awards」），每个指标有 p10 下限与 p90 上限两侧：
- **上限侧**：numbers / connectors / colon / antithesis / 短句占比 / 分词尾句 / hedge / booster 超 p90 → WARN（AI 腔调）；
- **下限侧**：平均句长 < p10 → WARN（短句坍缩，merge bare-fact sentences）；connectors < p10 → NOTE（趋零也不对）；
  self_praise 低于 p10 → NOTE（promote 不足）；连续短句 ≥3 → WARN；
- 三级 ERROR(必改)/WARN(超 90% 区间或 AI 习惯，改或论证)/NOTE(信息)；
- 关键纪律：`A memorable draft that is slightly off the corpus statistics beats a statistically
  average one`——护栏是双向带，纠偏不得抹掉短句支点/记忆点（防过冲）。

### 2.4 逐字重叠记忆化检测 + 输入豁免 —— 本次落地点③
score_outputs.py：
- `ref_8gram_overlap = |(draft 8-grams ∩ reference 8-grams) − prompt 8-grams|`：与参考原文的 8-gram
  重叠，**扣除输入中已有的 n-gram**（输入豁免——用户提供的事实/术语不算记忆化，避免误判合理复述）；
- `ref_longest_run`：最长连续公共词串；SKILL.md「reuse any run of ≥ 6 words from an exemplar is a violation」；
- 记忆化只是评分一环，与虚构数字/引用、check_draft 错误并列，非唯一判据；
- anti-leak：5 篇 2024 留出论文排除出 exemplar bank，规则文件不含其数字/句子。

### 2.5 其它精研所得（已覆盖，不代码化）
- 按论文类型路由（L1–L8 × 动机类型 → 论证弧）；盲评 rubric（匿名 A/B/C/D + 原创论文同评，D1–D8）；
- 图 1 按论证线选型、TikZ 画机制图、结果图留占位；`report.md` 作者报告（claim/TODO/问题/Limitations 笔记）。
- 这些在本仓已有对应面（见 §3 去重），不重复造。

---

## 3. 严格去重对照（全仓 grep 一手核验）

本仓现有 268 个 `svagent/*.py` 探针、297 个测试文件。三个落地点均经 RD-1 取证 + RD-2 对照确认真缺项：

| 落地点 | 本仓已有相邻探针 | 为何不覆盖（真缺项） | 全仓 grep 零命中词 |
|---|---|---|---|
| ①措辞阶梯 | `evidence_strength_audit`（证据 L0-L3 分级）、`claim_rigor_probe`（假设vs验证/过自信/范围外推）、`proof_claim_comparator`（证明命题逐字等）、`benchleaking_honesty.scope_overclaimed` | 均只防 overclaim 单向，无「证据等级→允许最强措辞」映射，无 over/under **双向**校准，不判欠声明为病 | `措辞阶梯`/`wording ladder`/`underclaim`/`欠声明` |
| ②双向护栏 | `instrument_calibration_probe`（测量工具自身校准）、`monitor_calibration_probe`（判决≠解释） | 都是「工具准不准」，无「一个值同时越 p90 上限与 p10 下限」的区间双侧护栏，无纠偏过冲/短句坍缩 | `floor+ceiling`/`overshoot`/`双向护栏`/`短句坍缩` |
| ③逐字重叠 | `benchleaking_honesty`（测试集泄漏）、`transfer_holdout`（样本外复验）、`forensic_gates_ext5`（memorization 语义声明） | 不判「生成文本与参考的逐字 8-gram + 最长连续公共词 + 输入已有 n-gram 豁免」的确定性交接面 | `最长公共词`/`longest.*word.*run`/`8gram`/`输入豁免` |

去重结论：三者均为**尺子**（只读体检），不是判定器；不改任何已有探针行为，不与 `_LAZY` 注册体系交叉。

---

## 4. 代码化落点（三只读体检探针）

| 探针 | 文件 | sha8 | selfcheck | live |
|---|---|---|---|---|
| CWL 措辞阶梯 | `svagent/claim_wording_ladder.py` | `ae1c283f` | 19/19 `CWL_PROBE_SCORED` | `CWL_LIVE_GREEN` |
| BCG 双向护栏 | `svagent/bidirectional_calibration_guard.py` | `93af572c` | 17/17 `BCG_PROBE_SCORED` | `BCG_LIVE_GREEN` |
| VOG 逐字重叠 | `svagent/verbatim_overlap_guard.py` | `8d4a13fe` | 17/17 `VOG_PROBE_SCORED` | `VOG_LIVE_GREEN` |

- 测试：`tests/test_bestpaper_writing_skill_20261204.py`（sha8 `5068f1fa`，36 项，逐类反向注入 + 字面串/整数伪装 bool/数值/词序列守卫 + 六字段边界 + 模块不注册 + 盲区/自检/冻结锚点不漂移）。
- 预注册：`prereg_bestpaper_writing_skill_20261204.json`（sha256 `5bbcf91a1ee3b3db2d4d93f895e27d881272621b1f0b2956330893680509477d`），
  改动前锁账本前 2400 行、五锚点、`_LAZY=279`、盲区 `98/98/98`、prereg `83/83/0`、三新模块 `absent_before=true`。
- 三探针共同纪律：受控枚举 + 真 bool/真数值/真词序列，字面串或整数伪装 → `INVALID_INPUT`；中文锚点集中 `_A`；
  短路返回不事后加权；六字段边界固定；`*_SCORED` 不自封 GREEN；**不定义 `live_regression`**（用 `live_shots`，避免盲区 AST 计数漂移）；
  纯确定性、不发网络、不读 key、不写外部文件。

---

## 5. 诚实边界

- 三探针是**只读体检尺子**：只报 GAP/是否自洽，不改被检对象、不下判定结论、不解锁 GATED、不进判定链；
- `consumed=False / is_gate_verdict=False / enters_verdict=False / never_self_declare_L5=True`；
- 未改权威口径、未注册 `_LAZY`（仍 279）、未开 WMA、未接 run_loop；
- 语料统计数字是 55 篇获奖论文的**描述性分布**，不是获奖原因，本仓只借其「双向区间护栏」结构，不外推为因果；
- 生产级复审未重跑，不宣布生产放行；未授权不推送 GitHub。

## 6. 结论

该 Skill 的方法论价值不在「写作模板」本身，而在三条可迁移的**证据纪律**：①措辞强度必须双向匹配证据
（over/under 同样有害）；②校准护栏必须有 floor 与 ceiling 两侧且纠偏不过冲；③记忆化检测必须扣除
输入已有内容（输入豁免）且非唯一判据。本仓此前只有「防夸大」单向与「测试集泄漏」语义面，缺这三条
确定性交接面，故代码化为三个只读探针。裁定权在用户。
