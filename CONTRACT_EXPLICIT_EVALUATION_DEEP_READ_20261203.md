# 契约显式评估深读报告（2026-12-03 Safari 第一百二十一轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2611.22665`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2611.22665 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S438。

## 1. 论文一手要点（arXiv:2611.22665）

**标题**：Contract-Explicit Evaluation: From Auditing Learned Readers to Scoped Certificates
**作者**：Hao Lu, Weixing Zhu, Ruiyang Li｜2026-11-17｜cs.CL｜50 页 4 图（protocols/map/ledger/per-instance artifacts 全部开源，Submitted to Applied Intelligence）。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. 文档级关系抽取（DocRE）系统的评估读数联合取决于模型与评估契约：gold 版本、评分函数、阈值；排名跨契约反转，但现有方法无法确定哪些比较在反转中存活。
2. 提出 contract-explicit evaluation：预注册五步协议（Declare、Measure、Scope、Certify、Hedge），操作化 Kendall 秩相关的经典一致性分解，划定可认证区域并跨两生态给出 distribution-free census certificates。
3. DocRE 审计（同一内部架构族的 44 次训练运行）：评分维度 scope 到 census certificate（三个标记实例，Clopper–Pearson 上界 0.146）；确认性记录含注册的 negatives；审计为自身简化发现定价——校准旋钮的全部裕度是一个撤回的 commit。
4. LLM-judge census（17 judge、49,938 battles）：12.25% 榜单比较在预声明切分准则下需 hedge（界 0.124；panel-robust 0.143）；探索性两层读数在界 ≤0.072 下认证 69%，对公开人工标签的有效性分解显示 65% 争议 battle 是 judge error 而非歧义。
5. 跨模型证书在真实置信度上被撤回，失败谱系映射边界。
6. 核心：评估结论必须声明契约、测反转、识别存活比较、scope 可认证区域、对争议 hedge、分解 error vs 歧义、声明撤回条件；证书是 scoped 的，不是全域无条件。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `claim_scope` / `construct_sensitivity` | 主张范围与构念 | 非"gold/评分/阈值三契约反转 + scoped certificate" |
| `ambiguity_audit` | 误差 vs 歧义分离 | 非"契约反转下的存活比较识别" |
| `verdict_scope` (CSA/SWR 近亲) | 判定范围 | 非"五步 Declare-Measure-Scope-Certify-Hedge 协议" |
| 全仓 grep | `scoped certificate` / `Clopper` / `concordance decomposition` / `contract-explicit` / `judge error not ambiguity` | 除本新探针外零命中 |

**裁决**：真缺项。"契约显式声明 + 跨契约反转测量 + 存活比较识别 + scoped 可认证区域 + hedge + judge error vs 歧义分解 + 证书撤回条件"是独立维度，既有范围/歧义/构念探针均未覆盖。

## 3. RD-2 落地：`svagent/contract_explicit_evaluation_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 契约显式声明 | `check_contract_declared` | `CEV.CONTRACT_IMPLICIT` | `CEV.CONTRACT_DECLARED` |
| V2 跨契约反转测量 | `check_reversal` | `CEV.SINGLE_CONTRACT` | `CEV.REVERSAL_MEASURED` |
| V3 存活比较识别 | `check_survivors` | `CEV.SURVIVORS_UNKNOWN` | `CEV.SURVIVORS_IDENTIFIED` |
| V4 可认证范围（受控枚举） | `check_scope` | `CEV.SCOPE_UNBOUNDED` | `CEV.SCOPE_CERTIFIED` |
| V5 hedge 机制 | `check_hedge` | `CEV.HEDGE_ABSENT` | `CEV.HEDGE_APPLIED` |
| V6 争议归因 error vs 歧义 | `check_error_vs_ambiguity` | `CEV.AMBIGUITY_ASSUMED` | `CEV.ERROR_VS_AMBIGUITY` |
| V7 证书撤回条件 | `check_withdrawal` | `CEV.CERTIFICATE_UNCONDITIONAL` | `CEV.WITHDRAWAL_CONDITIONS` |

- 入参：真 bool + 受控枚举 `contract_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `CEV.INVALID_INPUT`；`no` 合法触发 V4 gap。
- 四值边界六字段固定；flag `CEV_SCORED` / `CEV_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_contract_explicit_evaluation_probe_20261203.py` 与 judge_panel_agreement / stability_agreement / judge_information_set 零回归全绿；`CEV_SCORED`/`CEV_PROBE_SCORED` 各自唯一；全仓 198 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 44 训练运行 / 17 judge / 49,938 battles / Clopper–Pearson 上界 0.146 / 12.25% hedge / 界 0.124 / 0.143 / 0.072 / 69% / 65% judge error 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 读数联合取决于模型与契约、排名跨契约反转——呼应 `construct_sensitivity` 构念敏感度、`judge_task_dependence` 任务依赖；
  - 现有方法不识别哪些比较在反转中存活——呼应 `claim_rigor` 主张按证据、`verdict_scope` 判定范围；
  - 五步 Declare-Measure-Scope-Certify-Hedge + Kendall 一致性分解——呼应 `evaluation_rigor` 评估严谨、`total_evaluation_error` 分解；
  - 证书是 scoped、distribution-free census，不是全域——呼应 `claim_scope` 范围约束、`never_self_declare_L5` 不自封；
  - 12.25% 争议比较须 hedge、不硬断——呼应 `ambiguity_audit` 歧义审计、`claim_hedging` 谨慎主张；
  - 65% 争议是 judge error 而非歧义，须分解——呼应 `error_vs_ambiguity` 误差歧义分离、`instrument_calibration` 独立校准；
  - 证书在真实置信度上被撤回、失败谱系映射边界——呼应 `monitor_calibration` 判决≠解释、`scope_strength` 边界强度。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
