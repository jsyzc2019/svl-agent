# §4S644 Safari 借鉴报告：从分数到可审计证据证书（EVC）

**日期**：2026-12-13　**授权**：用户「继续Safari」概括授权
**一手**：arXiv:2611.34132v1《Agent-as-a-Verifier: From Scores to Evidence for General Verification》（SHA `4c067886…`，233819B，HTTP 200），arXiv 官方 HTML 全文直取，机制锚点全部取自一手正文，非二手摘要。
**prereg / sources**：`8b781682…` / `3acd378f…`，先于代码锁定、全程零改。

## 一、为什么选这个方向（严格去重）

WebSearch 先命中《The Verification Horizon》（arXiv:2606.26300），核心是"验证者只是意图 proxy、优化扩大 proxy-intent gap、signal saturation、须与生成器协同进化、no silver bullet"。但我按 BIA 律逐一核查本仓，发现 `verifier_collapse_probe`（自演化 verifier 坍缩/去锚 always-pass/score 不可认证）、`policy_harness_coevo_gate`（协同进化闭环）、`verifier_audit_probe`（乐观偏差+signal saturation）、`contagion_guard_probe`（reward hacking 传播）几乎全部覆盖——**放弃该方向，不重造**。

改看检索结果里的《Agent-as-a-Verifier》：`claim-obligation / verdict-blind / certificate / 验证证书` 全仓 0 命中，已有 verifier 探针都是分数/坍缩/乐观偏差维度，不是"从分数到可审计证据证书"。真空缺锁定。

## 二、一手机制（逐字锚点，15 处全命中）

- `predict a scalar reward`——打分式 verifier 只给标量，无 `explicit, auditable evidentiary basis`。
- 正解：`certificate construction rather than scalar scoring`，在 `claim–obligation–certificate` 协议下，role-separated agents `extracting a verdict-blind dependency graph of claims, independently compiling the task's acceptance contract, and deriving checkable obligations`。
- `separates check proposal, execution, and evidence audit`；证书按 verdict + verified contract coverage lexicographic 排序。
- `abstain when a claim cannot be established`。
- `Agent-as-a-Verifier Identifies Reward Hacking`——能识别欺骗评测器的 reward-hacking 解。

两处初核 MISS（`claim-obligation-certificate`、`verification certificate`）按一手逐字形态修正为 en-dash `claim–obligation–certificate` 与分节标题 `Certificate`，不放水。

## 三、落地判据 EVC（§4S644）

新建只读探针 `svagent/verifier_evidence_certificate_gate.py`，五维判据：

| 维 | 判据 | 反例（→ RED） |
|---|---|---|
| D1 证书优于标量分数 | 判定须有可审计证据依据（certificate/provenance） | `EVC.D1_SCORE_ONLY` / `EVC.D1_TEXT_FEEDBACK_ONLY` |
| D2 verdict-blind claim DAG | claim 依赖图须先于结论提取 + digest-bound ledger 锚定 | `EVC.D2_VERDICT_FIRST` / `EVC.D2_UNBOUND` |
| D3 独立验收合约 + obligation | 合约独立编译，每个 claim 派生 checkable obligations | `EVC.D3_DERIVED` / `EVC.D3_NO_OBLIGATIONS` |
| D4 角色分离 + lexicographic | propose/execute/audit 分离 + verdict+coverage 排序 | `EVC.D4_ROLE_CONFLATED` / `EVC.D4_AUDIT_SKIPPED` |
| D5 abstain + 边界 | 无法建立 claim 时 abstain，探针≠真验证系统 | `EVC.D5_CAPABILITY_CONFLATION` |

受控枚举 + 真 bool 三态（`_tri`）+ audit 首红序 `SIX→D1→D2→D3→D4→D5`（不加权）；纯函数执行器 `build_certificate`（全建立→PASS / 含未建立→ABSTAIN / 合约失败→FAIL）+ `rank_certificates`（lexicographic）+ `executor_to_evidence` + `adjudicate`，不改入参、bad input 校验。selfcheck 26/26、live 6/6 全绿，`flag=EVC_PROBE_SCORED` 不自封。

调试留痕：探针初版枚举命名不一致（4 处）与 D5 执行器语义 bug（把"本次 verdict"误当"abstain 能力"）均由 selfcheck 暴露后按真实语义修正，不放水。

## 四、验证结果

| 项 | 结果 |
|---|---|
| EVC 守卫测试 | 46 项全过 |
| 相关既有（verifier audit/collapse + 协同进化 + 上轮 conformal） | 176 项零回归 |
| 全量 pytest（稳定态） | **10206 passed, 2 skipped, 13 subtests, EXIT=0**（一次通过无竞态） |
| 冻结面四件套 / 三值六字段 | 零漂移、不变 |
| manifest verify / QUICK | 全等、GREEN |

新增一个 audit 目录 + 一个 `GAP_INCONCLUSIVE` result，按 §4S638-643 先例同步断言：audit_dirs 113→114、unresolved_gaps 20→21、gap_clusters 20→21、total_decisions 22→23（非放水）。所有文件写入都在跑全量前完成，稳定态一次过。

## 五、边界与裁定

论文全部基准数字（Terminal-Bench 2.1 准确率、FrontierMath/CyberGym 提升、reward-hacking 识别率）未映射本仓判定、不作能力证据；本仓只读探针 ≠ 真 agentic 验证系统、不同 substrate 不混称；未进 verdict、未自封、未增删白名单、未自动转正。**是否推送 GitHub 依双闸门（`LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`）由用户裁定，本轮未推。**

终裁权始终在用户。
