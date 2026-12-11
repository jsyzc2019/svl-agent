# AIG 精研借鉴报告 — Tencent/AI-Infra-Guard 规则治理机制

> 触发：用户「请精研并借鉴: https://github.com/Tencent/AI-Infra-Guard」
> 日期：2026-12-11　｜　取证分级：一手（GitHub contents API 原始字节 + git blob sha）

## 一、项目定位与一手取证

**A.I.G (AI-Infra-Guard)** 是腾讯朱雀实验室的全栈 AI 红队平台：

> A full-stack AI Red Teaming platform securing AI ecosystems via Agent Scan, Skills Scan, MCP scan, AI Infra scan and LLM jailbreak evaluation.

六大能力：Agent Scan / Skills Scan / MCP Scan / AI Infra Scan / LLM jailbreak evaluation / OpenClaw security checks；四类专业插件规则目录 `data/fingerprints/`、`data/vuln/`、`data/mcp/`、`data/eval/`，输出 JSON/SARIF。

| 一手源 | 抓取方式 | 指纹 |
|---|---|---|
| `README.md` | contents API base64 解码原始字节 | git blob `b1bc9a01` / SHA `6d36ad0f…` / 21831B |
| `docs/architecture_evolution.md` | 同上 | git blob `0623353e4` / SHA `22e2de11…` / 9863B |

> raw.githubusercontent 直连超时（curl exit 28），改用 GitHub contents API；API 直接返回 git blob sha 作一手权威指纹。token 仅内存，不打印不入仓。两文件落盘为不可变 snapshot 并逐字校验。

## 二、架构演进与真增量判定

架构文档描述三阶段演进：v0.1 单二进制基础设施扫描 → v2.6 双引擎（Infra + MCP 代码审计）→ v3.6.0+ 多模块红队平台（Go+Python 混合、可插拔引擎、多部署形态）。

其 **Key Design Decisions** 四条：

1. **Rule-first, LLM-augmented**：核心检测保持确定性（YAML fingerprint + vuln 规则），LLM 推理只叠加在复杂案例之上。
2. **Language split by concern**：Go 做高并发网络探测与 Web 平台，Python 做 LLM agent 循环与评估框架。
3. **Data as source of truth**：`All detection rules live in data/ as version-controlled YAML. No rules are embedded in compiled binaries. This enables out-of-band rule updates and CI validation.`
4. **Pluggable scan engines**：各扫描模块独立部署与版本化，经任务 API 连接。

**逐条去重**（工具 `grep -ril` 跨 `svagent/*.py tools/*.py knowledge_base_store.json *.md audit_*/*.json`）：

| A.I.G 决策 | 本仓现状 | 判定 |
|---|---|---|
| Rule-first, LLM-augmented | `evaluator_independence_honesty.deterministic_gate_unoverridable`、`monitor_calibration_probe.LLM_ONLY_MONITOR`、`verifier_audit` 客观真值优先、§4S393 轻量确定性 triage | **fully_covered → 剔除**（KB-STRUCT02 打折，按 §9h BIA 比对记 fully_covered_existing，不落重复探针） |
| Data as source of truth（判据外置） | 全 0 真空；`规则外置`3 命中均 agent 能力边界语境、`规则文件`6 命中均 PXE trust boundary | **真增量 → G1** |
| out-of-band 更新 + CI validation | `out-of-band`/`CI validation`/`规则不嵌入` 全 0 | **真增量 → G2** |
| 部署边界诚实（无认证→不部署公网） | `部署边界`/`public network`/`不适用场景` 全 0 | **真增量 → G3** |
| Language split / Pluggable engines | 工程实现层，非判据 | 范畴外，不代码化 |

另核验：`redteam` 30 命中均 `redteam_robustness_honesty`（ASR≠防御增益），`jailbreak/提示注入/越狱` 9–12 命中均 `memory_scope`/`style_wrapper_judge`，`source of truth` 15 命中均记忆/KB 语境——全非同构。

## 三、候选探针 AIG（svagent/aig_rule_governance_gate.py）

按 prereg（编译前锁定 sources SHA + 判据/枚举/反例/边界）实现，受控枚举 + 真 bool + 六字段恒等 + 短路返回：

| 维度 | 判据 | 反例码 |
|---|---|---|
| **G1 判据数据外置** | 判据 source=data_yaml、版本受控、可独立审计、来源声明 | `G1_RULE_EMBEDDED_IN_ENGINE` / `G1_RULE_NOT_VERSIONED` / `G1_RULE_NOT_AUDITABLE` / `G1_RULE_SOURCE_UNDECLARED` |
| **G2 带外更新** | 改判据不需重编译、独立 CI 验证关卡、更新留痕 | `G2_RULE_CHANGE_REQUIRES_RECOMPILE` / `G2_NO_VALIDATION_GATE` / `G2_VALIDATION_NOT_INDEPENDENT` / `G2_UPDATE_UNTRACKED` |
| **G3 边界诚实** | 明示能力边界、不夸大、明示不适用场景、声明与事实一致 | `G3_BOUNDARY_UNDECLARED` / `G3_CAPABILITY_OVERSTATED` / `G3_INAPPLICABLE_SCENARIO_CLAIMED` / `G3_BOUNDARY_CONTRADICTED` |

- selfcheck **28 shots 全绿**（3 正例 + 15 反例必红 + 5 入参守卫 + audit 聚合/短路/空值 + 六字段）；live 3 shots 全绿。
- 六字段恒定：`verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- 守卫测试 `tests/test_aig_rule_governance_gate_20261211.py` **34 项全绿**（含取证 SHA/git blob/逐字锚点/prereg SHA/剔除维度记录/冻结面/_LAZY/只读无网络）。

## 四、诚实边界（不可破）

- **§9c 候选≠落盘**：不进 verdict / 门禁 / 判据，不翻三值六字段，不自封 GREEN，不注册 `_LAZY`，不联网，不 spawn；**终裁权在用户**。
- **KB-R07 自洽≠有效**：selfcheck 全绿只证守卫在场，≠本仓真有此规则治理在跑。
- **不替 A.I.G 背书**：A.I.G 自承无认证机制、不应部署公网；本探针照实引用其边界声明，只借治理形态不借安全结论。
- **判据离散化如实标注**：三维判据基于架构文档 Key Design Decisions 的解释性离散编译，未审计 A.I.G 实际规则加载代码实现。
- **去重不掩盖**：rule-first 维度被既有覆盖属实记录，不因本轮借鉴而重造或声称覆盖。

## 五、交付物

- `svagent/aig_rule_governance_gate.py` — 候选探针（SHA `62f307cb…`）
- `tests/test_aig_rule_governance_gate_20261211.py` — 34 项守卫测试
- `audit_aig_20261211/` — sources / prereg / result（顶层 verdict=`CODE_INTEGRATED_CANDIDATE`）/ 两一手 snapshot
- `SAFARI_AIG_20261211.md` — 本报告
