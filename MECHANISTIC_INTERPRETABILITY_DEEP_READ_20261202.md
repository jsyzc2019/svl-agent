# 机制可解释性综述深读借鉴（arXiv:2611.08438）

> 阅读日期：2026-12-02（§4S290 阅读规则生效后第一篇）
> 文献：Barez, Wu, Batra 等 27 作者，《Understanding AI from the Inside: The State of Mechanistic Interpretability for AI Safety》，arXiv:2611.08438v2，提交 2026-11-05 / 修订 2026-11-09，cs.CL/cs.AI/cs.LG。
> 证据分级：一手——arXiv abs 页（标题/27 作者/日期/摘要全文）+ HTML v2 全文 2.5MB/20340 行本地解析成功（含 §1–§14 正文、表 9/12、§12.6 护栏）；无二手转述、无 PDF xref 损坏。论文自报数字仅作背景，不进本仓结论。

## 一句话结论

这篇综述对本仓的最高价值不是"如何看神经网络内部"（那是范畴错误，本仓不训练模型），而是它把**行为评估的四类失效**和**自动化解释声明的五层护栏**讲成了可与本仓逐条同构的纪律语言：本仓判定三值恒 `GAP_INCONCLUSIVE` 正是"测试集污染/基准博弈/评估感知/缺细粒度控制"四病在账本层的防御；而 §7.5 统一评估框架里"说服力≠忠实性"一条，是本仓已有的来源污染审计缺的**声明层统一入口**，已按 RD-2 代码化。

## 二、RD-1 必答：高价值机制清单 × 本仓对照

| # | 论文机制（一手章节） | 本仓现状 | 判定（RD-2/RD-3） |
|---|---|---|---|
| 1 | 行为评估四病：测试集污染饱和 / benchmark gaming 学错机制 / evaluation awareness / 缺细粒度控制（§2） | 已有：§4S271 GT 错位（=污染）、§4S274 纯规则记忆+表面线索（=benchmark gaming）、§4S269 真实返回体（=反评估感知）、判定三值（=不冒充细粒度控制） | RD-3 沉淀知识：已充分覆盖，无缺项，不重复代码化 |
| 2 | 统一评估五维：归因忠实/完备/稳定/因果有效/人类可懂（§7.5，表 9） | 数据层已有 `evidence_consistency_probe`(守恒)、`llm_capability_probe`(盲评重算/CI)、`invariant_probe`(读时重算/反馈来源分离)、`judgment_robustness`(bootstrap 稳定) | RD-3 沉淀：五维在数值/证据层已分散覆盖 |
| 3 | faithfulness–understandability gap：只奖励 persuasive 不奖励 faithful（§7.5.1） | **弱项**：`evidence_strength_audit.check_scoreboard_separation` 只管"机制可运行≠能力有效"，`benchleaking_honesty.scope_overclaimed`、`proof_boundary_honesty.formal_overclaim` 各管一维，无声明层统一入口 | **RD-2 代码化** → `claim_rigor_probe` |
| 4 | Layer5 区分 automated hypotheses(弱证据) vs validated findings(过 human/causal 检查)（§12.6.2） | 弱项：§4S273 黑箱 0.9294 只作能力测量、纯规则不进判定是此纪律实例，但无机器可校验入口 | **RD-2 代码化** → `check_evidence_status_separation` |
| 5 | Layer4 校准置信度：过自信(false positive) 比欠自信更危险；报告错误率（§12.6.2） | 部分：`llm_capability_probe.wilson_ci` 算区间但无"强断言无区间=GAP"规则 | **RD-2 代码化** → `check_confidence_calibration` + `check_error_rate_reported` |
| 6 | Layer5 不超出 validated scope 外推（§12.6.2） | 部分：`benchleaking_honesty.scope_overclaimed` 有，但无受控枚举的 scope 比较 | **RD-2 代码化** → `check_scope_extrapolation` |
| 7 | Layer1 随机抽样人工复核 / Layer2 多变体一致性 / Layer3 对抗后门注入（§12.6.2） | 已有：`external_anchor` 统一 flip 重跑、held-out re-split、注入测试惯例 | RD-3 沉淀：范畴内已覆盖，不新增 |
| 8 | 对抗适应：MI 工具本身可被模型学会对抗，interpretability arms race（§14.3） | 已有：§4S285 来源污染防御、§4S289 控制信号不可伪造 | RD-3 沉淀：哲学同构，机制已覆盖 |
| 9 | MI 不能替代对齐规范（knowing ≠ what to value），需与 oversight/training 并用（§14.4） | 已有：判定权保留人类、不自封 L5、删仓否决权、Ambient=0 | RD-3 沉淀：价值层结论一致，是背书非新机制 |

## 三、RD-2 代码化落地：`svagent/claim_rigor_probe.py`

把"一条证据声明"抽象成五维结构化体检（只读、不进判定、不注册 `_LAZY`、不读 key、不发网络、不写外部）：

| 函数 | 对应论文 | 检出反例 |
|---|---|---|
| `check_evidence_status_separation` | §12.6.2 Layer5 | status=validated 但无独立校验 → `VALIDATED_WITHOUT_CHECK` |
| `check_confidence_calibration` | §12.6.2 Layer4 | certainty=certain 但无置信区间 → `OVERCONFIDENCE_UNCALIBRATED` |
| `check_error_rate_reported` | §12.6.2 Layer4 | 自动化发现不报错误率 → `ERROR_RATE_UNREPORTED` |
| `check_scope_extrapolation` | §12.6.2 Layer5 | 声明范围超出已验证范围 → `SCOPE_EXTRAPOLATED` |
| `check_persuasive_not_faithful` | §7.5.1 | 高可懂度无因果校验 → `PERSUASIVE_NOT_FAITHFUL`（FLAG 非 GAP） |

边界纪律（与 `invariant_probe` 同族）：四值固定（verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True）；字面串 `gcp_.INVALID_INPUT`（`independent_check="yes"` 不算真 bool，承 DeepInfer 控制信号不可伪造）；flag `CLAIM_RIGOR_PROBE_SCORED` 不自封 GREEN。

**可证伪**：`selfcheck()` 验证"能否检出注入的反例"而非"声明是否干净"——12 项覆盖干净放行/五类 GAP/FLAG/字面串拒绝/边界固定/欠自信不误伤。

**不重复造轮子**：数据层三探针的职责边界在模块 docstring 明示，本模块只在声明抽象层给统一入口。

## 四、验收

- 新测试 `tests/test_claim_rigor_probe_20261202.py`：20 passed。
- 探针 selfcheck：12/12，`CLAIM_RIGOR_PROBE_SCORED`。
- 相关既有测试（invariant/evidence_consistency/llm_capability/truthfulness_boundary）：68 passed，零回归。
- token 真值扫描：0 命中；本轮未读取/未驻留 DS/OR 凭据。
- 守恒：未注册 `_LAZY`、未进判定、未改被评 judge、未改任何 sha 锁证据、未解锁 GATED、不自封 L5、删仓否决权完好；判定三值 `GAP_INCONCLUSIVE`/consumed=False/is_gate_verdict=False 不变，Ambient=0。

## 五、RD-3 做不到代码化的部分（沉淀知识，附理由）

1. 论文的 SAE/CLT/电路发现/激活修补/tracing 等**神经网络内部方法**：范畴错误——本仓不训练、不加载黑箱模型进判定（§4S273），无对应对象可代码化，只作机制词汇。
2. 论文的 steering vector/知识编辑/监控等**模型干预**：同上，本仓无模型可干预；且定向干预属能力层，不进判定。
3. 论文的 safety case / 监管者实践（§12.6 Layer5 宏观制度层）：超出单仓工程边界，本仓只在"受控枚举 scope 比较"层面固化最小可执行子集。
4. 论文自报的 benchmark 数字：一手正文未给出可复现数值口径，且非本仓任务，不采信不转述。

## 六、诚实边界

- 本轮只做"声明层体检工具"，**不证明任何被检声明为真**；GAP 是测量事实不是 gate verdict。
- `claim_rigor_probe` 不进判定、不注册 live、不改变任何权威口径（§4S278 的 0.6831 仍为 unseen 权威数字）。
- 论文的"理解是否让模型更安全"这一核心问题，本仓无模型、不回答，也不借其背书判定 GREEN。
- 终局裁定权在用户。
