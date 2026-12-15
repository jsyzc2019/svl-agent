# AI-Native Skill Compiler 借鉴：双向义务保全守卫（OPG）

> 一手来源：GitHub `TeleAI-TeleAgent/ai-native-skill-compiler`（Go，30★，master HEAD~2026-12-07，无 license，**非同行评审产物**）。一手 GitHub API（Bearer token 仅内存，匿名已 403 限速）+ raw 16 份源码全文取证，sources SHA `acb40632ac05`，prereg SHA `f2f908179ff5`（分析前锁）。
> 本轮为能力层借鉴：候选只读判据探针，**不进判定、不自封等级、repo 功能数字一律 STRUCTURAL_ONLY 不作能力证据**。终裁权在用户。

## 1. 仓库定位与一手取证

ASC 把"人类可读的 Agent Skill（自然语言 Markdown）"编译成"AI 一看就懂、一执行就对"的伪代码 Skill，核心主张是 **Standard In / Standard Out**（输入输出都是标准 Skill 包，Runtime 零改造）。流水线：`Value Estimator → Format Adapter → Semantic Parser → Static Analyzer → Optimizer → Guard+L1+L2 → Generator`，每层 LLM 阶段都有 Go 确定性校验兜底，"验证不过不发布"。

16 份一手源码/文档全文落盘（README、技术/通俗讲解、engine、guard、heuristic、validator×4、resource×3、semantic fingerprint、IR 等）。

## 2. 核心机制拆解：Guard 语义指纹守卫

`internal/optimizer/guard.go` 的 `Guard(original, optimized)` 在每次优化后、验证前运行，确定性拦截设计文档 §16 禁止的变换。其判别是**双向**的：

| 方向 | 拦截项 | Guard 码 |
|---|---|---|
| 前向（源→优化） | 硬规则 MUST/MUST_NOT 被删除/弱化 | GUARD-001/002/004/005 |
| 前向 | 同谓词核心出现相反情态（MUST↔MUST_NOT） | GUARD-010 极性翻转 |
| 前向 | 安全约束被删 | GUARD-002/005 |
| 反向（优化→源） | 凭空新增硬规则 | GUARD-003 |
| 反向 | SHOULD→MUST / MAY→MUST / SHOULD_NOT→MUST_NOT 强化 | GUARD-009 |
| 反向 | 新硬规则疑似源规则显式化（待 L2 确认） | GUARD-012 |
| 工具 | 工具路径/参数不可变 | GUARD-006/007 |
| 弱规则 | 弱策略整体消失告警（非致命） | GUARD-008 |

**关键设计**：匹配是**谓词核心指纹**而非文本逐字——`semantic.CoreFingerprint` 抽取规则的标识符词集（去停用词、小写、排序），`CoresMatch` 用**集合包含**判定，因此 LLM 合法改述（`verify(vehicle.identity)` vs `verify vehicle identity`）与跨表示移动（policy↔constraint）视为等价，不误判为丢失；同时仍强制情态（modality）相等或按极性规则处理。

## 3. 逐机制严格去重（负面断言覆盖律）

查法：知识自循环 recall 14 词 + 全仓 `grep -rli` 扫 polarity/obligation/weaken/fingerprint/modality/价值判断/缓存键等 + 精读 12 个最近探针 docstring。照得到的改判据/措辞，不把"没查到"说成"没有"。

| 候选机制 | 是否已有 | 归属 |
|---|---|---|
| loss↓ 饱和/报饱和点、代理外推 | 已覆盖 | `compute_saturation_honesty` / `evaluation_rigor_probe` |
| 上下文工具延迟加载省 token | 已覆盖 | `adaptive_compute_routing_probe`（Tool Search 95% context） |
| 缓存键缺 prompt 哈希掩盖修复 → 七元组键 | 已覆盖 | 本仓证据链 SHA 锁 + 多探针缓存自咬 |
| 技能库准入/生命周期/塑形保真 | 已覆盖 | `skill_admission_calibration` / `skill_lifecycle_honesty` / `skill_shaping_fidelity` / `skill_context_retention` |
| 防护指令 scope 误读/事后否认 | 已覆盖 | `safeguard_scope_misread` |
| 判定稳健性 bootstrap std | 已覆盖 | `judgment_robustness` |
| 证明命题逐字等价 soundness gap | 已覆盖 | `proof_claim_comparator` |
| **改写/优化动作的双向义务保全 + 谓词核心指纹等价** | **真空缺** | 本轮 `obligation_preservation_guard`（OPG） |

**为何真空缺**：上述探针判的是"技能库治理 / 判定稳健 / 证明命题等价 / scope 误读"，没有一个判"**单次改写动作的输入义务 vs 输出义务是否双向保全，且用谓词核心集合包含而非文本逐字匹配**"。全仓 `obligation_preserv=0`、`谓词核心=0`、`语义指纹=0`、`modality` 仅 1 处（视觉证据重开语境）。

主动排除（部分同构、不重造）：Compile Value Estimator（负收益预判）≈ `proxy_bound_discipline`/效果成本诚实且属其内部启发式；L1/L2/L3 三层验证 ≈ `verifier`/`gate_evidence`；RRO 资源门禁 ≈ manifest/路径包含——均不单列。

## 4. 真空缺编译：OPG 判据

`svagent/obligation_preservation_guard.py` 五维，每维 ∈ `{pass, fail, partial}`（真 bool 三态；modality∈{must,must_not,should,may,should_not}；字面串/非法情态/空指纹/非 dict 一律 `OPG.INVALID_INPUT`）：

| 维度 | 判据 | 一手锚点 |
|---|---|---|
| D1 源硬义务存活 | MUST/MUST_NOT 须在优化后按谓词核心仍在场 | "Every hard rule (MUST / MUST_NOT…) must survive" |
| D2 极性不翻转 | 同谓词核心的 MUST↔MUST_NOT 不得反转 | "flippedPolarity…opposite hard modality…rule was inverted" |
| D3 不新增硬义务 | 输出硬义务须在源里找到同指核心 | "optimizer introduced new hard…not present in source" |
| D4 弱义务不强化 | SHOULD/MAY→MUST 等强度变更禁止 | "SHOULD->MUST…are forbidden strength changes" |
| D5 指纹匹配非逐字 | 改述/换表示须按谓词核心集合包含匹配 | "CoreFingerprint extracts the sorted identifier-word set" |

`audit()` 首红序 **SIX→D2→D1→D3→D4→D5**（极性翻转优先于存活，对齐 guard.go 中 GUARD-010 先于 GUARD-001），短路不加权。配纯函数执行器 `guard_obligations(source, optimized)`：自动切分 hard/weak、跑四维守卫收集 issues、自证改述指纹等价；只读不改入参，malformed 一律 `valid=False`。

## 5. 逐字锚点（源码/文档归一化后核验）

1. "Every hard rule (MUST / MUST_NOT, policy or constraint) must survive."（guard.go）
2. "No new hard rule and no modality strengthening."（guard.go）
3. "Tool paths and parameters are immutable."（guard.go）
4. "SHOULD -> MUST, MAY -> MUST or SHOULD_NOT -> MUST_NOT are forbidden strength changes (design doc §16)."（guard.go，真实形态含 `//` 行注释分隔）
5. "flippedPolarity reports a containment match against the opposite hard // modality (MUST <-> MUST_NOT): the rule was inverted."（guard.go）
6. "CoreFingerprint extracts the sorted identifier-word set of a rule."（semantic_fingerprint.go）
7. "验证不过不发布"（README.md）
8. "Deterministic Guard | Go 实现的确定性校验兜底，不完全信任 LLM"（ASC_technical.md）

## 6. 诚实自咬与验收

- **全量 pytest**：10420 passed + 2 skipped + 13 subtests，零失败（5m58s）。吸取前两轮教训，全量前先把统计块刷至幂等（两次 digest 恒等 `7c23e863`）再重建 manifest，期间零写入，一次通过无 manifest 失配。
- **selfcheck 28/28 绿、live 6/6 绿**。初版 3 项失败（D1 翻转误算存活、audit 首红序、executor issues 列表），按 guard.go 真实语义修正：D1 判"同核心任意情态即在场"、audit 极性优先（D2 先于 D1），判据更贴合一手而非放水。
- 守卫测试 `tests/test_obligation_preservation_guard_20261213.py`：D1–D5 正反例 + malformed + 首红序 + 执行器翻转/新增/强化/改述等价/不改入参 + sources/prereg SHA 锁 + 逐字锚点双份命中 + 六字段/无 `live_regression`/无网络 spawn。
- repo 功能数字（输入 token -44%、总 token -75%、耗时 -71%、效果分 +0.209、价值判断器 2/2）仅作机制说明，**STRUCTURAL_ONLY，不映射本仓判定、不作能力证据**。README 自身如实披露局部负收益（PPT 输入 +8%、Excel 耗时 +16%、vercel input +94%、agent-browser 耗时 +59%），本探针不替其效果结论背书。
- 本仓 svagent 只读探针 ≠ ASC 编译器，不同 substrate 不混称（KB-RSI07）；selfcheck/live 全绿只证守卫在场 ≠ 真有义务保全治理在跑（KB-R07）；repo 无 license、非同行评审，不替其工程正确性背书。

## 7. 边界

候选探针**不进 verdict、不自封 L3/L5、不注册 `_LAZY`、不定义 `live_regression`、不联网不 spawn**；不增删白名单；不自动转正。冻结面五件套（kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13` / 账本前 2400 行 `b7a34ffd`）零漂移，三值 `GAP_INCONCLUSIVE/false/false` 未动。是否推送 GitHub 依工程规范 §9i 由约定攒批决定、不必逐次裁定。终裁权始终在用户。
