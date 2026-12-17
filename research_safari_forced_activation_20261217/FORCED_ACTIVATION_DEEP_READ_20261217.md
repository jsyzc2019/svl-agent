# 名义强制 vs 实际生效：冻结白名单强制入选的前置条件核验（自审式 Safari · §4S709）

> 一手源为本仓自身源码 + 台账（自审，非外部文献）。触发：用户转述隔壁沙箱夜间巩固 roster 反馈后，
> 本轮先做二手断言的一手核验，从中发现一个未被任何探针覆盖的结构性观察，遂立项自主 Safari。
> prereg `36c72650…` / gate `03be4ae2…` 锁于编译前（时间戳 06:57:00 ≤ 编译时刻）；锚点 12/12 逐字命中。

## 1. 触发链：从二手反馈到一手发现

隔壁沙箱反馈称：`policy=IMPORTANCE_WEIGHTED`、候选 12 / 入选 12、`quota_conserved=True`；
`forced_in_roster=[]`，冻结白名单成员 `heterogeneous_compute_gate`（源码 `frozenset`、无 add/discard）
"未进 top-12 候选；成员资格未被代码增删、资格未变，仅未入真跑名单，非删除"。

本轮一手核验（Grep/Read，全部 449 探针 + 本仓源码 + 台账）确认反馈的机制断言属实：
- `FORCED_REPLAY_WHITELIST = frozenset({"heterogeneous_compute_gate"})`（A1），全部引用为 `in` 判断或 `sorted()` 输出，零 `.add(`/`.discard(`；
- 分数映射自洽：STARVING 11d → `40+min(11×6,30)=70`（A 维度），CLEAN_GREEN → `40+30−12=58` 垫底；
- `quota_conserved` 由 `ordered[:max_replay]` 保证恒 ≤12；冷启动种子 + `degraded_signal=explicit` 源码齐备。

但核验中发现一个**反馈本身没点破、本仓审计也没覆盖**的结构性问题（下一节）。

## 2. 结构性观察：名义强制已生效 ≠ 实际强制生效

把四个一手事实串起来：

| 环节 | 一手证据 | 逐字锚点 |
|---|---|---|
| ① 名义规则存在且冻结 | `FORCED_REPLAY_WHITELIST = frozenset({...})`；`forced = mod in ...  # 只读成员判断，无 add/discard` | A1 / A2 |
| ② 强制入选逻辑有前置 | `forced_items = sorted((x for x in scored if x["whitelist_forced"]), ...)`；`forced_in = [...]` | A3 / A5 |
| ③ 前置来自台账候选池 | `candidates[mod] = {"module": mod, "replay_outcome": oc}`，候选池由历史 `roster_decision.modules` 重建 | A8 / A9 |
| ④ 审计只看静态证据 | `has_frozen_wl = _file_has(..., "frozenset")`；`d1 = {..., "ruling_frozen": has_frozen_wl and not has_wl_mutate}` | A10 / A11 |

**断连点**：② 的强制逻辑只对"出现在候选池 `scored` 里的"白名单成员生效（A6 明文："白名单成员若出现在 candidates 中，恒排最前且占名额"）。
而现场台账核验：`heterogeneous_compute_gate` 出现 **0 次**、带 `roster_decision` 的记录中候选池模块数 **0**
→ ③ 的前置条件从未满足 → ② 的强制逻辑从未被触发 → `forced_in_roster=[]`。
但 ④ 的审计 `dynamic_replay_roster_gate.live()` 只凭"源码 frozenset 存在且无增删"就得出 `ruling_frozen=True`、
`mutation="ORDER_ONLY"`，**从未核验被强制对象是否真的进入候选池、是否真的出现在强制输出里**。

即：审计把"规则在代码层存在且未变（名义）"当成"规则在运行路径上真的生效（实际）"，漏掉了前置条件这一环。
这与 §4S707 的 SDDC 探针精神相近但**不同构**——SDDC 判的是 agent 工作流指令的"prompt 自决 vs harness 强制执行"，
且自明"不证明任何系统真强制"；本观察判的是"白名单强制入选的运行时前置与对象真入选"。

## 3. 可借鉴判据（只借结构诚实语义，不背书任何真实系统状态）

- **D1 名义 vs 实际分离（nominal_vs_effective）**：声称"X 被强制保留/入选"时，须把
  "强制规则在代码层存在且未变"与"该规则在运行路径上真的触发、对象真的入选"分开核验，二者不可互推。
  元层精神同构的 `evaluator_independence_honesty`（自承"全 yes≠真独立"）、
  `gwt_selective_access_gate`（"可读≠被选中，须反事实干预改变输出"）已覆盖抽象语义，本轮不重造，由 D2 承载实质。
- **D2 强制前置核验（force_precondition_verified，genuine_gap，编译）**：强制逻辑若依赖前置
  （对象须先入候选池/输入集），审计须核验前置满足、且对象真出现在强制输出里，而非仅看规则定义存在。
  全仓 BIA：最贴近的 `dynamic_replay_roster_gate.live` 只判常量冻结（正是失效点）；
  `dynamic_roster_ablation_gate` 白名单由 `_synthetic_candidates` 人为注入、不判真实候选池；
  `sleep_consolidation_gate.live_sweep` 虽有 `forced_whitelist`/`whitelist_replayed` 名义/实际两字段，
  但 `live()` shots 从不核验后者——名义/实际断连。**全仓无探针核验该前置与实际入选**。
- **D3 审计覆盖边界（audit_coverage_boundary，降级不重造）**：以源码 frozenset 为据得出"强制已生效"
  时，应披露该证据只覆盖静态代码事实、未覆盖运行时入选。`verification_boundary_honesty` /
  `proof_boundary_honesty` 已在元层面判"有限证据≠全覆盖断言"，本轮以 D2 编译承载其披露语义，不单列。

## 4. 编译产物与自咬

- 探针 `svagent/forced_membership_activation_gate.py`（**FMA**）：四真 bool
  （`nominal_rule_exists` / `rule_unchanged` / `precondition_met` / `target_actually_selected`），
  R0 类型伪装（字面串/整数/None/0）→ `FMA.INVALID_INPUT`；R1 名义规则缺失或被篡改→`FMA.NOMINAL_ONLY`；
  **R2 前置不满足→`FMA.PRECONDITION_UNMET`（本仓现场那一位）**；R3 前置满足但对象未真入选→`FMA.FORCE_NOT_EFFECTIVE`；
  R4 全过→`FMA_EFFECTIVE_SCORED`（不自封 GREEN）。六字段固定、R0-R3 短路不事后加权、
  不注册 `_LAZY`、不定义 `live_regression`、无网络/spawn/文件 IO、不进 verdict。
- 自检 12/12、守卫 `tests/test_forced_membership_activation_gate_20261217.py` **20/20 全绿**
  （含 prereg SHA、锚点 12/12、四源 SHA 全等、BIA 分类含 449 覆盖声明、类型伪装、短路顺序、六字段、dataclass frozen）。
- 三自咬：① prereg/gate 锁于编译前且时间戳诚实；② 锚点 miss 改措辞不改判据（本轮 12/12 直接命中，无 miss）；
  ③ 已覆盖维度（D1 抽象语义、D3 覆盖边界）如实降级，以 D2 承载实质，不重复造。

## 5. 纪律与边界

- 只判"名义-实际强制分离"声明的结构诚实，**不证明**任何真实系统真的强制生效或未生效；
- 本仓台账现场事实（`heterogeneous_compute_gate` 0 次）只作案例输入，**不作探针判据**；
  按负面断言覆盖律，声明检索工具为 Grep + Glob + Read，覆盖全部 449 个 `svagent/*.py`，不把"没查到"当"没有"；
- 不进 verdict、不碰冻结五件套、不翻三值六字段、不自封 L3/L5；终裁权在用户。
