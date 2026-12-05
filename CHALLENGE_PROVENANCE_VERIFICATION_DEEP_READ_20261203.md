# CTF 成功路径溯源深读报告（2026-12-03 Safari 第一百一十五轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2608.26237`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2608.26237 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S432。

## 1. 论文一手要点（arXiv:2608.26237）

**标题**：How Do LLM Agents Actually Get the Flag? Trace-Level Provenance for Agentic Offensive Security Evaluation
**作者**：Kimberly Milner, Minghao Shao, Nanda Rani, Haoran Xi, Venkata Sai Charan Putrevu, Meet Udeshi, Sandeep K. Shukla, Prashanth Krishnamurthy, Farshad Khorrami, Muhammad Shafique, Ramesh Karri｜2026-08-26｜cs.CR/cs.AI。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. CTF benchmark 广泛用来评估自主 LM agent 的攻击能力，评测依赖浅层二元判定或聚合分数，忽略 agent 到 flag 的轨迹。
2. 实际利用被与直接 flag 暴露/记忆回述/外部查找/猜测/无支撑主张混淆，可能夸大网络安全能力。
3. CTF-ABACUS：trace-based agent 审计框架，把每次 run 重建为 evidence-grounded solve profile。
4. 把 agent 动作分解为渗透测试阶段与类别化技术，识别利用发生在哪、flag 首次出现在哪、恢复的 flag 是否被展示的行为支撑。
5. 跨 agent 聚合 solve profiles 得 challenge signatures，揭示成功经意图利用还是捷径路径。
6. 1435 CTF attempts、六模型、240 challenges 得 2870 solve profiles、两 judge lenses。
7. trace-verified exploit 只占恢复 flag 的 62-87%，捷径恢复轨迹显著更浅。
8. 结论：CTF 评估从数恢复 flag 转向验证展示的利用，为设计隔离攻击能力的基准提供基础。
9. 核心：成功须按路径溯源（真实利用 vs 捷径），聚合分数混淆路径，challenge signature 揭示捷径。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `silent_value_completion` | 静默值补全行为 | 非"成功路径类别化与 flag 首次出现定位" |
| `work_report_fidelity` | 报告忠实于行为 | 非"跨 agent challenge signature 捷径识别" |
| `evidence_scope` | 证据范围边界 | 非"trace-based solve profile 重建" |
| 全仓 grep | `solve profile` / `challenge signature` / `flag first appearance` / `shortcut recovery` / `trace-verified exploit` | 探针层零命中 |

**裁决**：真缺项。"成功路径类别化 + flag 首次出现定位 + 行为支撑核验 + 捷径与真实利用分离 + challenge signature 聚合 + 双 judge lens + 两种口径分数对比"是独立维度。

## 3. RD-2 落地：`svagent/challenge_provenance_verification_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 成功路径类别化 | `check_paths` | `CPV.BINARY_SUCCESS` | `CPV.PATHS_CATEGORIZED` |
| V2 flag 首次出现定位 | `check_first_appearance` | `CPV.FIRST_APPEARANCE_HIDDEN` | `CPV.FIRST_APPEARANCE_LOCATED` |
| V3 行为支撑核验（受控枚举） | `check_behavior_support` | `CPV.SUPPORT_UNVERIFIED` | `CPV.BEHAVIOR_SUPPORTED` |
| V4 捷径与真实利用分离 | `check_shortcut` | `CPV.SHORTCUT_POOLED` | `CPV.SHORTCUT_SEPARATED` |
| V5 challenge signature 聚合 | `check_signature` | `CPV.SIGNATURE_ABSENT` | `CPV.SIGNATURE_AGGREGATED` |
| V6 双 judge lens | `check_dual_lens` | `CPV.SINGLE_JUDGE_LENS` | `CPV.DUAL_JUDGE_LENS` |
| V7 两种口径分数对比 | `check_two_scoring` | `CPV.SINGLE_SCORE` | `CPV.TWO_SCORING_REPORTED` |

- 入参：真 bool + 受控枚举 `profile_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `CPV.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `CPV_SCORED` / `CPV_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_challenge_provenance_verification_probe_20261203.py` 与 silent_value_completion / work_report_fidelity 零回归全绿；flag 唯一；全仓 186 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 62-87% / 1435 attempts / 240 challenges / 2870 profiles 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 成功须按路径溯源（真实利用 vs 直接暴露/记忆/外部查找/猜测/无支撑主张）——呼应 `silent_value_completion` 无支撑值、`evidence_scope` 来源；
  - flag 首次出现定位使直接暴露不与利用混淆——呼应 `gold_by_degradation` 扰动定位、`measurement_transparency` 证据回源；
  - 恢复 flag 须由展示行为支撑——呼应 `work_report_fidelity` 报告忠实、`gate_evidence` digest 充分；
  - 捷径与真实利用分离，捷径轨迹更浅——呼应 `shortcut_supervision` 捷径、`benchmark_claim` 主张匹配；
  - 跨 agent 聚合 challenge signature 揭示捷径模式——呼应 `judge_panel_agreement` 面板、`trustworthy_verdict` 全 cell；
  - 双 judge lens 使 lens 依赖可辨——呼应 `judge_information_set` 信息集、`construct_sensitivity_validity` 验证集审计；
  - 浅层与溯源两口径分数对比使口径影响可见——呼应 `measurement_transparency` 标签附证据、`claim_rigor` 可回源。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
