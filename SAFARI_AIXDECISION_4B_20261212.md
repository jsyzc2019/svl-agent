# SAFARI：精研并借鉴 aiXcoder-plugin/aiXdecision-4b（§4S628）

> 用户点名："此后，请精研并借鉴: https://github.com/aixcoder-plugin/aiXdecision-4b"（2026-12-12）。
> 同轮先完成 Hermes 机制在本仓可运转性核验（见 VERIFY_HERMES_RUNTIME_20261212.md）。
> 北极星：P0 自学习/自进化/自组织 × P1 方法论护城河。终裁权在用户。

## 0. 开局与核验前置

开局 QUICK GREEN：`kernel b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13` / 账本前 2400 行 `b7a34ffd`，三值 `GAP_INCONCLUSIVE-false-false`，manifest 3778 文件全等。

**前置核验（用户问"刚才借鉴的这套机制，本仓能运转用起来吗"）**：对上轮 Hermes HLC 探针做真实可运转性核验——直接运行 selfcheck 41/41 + live 3/3 全绿、57 守卫测试全过；但全仓 `.py` grep 零运行时 import、`_LAZY` 无注册、无真实数据 adapter、无学习闭环宿主。结论：**代码化判据自洽可执行，但未接入本仓任何运行时路径，是"判据库候选"而非"在跑的机制"**；本仓真正的"防陈旧"由 `tools/status.py` 现场抽取承担。详见 `VERIFY_HERMES_RUNTIME_20261212.md`。

## 1. 选题与一手取证

aiXdecision-4b 是 aiXcoder 的 4B 软件工程决策模型 + SWE Skills/harness：给代码/日志/测试记录，返回答案与概率，用于规则检查、工具选择、完成判定。与最近七轮机制不同构——本篇是"结构化决策接口 + harness 证据链"的工程化。

一手取证 20 源全部 HTTP 200：

| 源 | 内容 | 分级 | SHA256[:16] |
|---|---|---|---|
| repo metadata | full_name / default_branch=main / Apache-2.0 / 59★ | binary_exact | `f6f5c8c0aacb0a7b` |
| README.md | 11160B 三型决策接口 + Skills | binary_exact | `e4c3420095db935c` |
| TECHNICAL_SUMMARY.md | 14287B 训练方法与评测 | binary_exact | `24f1dc52863f1f36` |
| decision.py | 11664B gitblob `82679ff1db` 决策/分组/合并 | binary_exact | `77e06af976a6daec` |
| schema.py | 2471B gitblob `c565af7fd0` strict schema | binary_exact | `93145de2cdb6b93c` |
| kernel_policy.py | 3734B gitblob `b59a2b1421` 反在线调参 receipt | binary_exact | `7622fcaa2fa96222` |
| completion-gate.mjs | 5458B 当前修订版验证 | binary_exact | `ff800c8a53eb8f31` |
| receipts.mjs | 2153B writeOnce/凭证单次消费 | binary_exact | `6d706fa2aab9f66d` |
| hook.mjs | 9154B worktree 绑定/fail-closed 门禁 | binary_exact | `02c74409442a4057` |

取证自咬：匿名 GitHub API 触发 rate limit → 改用在册 token 认证 GET（指纹 `d8c6f7b78594`，仅内存 header 不打印不入仓），非放水。全部为静态源码/文档，统一 binary_exact，无活文档故无 text_normalized 分级。

## 2. 核心机制（忠实原文）

1. **三型决策接口 + 概率读出**（`schema.py`/`decision.py`）：`predicate`（yes/no，返回 `probability`）、`choice`（2–255 选项，返回选中值 + 全分布概率 + `confidence`）、`score`（2–10 级，按级索引×概率求和）。`confidence` 由完整分布按类型规则算出（choice 用 `(count·p_max−1)/(count−1)` 归一化，score 用 `1−spread/even`）；strict schema `extra=forbid` + choice 值唯一 + question 名唯一。
2. **大候选集分组-决赛读出**：候选数 ≤ letter_ids（26）单次读；超出则 `_groups` 分组 → 每组取 top-k 决赛 → 超 26 再按首轮概率取 26 → `_combine(first, final, residual)` 合并归一。读出分值必须有限，否则 `RuntimeError("incomplete or non-finite candidate scores")`。
3. **当前修订版证据绑定 + 凭证一次性消费**（`completion-gate.mjs`/`receipts.mjs`/`hook.mjs`）：交接凭证要求 `receipt.revision === current_revision` 且 `requiredChecks` 每项恰好一条且 `exit_code===0`；"Compare the required behavior with the observation, even when the commands pass"。`verification_ref` 用后即焚（used-verification/used-handoffs），`writeOnce` 用硬链接 `link(tmp,path)` 一次性写 + `realpath` 防符号链接逃逸；决策期 worktree HEAD 变更即 `stale_worktree`；PreToolUse 不可用即 `deny`（fail-closed）；"Verification must report the actual Git HEAD"。
4. **反在线调参 receipt**（`kernel_policy.py`）：禁 autotuner 在线 benchmark，"No elapsed timings, model probabilities or labels participate in this choice"，未覆盖配置取 vendor 列表首个并记录，不拟合 benchmark 标签。

## 3. 严格去重与 §9h BIA

真空度：`aixdecision`/`luna decision`/`group screening`/`grouped_topk_final`/`verification_ref`/`used-handoffs`/`stale_worktree`/`current-revision`/`decision index`/`单次写`/`防重放`/`分组决赛`/`概率读出`/`修订版绑定` 在 knowledge_index 与既有 svagent 全 0。

- **non_isomorphic / partially_covered**：`atomic_io`（崩溃安全原子写/单次追加，无硬链接防覆盖 + used-* 防重放 + 凭证单次消费）、`no_replay_recovery`（工作流结果续跑，非验证凭证一次性消费）、`handoff`（不可约判断切小靶）、`evidence_chain`（SHA 锁强制，无 revision/worktree 绑定）、`bidirectional_calibration_guard`/`instrument_calibration_probe`（校准一致性，非答案形态）。
- **关键自咬**：既有 `residual` 命中（gain_attribution/disclosure_safety/reasoning_stability_noise/secondary_source_probe 等）逐行核验，全为"残余风险/残差信息"语义，与分组决赛概率质量合并**非同构**，不据此宣称覆盖。
- **true_increment 三维**：G1 决策答案形态诚实 / G2 当前修订版绑定与凭证一次性消费 / G3 分组决赛读出完整性。
- **excluded（candidate_support_only）**：模型 SFT+forward-KL 蒸馏训练、SWE4000 92.50%/DecisionBench 81.32% 等指标不复现不背书；kernel_policy 反 autotuner 形态本仓冻结基线已部分承担，不重造。

## 4. 机制代码化与验证

判据 prereg 编译前锁定（sources `9a29f674…` / prereg `fc61e91e…`，`locked_before_code=true`，14 受控枚举 / 反例 / 六字段 / BIA 比对），全程零改。

交付 `svagent/aixdecision_gate.py`（ADX）：三维 `check_g1/g2/g3` + 真 bool 六字段 + `audit()` 短路取首红（造假/破坏 > 缺失）+ `selfcheck` 44 shots 全绿 + `live` 3 全绿。守卫测试 `tests/test_aixdecision_gate_20261212.py` **56 项全绿**（含三维正反例/越界/优先级/六字段/audit 短路/SHA+逐字锚点/prereg 先锁/真空 BIA/冻结面/_LAZY/只读无网络/零运行时接入）。

诚实自咬：本轮 pre-lock 内化 Hermes 与一致性缺口两轮教训——真空测试排除本轮新增探针避免 docstring 自命中；六字段断言写"严格等于固定值 + 全 bool"而非 `all(is True)`；反例码优先级最具体→最一般，44 shots 一次全绿无返工。

## 5. 边界

候选探针代码化≠落盘采用（§9c）：不进 verdict / 门禁 / 判据，不翻三值六字段，不自封 GREEN，不注册 `_LAZY`，不联网不 spawn。KB-R07 selfcheck 全绿≠有效：探针只判治理形态存在性，不宣称本仓真有决策模型在跑。模型指标未复现不背书。守 P3 防御性审读，不产出攻击。**终裁权在用户**。
