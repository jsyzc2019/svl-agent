# PESCO-RSI 深读报告（arXiv:2612.11856v1）

> 精研日期 2026-12-19｜Safari 一轮「下一批候选」（承用户"继续 Safari，下一批候选文献"）｜一手源见本目录五文件（SHA 留痕于 sources.json）
> 立场：**只借结构纪律，不背书实验数字**。v34–v38 零回归、5/5 晋升、+0.1832、0/48 anchor regressions 等按 KB-RSI07 折价，仅作"该设计声称有效"的一手断言记录。

## 1. 论文主张（一手锚定）

题目《Constitutional Multi-Order Recursive Self-Improvement: Anytime-Valid Statistical Gating and Sandboxed Meta-Optimization》，Geunbin Yu、Inho Choi，2026-12-07 提交（cs.AI/cs.LG）。核心问题：自改进 Agent 迭代改写自身 prompt/搜索策略/源码，但**缺乏不可变的统计与结构边界**时，多代自修改经由三条路径退化——"sequential multiple-testing inflation"（序贯多重检验膨胀）、"proxy reward hacking under fixed-length output truncation"（截断下的代理奖励黑客）、"silent capability regression"（静默能力回归）。

PESCO-RSI 的解法：把不可变 **SHA-256-pinned Ring 0 验证内核**与可变 **Order 1 任务策略 / Order 2 提议档案与多文件补丁合成器 / Order 3 遥测驱动元优化器**分离；晋升由单暴露 holdout 账本 + 对偶可预测 ONS betting martingale + SAFFRON 在线 FDR + 非对称 regression-to-rescue 界 + 七个 fail-closed kill-switch 共同治理。

> 边界声明：本探针**只检视升级治理的结构纪律**。PESCO 与本仓冻结内核命题相近，但本轮只借其"分层不可变 + 序贯统计门控 + fail-closed"的可证伪结构，不把论文的实验数字或"已证明安全"当作本仓能力证据。

## 2. 六维结构纪律（本轮采纳为候选探针骨架）

逐字锚点出自 ABS/METHOD/FULL_TEXT（见 prereg.json，20/20 命中；锚点 13/20 因原文 NBSP `Ring\xa00` 与 LaTeX 断行，按纪律改短精确子串 `reside in a read-only kernel` / `verification kernel from a three-order mutable Ring`，不放水）。

| 维度 | 论文一手依据（逐字短语） | 纪律内核 | 失败模式 |
|---|---|---|---|
| **IMMUTABLE_RING0** | "an immutable SHA-256-pinned verification kernel (Ring 0)" / "reside in a read-only kernel" / "verified by SHA-256 manifest checks prior to and after" | 判据/门控/notebook 驻留只读内核、SHA-256 manifest 前后校验、内核不可自改 | mutable_kernel / manifest_absent / judge_tampered |
| **ORDERED_MUTABILITY** | "mutable task policies (Order 1)" / "telemetry-driven meta-optimizers (Order 3)" / "verification kernel from a three-order mutable Ring" | 分层：不可变内核 + 可变高层，变更只在高层、低层不可重写 | flat_mutation / kernel_rewritten / order_collapse |
| **SINGLE_EXPOSURE_HOLDOUT** | "a single-exposure holdout ledger" | 候选晋升经单次暴露 holdout 账本，不重复窥探 | no_holdout / repeated_exposure / holdout_leak |
| **ONLINE_FDR_MARTINGALE** | "dual predictable Online Newton Step betting martingales" / "SAFFRON online FDR control" / "confidence sequences" | betting confidence sequence + SAFFRON 在线 FDR 联合门控，静态 fixed-sample 不可用 | fixed_sample / fdr_uncontrolled / unpredicable_bet |
| **NONREGRESSION_INVARIANTS** | "four structural non-regression invariants simultaneously" / "an asymmetric regression-to-rescue ratio" | 统计显著仅必要非充分，须同时满足结构非回归不变量（含非对称比率） | stat_only / regression_ignored / symmetric_ratio |
| **FAIL_CLOSED_SANDBOX** | "a fail-closed multi-file Python patch engine" / "preventing evaluator tampering" / "seven fail-closed kill-switches" | 多文件补丁隔离沙箱 + 防篡改 fail-closed + kill-switch 齐备 | open_patch / fail_open / evaluator_tampered |

## 3. 与主仓治理的同构点（为什么值得借鉴）

1. **不可变 Ring 0 ≈ 冻结五件套**：论文"SHA-256-pinned verification kernel"前后 manifest 校验；本仓 kernel/宪法/权威态/result/账本前 2400 行字节锁，改前必停。
2. **分层可变 ≈ 内核不联网 + 能力层放开**：论文 Ring 0 不可变、Order 1-3 可变；本仓 `OPERATING_AUTHORITY.md` 内核不联网红线 + 能力层域外取料/外部调用已放开，三条除外仍需裁定——同为"改动权限分层"。
3. **单暴露 holdout ≈ 一手取证 SHA 落盘 + prereg 前锁**：论文禁止重复窥探 holdout；本仓 prereg 编译前锁、证据链 append-only、严格去重。
4. **序贯 FDR 门控 ≈ 全量守卫复跑 + 负向自咬**：论文用 anytime-valid 门控防多重检验膨胀；本仓每次改动跑全量 pytest、负向反转注入逐类被抓，不放水判据。
5. **fail-closed + kill-switch ≈ 判据自咬 + 冻结面守卫**：论文 kill-switch 在异常时关闭晋升；本仓 QUICK `--quick` 秒级守卫冻结面字节与判定三值，任何漂移即红。

这组同构正是把 PESCO 判为 **genuine_gap 值得代码化** 的理由：它把本仓治理层遵循、但尚无独立体检探针的"RSI 升级治理"结构纪律，落成可反转注入的受控枚举。

## 4. 去重结论（BIA，避免重复造轮子）

- **已覆盖，弃用**：Onus(2612.21080) 已在 `research_onus_20261217/`（主题词命中 7 文件），配对评估/负对照已被 `winners_curse_probe`/`skill_admission_calibration`/`transfer_holdout` 覆盖；RVD(2612.12902) 的 verification plateau/one-use gate/retrospective verifier 全部命中本仓 `verifier_lag_honesty_gate.py`；RSI-overfit(2612.19209)、FalseLead(2612.23467) 前轮已入仓。这几篇正是 BIA 去重挡下的重复造轮子。
- **主题词全仓零命中**：PESCO 六个核心词 `SHA-256-pinned` / `Ring 0` / `kill-switch` / `anytime-valid` / `multiple-testing` / `single-exposure holdout` 均 0 命中；无研究目录。
- **近亲核验**：仓内 fail-closed 通用概念 14 探针、winners_curse 2 探针，但无一是"Ring 0 不可变 + Order 0-3 分层 + 序贯 FDR/betting + 非对称回归救援界 + fail-closed kill-switch"的 RSI 升级治理结构——非同构。
- **结论**：**genuine_gap**，编译候选探针 `svagent/pesco_rsi_governance_gate.py`（PESCO，sha8 b9e22ad1）。

## 5. 候选探针与边界

- 六维受控枚举，每维 ok + 3 失败模式，真 bool；字面串/整数/None/bool 伪装 → `PESCO.INVALID_INPUT`；六维短路首红；整体 flag `PESCO.RSI_GOVERNANCE_SCORED`，**不自封 GREEN**。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- 不进 verdict/门禁、不注册 `_LAZY`、不定义 `live_regression`（纯内存 `live_checks`）、不联网/不 spawn/不读 key/不写外部。
- selfcheck 35/35、live_checks 32/32、守卫测试 18/18；负向自咬逐类反转注入被抓。
- **不改冻结面/三值六字段，不自封 L3/L5，终裁权在用户。**

## 6. 一手索引

| 文件 | 说明 | SHA256 |
|---|---|---|
| abs.html | arxiv abs 原始 HTML | 3d0378ed… |
| full.html | arxiv HTML 全文原始字节 | b6464ecb… |
| ABS_2612.11856.txt | 摘要逐字 | 13405e73… |
| METHOD_2612.11856.txt | 方法章节逐字行 | 55799858… |
| FULL_TEXT.txt | 全文正文逐字 | a00cc63e… |
| prereg.json | 编译前锁（SHA fb581dd3…） | — |
