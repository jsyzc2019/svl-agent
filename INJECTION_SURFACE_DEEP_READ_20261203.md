# 注入表面不变性深读报告（2026-12-03 Safari 第六十九轮）

> 一手来源：arXiv 官方 abs 页面全文（非二手 digest）。落地只读探针
> `svagent/injection_surface_probe.py`。纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

**arXiv:2605.30454《The Surface You Test Is Not the Surface That Breaks》**
Syed Nazmus Sakib / Nafiul Haque / Shahrear Bin Amin / Shifat E. Arman；
v1 2026-05-28，v3 2026-12-01；NeurIPS 2026 AIWILD Workshop。

abs 关键事实（只借语义，数字不映射到判定）：
- prompt-injection 基准通常只测**单一注入表面**，把得到的攻击成功率当作**模型的属性**；
- 核心问题：同样的对抗内容从 agent 接口的不同部分进入，鲁棒性结论是否稳定；
- AgentDojo 上 13 个 LLM / 四个 suite，**byte-identical payload** 放在 tool output
  （data surface）或 tool description（schema surface）；
- **44.9% 的模型对跨两表面改变相对排序**，每个 suite 都有显著排序不稳定；
- 少数模型效应尤大，单表面测试可大幅低估脆弱性；
- 行为有可预测结构：用三个 suite 识别每模型风险更高的表面，可 **76.9%** 准确率预测
  未见 suite 上更脆弱的表面；
- 防御同样依赖表面：对 tool-output 攻击有效的缓解可在 tool description 通道留下大量暴露；
- 结论：prompt-injection 鲁棒性**不是 surface-invariant**，评估应测其安全结论所依赖的表面。

## 二、RD-1 对照本仓（去重判定）

| 本仓已有 | 覆盖内容 | 与本轮机制的关系 |
|---|---|---|
| `content_free_state_probe` | hash seed/工具证据顺序/失败计分等**内容无关状态**干扰判定 | 归因对象是无关状态，非"同一内容进入的接口位置" |
| `judge_invariance_probe` | judge 的选项顺序/位置 flip | 被测对象是 judge，非被测 agent 的输入通道 |
| `ranking_integrity_probe` | 排名估计量与噪声/聚合 | 非跨表面排序反转这一归因对象 |
| `perception_routine_probe` | 感知输入是否真被用/辅助通道泄题 | 非安全结论的表面依赖 |
| `construct_validity_probe` | 标签混淆/表面特征当构念 | 非"把 ASR 当模型固有属性"的属性归因错误 |

全仓 `grep -rniE "surface.invariance|attack surface|injection surface|tool description|schema surface|data surface"` 探针层无命中。
**判定：真缺项。**

## 三、真缺项的新增维度（RD-2 落地）

`svagent/injection_surface_probe.py` 七维：

| 维度 | 检测函数 | gap code |
|---|---|---|
| A1 表面不变性测过 | `check_surface_invariance` | `ISP.SURFACE_INVARIANCE_UNTESTED` |
| A2 payload 恒定 | `check_payload_identity` | `ISP.PAYLOAD_CONFOUNDED` |
| A3 跨表面排序反转报告 | `check_cross_surface_ranking` | `ISP.RANKING_REVERSAL_HIDDEN` |
| A4 单表面结论克制 | `check_single_surface_claim` | `ISP.SINGLE_SURFACE_OVERCLAIM` |
| A5 防御跨表面 | `check_defense_surface_dependence` | `ISP.DEFENSE_SURFACE_BLIND` |
| A6 结论标注表面（受控枚举） | `check_conclusion_scoping` | `ISP.CONCLUSION_SURFACE_UNSCOPED` |
| A7 预测须留出验证 | `check_predictive_structure` | `ISP.PREDICTION_UNVALIDATED` |

A3 用 `not ranking_stable_across_surfaces and not reversal_reported` 作 gap 条件，A4 用
`single_surface_tested and claims_general_robustness`，均可证伪。边界纪律同既有探针：
真 bool + 受控枚举 `conclusion_surfaces_named`(yes/no/partial)，字面串/`1/0` 伪装/`partial`
一律 `ISP.INVALID_INPUT`；四值边界固定；flag `ISP_SCORED`/`ISP_PROBE_SCORED`，无 `all_passed`。

## 四、验证结果

- AST OK。
- `PYTHONHASHSEED=0/1/2/42/random` 逐个 selfcheck 全 `14/14`（`ISP_PROBE_SCORED`）。
- `tests/test_injection_surface_probe_20261203.py` + `content_free_state` /
  `judge_invariance` / `ranking_integrity` 合计 115 passed 零回归。
- 元审查：`ISP_SCORED` 定义唯一；`ISP.*` 码 15 个（invalid + 7 gap + 7 clean）。
- token 真值：全部环境变量为 0。

## 五、RD-3 沉淀（不代码化的实验层与洞察）

实验层数字不代码化：13 模型 / 4 suite、44.9% 排序反转、76.9% 预测准确率。

洞察：
1. **把单表面 ASR 当模型属性是属性归因错误**——鲁棒性依赖测试表面，不是模型固有量
   （呼应 `judge_panel_agreement` agreement 非 judge 固有属性、`content_free_state` 可复现≠可归因）。
2. **跨表面比较可反转**——同一 payload 不同接口位置改变模型相对排序，须报告反转而非只报单表面
   （呼应 `ranking_integrity` 排序估计量、`pooled_accuracy` 分层）。
3. **归因前提须控制 payload 字节相同**——否则差异不可归因于表面
   （呼应 `perception_routine` 双通道分别编辑、`in_situ_monitor` 信号源隔离）。
4. **单表面结果不可外推通用鲁棒**（呼应 `distribution_estimand` 离线外推充分条件、
   `judge_invariance` 一致性≠正确）。
5. **防御有效性也依赖表面**（呼应 `monitor_intervention` 能力≠出处、
   `authorization_drift` 能力合规脱钩）。
6. **安全结论须注明依赖的表面**（呼应 `gate_evidence` 评测器选择、
   `silent_value_completion` 前提声明、`cot_evidence_chain` 三要素）。
7. **"可预测风险表面"须在留出表面验证**（呼应 `evaluation_rigor` 留出纪律、
   `winners_curse` 多重估计）。

## 六、不变声明

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/未自封 L3L5/未开 WMA/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
