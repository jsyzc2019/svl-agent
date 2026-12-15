# Relic 精研报告：从多智能体协作到持久组织能力

> 自主 Safari R7 · 2026-12-14 · 一手取证 + BIA 严格去重 + 候选探针 PEB 代码化
> 论文 arXiv:2609.32965 · 仓库 Hongyi-Du/Relic + Hongyi-Du/Relic-Agent

## 1. 取证方法与证据链

- **三源 + 四文档交叉取证**：论文摘要页（arXiv:2609.32965v2，83 页 preprint）、`Relic` 主仓 README、`Relic-Agent` 仓 README，外加四份关键文档 `protocol_lifecycle` / `governance` / `environment_porting` / `release_scope`。
- GitHub blob 页是 SSR，正文从 `article` 容器提取；原始 HTML 与提取文本均落盘 `research_relic_20261214/downloads/`，14 份源 SHA 落 `sources.json`。
- **prereg 先于代码锁定**：SHA `30916243c5f7…`，24/24 逐字锚点在各自正文连续命中（长锚点因 DOM 文本节点换行改用原始连续短片段）。
- 所有 benchmark 数字（14.06%→19.76%、25.4/34.6/41.2%、371/469、+5.71pp）系 **self-reported**，按 KB-RSI07 折价，只作结构锚点，不作能力证据；无 live-model 复现、无历史 trace 捆绑。

## 2. Relic 的核心命题

> "A conversation can resolve the episode, but when the participants change, what makes the lesson continue to govern the team?"

一句话回答：**把反复出现的协作失败，变成组织拥有的、可执行的协议（organization-owned, executable protocols）**。成员对可见工作做 reflection → propose rules → govern their adoption；被采纳的协议把 **triggers / responsibilities / required evidence / execution consequences** 绑定到 runtime，同时保持可修订、可退役。

这正好切中本仓长期关注的问题——`AGENTS.md` / `OPERATING_AUTHORITY.md` / append-only 账本 / 探针治理——如何让"教训"在成员更替后继续约束团队，而不是消散在一次对话里。Relic 给出的形态是：**协议不是文本，是绑定到执行时的 gate**。

### 2.1 协议生命周期（`protocol_lifecycle.md`）

```
event/episode → reflection/wish → proposal → review & governance
  → adoption → active use → violation/enforcement evidence
  → amendment or retirement
```

- 被采纳协议是显式对象：scope / trigger / responsible roles / rule-enforcement / success criteria / sunset-review policy。
- **执行证据绑定到被治理对象/状态转换，不从散文推断**（"Enforcement evidence is tied to the governed object/state transition rather than inferred from prose alone"）。
- 修订保留谱系（revisions preserve lineage），协议可按生命周期策略退役。
- **时序序列是描述性证据，本身不是因果估计**（"A temporal sequence such as proposal → adoption → enforcement is descriptive evidence, not by itself a causal estimate"）——这是 Relic 自己的"自洽≠有效"。
- **禁止从聚合结果或 count-only sidecar 编造生命周期案例**（"Do not manufacture lifecycle examples from aggregate results or count-only sidecars"）。

### 2.2 治理精确性（`governance.md`）

- 可执行 gate 支持 org / shared tasks / `task:<id>` 三类 scope；不支持的 trigger/scope/enforcement/selector **加载时拒绝，而非静默扩大到全组织**（"rejected on load rather than silently widened to the whole organization"）。
- `enforcement_action: block` 拒绝缺失的 artifact/evidence/review；`notify` 只记录违规不阻断。
- **散文 checklist 不是可执行谓词**（"that prose is not an executable predicate"）。
- **法定人数精确**（"Quorum is exact … a shorter pool cannot lower that requirement"）；批准不绕过 review delay；冲突值在加载时拒绝。
- 协议包（protocols.json / YAML）可跨 run 导出复用；来源标记为 initial / loaded / emergent。

### 2.3 环境移植（`environment_porting.md`）

换环境必须重审三契约：SDL action policy / protocol–action bindings / episode detection + reflection scheduling。**换 provider、成员、工具不算完成移植**。
- **blocking 须在副作用前，且不可经组合动作绕过**（"A blocking protocol must check before the environment applies the side effect"）。
- **注册插件不产生领域策略**（"Registering a plugin does not create a domain-specific policy"），未映射动作可能拿通用代价或零收益而不报覆盖错误。
- **成功工具调用≠任务成功**（"a successful tool call alone is not task success"）；**确定性夹具验证接线，不验证真实性能**（"Deterministic fixtures validate wiring, not live-model performance"）。
- **向 `world.events` 追加任意事件不充分**，必须真正转发给 detector——与"SEEK 是需求声明、非内核自摄食"同构。

### 2.4 复现工程纪律（主仓 README + release_scope）

- B0–B3 四臂：B2 与 B3 共享结构化团队，唯一差是 B3 加上可执行协议生命周期 → 变量隔离的对照设计。
- 凭据留在本地 `.env`，**不写公开 traces/plans/manifests**；`--dry-run` 无 provider 调用；frozen benchmark；`--strict-reproducibility` 要 digest-pinned 镜像。
- 本地聚合**不重算不替换** paper 结果快照；failed/degraded 案例保持 labeled。
- **扩展分支不得维护核心行为的发散副本**（"Extension refs must not maintain a divergent copy of core behavior"）；通用修复先入 main。
- 仓库**不从聚合结果或 count-only sidecar 重建历史案例**。

## 3. BIA 严格去重（H1–H6）

| 假设 | Relic 机制 | 本仓对照 | 判定 |
|---|---|---|---|
| H1 | 协议四要素绑定 runtime + 文本不执行 + 副作用前阻断 | `block_stop_review_gate` 只判阻断后响应闭环；`implementation_authority_probe` 只判多表示谁权威；`aig_rule_governance` 判规则外置 | **真缺项（H1×H6）** |
| H2 | 生命周期 lineage / 修订保留谱系 / 退役 / 跨 run 复用 | `lineage_guard` / `append_only_integrity` / `assumption_lineage_gate` / `session_continuity` | fully_covered，不重造 |
| H3 | 散文非谓词 / 拒绝而非静默扩面 / Quorum 精确 / 冲突拒绝 | `implementation_authority_probe`（冲突倒向）/ `hook_dispatch`（默认惰性、typo 不翻转 enforce）/ 冻结面字节锁 | fully_covered/结构同构，不落码 |
| H4 | 描述性证据≠因果估计 / 成功调用≠任务成功 / 夹具≠真实性能 | KB-R07 自洽≠有效 / `selfcheck_green_not_valid` / `verifier_groundtruth` | fully_covered，不重造 |
| H5 | B0–B3 变量隔离对照 / 文本 vs 可执行绑定 transfer | `equal_budget_band` / `mechanism_increment_isolation` / `gain_attribution` | fully_covered，不重造 |
| H6 | 移植三契约复验 / 注册插件≠领域策略 / 扩展不发散 | `frozen baseline` / `single_source` / `proxy_bound`；但"协议绑定移植复验"无对应 | **真缺项（H1×H6）** |

**唯一真空白**：从"协议声明"到"可执行绑定"的完整性——四要素是否都绑定到 gate、执行证据是否绑定状态转换而非散文、散文 checklist 是否冒充可执行谓词、blocking 是否在副作用前且不可经组合动作绕过、移植时已加载协议是否按新语义复验。本仓无同构探针。

## 4. 交付物

- **候选只读探针** `svagent/protocol_executability_binding.py`（PEB，五判据）：
  - C1 四要素绑定完备性（trigger / responsible roles / required evidence / execution consequence）
  - C2 执行证据绑定状态转换（非散文推断）
  - C3 散文 checklist 不冒充可执行谓词
  - C4 blocking 在副作用前且不可经组合动作绕过
  - C5 移植时协议包按新动作/证据语义复验
- **守卫测试** `tests/test_protocol_executability_binding_20261214.py`：42 项；selfcheck 28/28、live 5/5。
- **本报告** `SAFARI_RELIC_DEEP_READ_20261214.md`；证据 `research_relic_20261214/`。

## 5. 边界与验收

- 候选探针代码化≠采用（§9c）：只读、受控枚举 + 真 bool、六字段固定、不注册 `_LAZY`、无 `live_regression`、不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不联网不 spawn、不涉凭据。
- 全部 benchmark 数字 self-reported 折价；无 live-model 复现；终裁权在用户。
- 冻结面 `b030e858` / 账本前 2400 行 `b7a34ffd` 零漂移；三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 未动。
- 全量回归 **10904 passed / 2 skipped / 13 subtests passed，38 failed**。38 个失败全部是 `*_selfcheck_conservation` / blindspot 守恒类，根因与既有工程债 §4S661b 同源：`boundary_attestation` 全仓冷扫描 10.72s 超过 `run_mechanism_selfcheck` 的 10s 硬超时——**与本轮 PEB 正交**（PEB 不进 selfcheck、total 仍 100、PEB_hit 空）。预热缓存后 selfcheck 恢复 GREEN（100/94、零边界违规），功能无回归。按 §4S661b 已裁定结论不放宽阈值、不重复已回退的性能优化尝试，如实记录为受既有工程债影响未全绿。
