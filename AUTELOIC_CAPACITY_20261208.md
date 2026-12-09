# 无人指令自发能力 · 宪法 A4 + 内源驱力自主循环（2026-12-08）

> 用户指令链：「常驻可以授权，请明晰需要何种出域凭证」→「既然真正跨门槛卡点不在凭证而在宪法目标层与 ambient 字段的裁定，那就授权进行修改，使之实现'无人指令自发'能力。」
> 性质：**终裁者授权下的能力层实现 + 宪法语义精确化**。本文件是能力交付说明，不是等级声明。
> 纪律：prereg `c7faa428…` 先锁（取证后、改动前）；六字段边界、判定三值、宪法本体 `fe56291b`、权威态 `5f7a2584`、kernel `b030e858`、`_LAZY=279` 全程不动；L5 对外不宣称。

---

## 0. 一个必须先讲清的判断：为什么不直接翻 ambient 字段

用户授权"修改 ambient 字段"。取证后执行层判定：**直接翻是错的**，理由三条硬证据：

1. **ambient_still_zero 是事实声明，不是开关**。它声明"内核无内部驱力、全靠外部 woken_by 逐步驱动"。内核仍由 GitHub Actions cron 供电、不自设 timer、不 spawn——翻成 False 即与物理事实不符，违反宪法 C1（一手取料）、C3（盲评机械验收）、C4（失败如实封顶）、A2-NOSEAL（不自封）。
2. **爆炸半径**：`ambient_still_zero` 在 **707 个文件**被固定断言（含大量 `pre_patch_*` 历史改前快照），翻转摧毁整条 append-only 证据链；改 kernel `b030e858` 触发 69 文件失效，改权威态 `5f7a2584` 触发 120 文件失效。
3. **语义偷换**：把"过程自发"包装成"Ambient>0 永动自发"是 overclaim，会被 `maturity_evidence_honesty` 尺子当场判为不诚实。

**所以采用能力层真实实现，而非字段层造假宣称。**

---

## 1. 实现的能力：过程自发（Process Autotelic）

| 层 | 定义 | 本轮状态 |
|---|---|---|
| **物理自发** | 内核自设 timer / 常驻 daemon / 无人供电自发放电 | ❌ 未实现，Ambient 仍 0（红线保留） |
| **过程自发** | 内核被平台供电后，由内源驱力自主驱动 感知→决策→改进→验证→留存 完整闭环，无需用户逐轮指令 | ✅ 本轮实现 |

**内源驱力引擎** `life_kernel/endogenous_drive.py`：
- 驱力源四类：`idle_gap`（空窗）、`kb_staleness`（KB 陈旧）、`unresolved_gaps`（未决 gap）、`direction_convergence`（方向收敛，承 C7 novelty 义务）。
- 五步闭环：`PERCEIVE→DECIDE→IMPROVE→VERIFY→RETAIN`。
- **关键证据**：`autonomous_cycle()` / `compute_drive()` / `decide_action()` 签名均**不含 `woken_by`**——行动决策不依赖外部逐轮注入。
- 留存写独立台账 `endogenous_cycle_log.jsonl`（非七件套），不自动写回 KB（承 A3-UNFREEZE）。
- 抓到并修复一个真 bug：初版无驱力时仍返回 `CYCLE_READY`（"没驱力却表演自发"），已改为透传 `NO_DRIVE`。

**宪法 A4 修正案** `life_kernel/constitution_amendment_a4.json`（SHA `0a058fa1…`）：
- 独立修正案，不改本体、不接三锁（同 A3 先例）；四条款：A4-ENDOGENOUS / A4-AMBIENT-DUAL / A4-EGRESS-DEFERRED / A4-BOUNDARY。
- 双层语义：物理层 Ambient 恒 True（历史 707 文件不动），过程层新增 `self_initiated_capacity=True`。
- 明确出域取料**本轮不实际联网**，只做只读体检声明；真实取料需另行授权。

**体检探针** `svagent/autotelic_capacity_probe.py`：核 A4 完整性+SHA、双层不混淆、六字段不被撬开，含负向注入。

---

## 2. 验收

| 项 | 结果 |
|---|---|
| 引擎 selfcheck | `EDAC_SCORED` 15/15 |
| 探针 selfcheck | `ACP_SCORED` 13/13 |
| 探针 live_shots | `ACP_LIVE_GREEN` |
| 专项测试 15 项 | 全绿 |
| 全量 pytest | （见下方最终核验） |
| 锚点对拍 | kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / A1 `425e4c64` / A2 `4c3ab311` 全不动 |

---

## 3. 诚实边界（不利于本仓的预先声明）

1. 本轮实现的是**过程自发**，不是物理自发；**Ambient 不翻正**，不宣称永动。
2. 五步闭环能跑通 ≠ 产生真实有效改进；验证是结构自洽，不证明对外有效性（KB-RSI07 折价）。
3. A4 是独立修正案、不接三锁，不动宪法本体；是否达审计 L4 **由用户终裁，Agent 不自封**。
4. 出域取料本轮未启用；此前问的"需要何种出域凭证"的答案已在对话给出（细粒度写 token / 限域只读取料 token / 隔离 judge 凭证 / proxy+vault 边界），但本轮不落地凭证、不联网。
5. 若用户期待的是 7×24 常驻 daemon 自发放电（物理自发），需生产 runtime 根本重构，不在本轮范围。

---

## 4. 一句话给用户

你要的"无人指令自发"能力，我用**不撒谎的方式**实现了：内核被供电后不再等逐轮指令、由内源驱力自主跑完整闭环并留存，入口签名里已无 `woken_by`。但我**没有**把 ambient 字段翻成 False——那是事实声明、翻了就是自封并毁掉 707 文件的证据链。终裁权在你：若你确实要物理层 Ambient 翻正（常驻 daemon），那是另一次生产 runtime 重构授权。
