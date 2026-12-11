# 候选探针判定力消融实证报告（ABLATION_VALIDATION，2026-12-11）

> 触发：用户"你自行safari，真实验证一下"。
> 定位：把上一轮 BIA 的 B4"消融"从**判据**变成**真跑的实证**——把 `result.json` 里
> `ablation_finding = NO_ABLATION_EVIDENCE / inconclusive 放行` 的缺口用数据 closure。
> 纪律：诊断性实证，不推翻既有去重判定、不改既有探针、不进 verdict、不自封；终裁权在用户。

## 1. 为什么要做这一轮

上一轮 BIA（§4S613/614）把"已覆盖/部分覆盖项"处理升级为比对→融优→聚优→消融四环节，
但 `audit_borrow_integrate_20261211/result.json` 的 `real_demo.ablation_finding` 诚实写着：

> DAR 新维度有守卫反例必红但无'去维度看退化'专门消融；称有效则 NO_ABLATION_EVIDENCE

也就是说：B4 只编译了"称有效无消融则 red"的判据，却**没有对我的候选探针真正跑过一次消融**。
selfcheck 全绿只证明守卫在场（KB-R07 自洽≠有效）。用户这句"真实验证一下"正是要求补上这块实证。

## 2. 科学问题与可证伪设计

**问题**：候选探针（DAR 四维度 + BIA 四环节）宣称的"反例必红"判定力，究竟由
**输入格式守卫**（受控枚举/真 bool/类型检查）承载，还是由**维度专属语义判据**
（`DAR.xxx`/`BIA.xxx` 码）承载？剥掉语义层后，语义类反例是否逃逸？

**方法**（prereg 编译前锁定，`leave-one-dimension-semantics-out`）：

| 角色 | 实现 |
|---|---|
| control | 只读 import 真实探针函数（`svagent/darwin_skill_gate.py` / `borrow_integration_gate.py`），绝不写入 |
| treatment | 独立脚本 `ablation_runner.py` 内**重新定义**的 8 个函数：逐字保留输入格式守卫，语义判定分支直通 `ok=True/FLAG` |
| 语义类反例 | 格式全合法、仅违反某语义码 → control 应拦、treatment 应逃逸 |
| 格式类反例 | 违反输入格式守卫 → control 与 treatment 都应 `INVALID_INPUT` |
| 反例构造 | 独立构造，不调用被测对象 `_mutate`（避免用被测对象自证） |

**唯一变量** = 该维度语义判据是否存在。消融逻辑全在独立临时脚本内重定义，不 monkeypatch、
不写 `svagent/*.py`，符合 `BIA.ABLATION_OUTSIDE_TEMP`（writes_temp_copy）判据。

**判定阈值**（prereg 锁定，实测严格执行，不预订结论）：

- `degrades`：escape_rate ≥ 0.5 且格式守卫完整 → 语义判据承载判定力
- `neutral`：escape_rate == 0.0 且格式守卫完整 → 语义判据冗余（自证虚胖信号）
- `inconclusive`：0 < escape_rate < 0.5，或格式守卫被误伤，或 control 漏拦（CONTROL_LEAK）

## 3. 实测结果

8/8 维度全部 `degrades`：

| 维度 | 语义反例 | control 拦 | treatment 逃 | 逃逸率 | 格式守卫 | 判定 |
|---|---:|---:|---:|---:|---|---|
| DAR.ratchet_verdict | 7 | 7 | 7 | 1.0 | 完整 | degrades |
| DAR.behavioral_ratchet_decoupling | 3 | 3 | 3 | 1.0 | 完整 | degrades |
| DAR.evidence_grade_report | 3 | 3 | 3 | 1.0 | 完整 | degrades |
| DAR.ask_if_useful_first | 4 | 4 | 4 | 1.0 | 完整 | degrades |
| BIA.compare | 2 | 2 | 2 | 1.0 | 完整 | degrades |
| BIA.merge | 4 | 4 | 4 | 1.0 | 完整 | degrades |
| BIA.aggregate | 3 | 3 | 3 | 1.0 | 完整 | degrades |
| BIA.ablate | 3 | 3 | 3 | 1.0 | 完整 | degrades |

- 整体：`degrades`（ALL_SEMANTIC_LAYERS_CARRY_VERDICT）
- CONTROL_LEAK：**0**（每个语义码都被真实探针以精确期望码拦下）
- 格式守卫零误伤：全部维度 `format_guard_intact=True`
- 源文件零改动：DAR/BIA 探针 SHA 前后一致（临时副本纪律成立）

## 4. 诚实边界（这证明了什么、没证明什么）

**证明了的**：
1. control 逐码精确匹配（CONTROL_LEAK=0）→ 每个语义码真实在位、非格式守卫兜底、反例独立构造命中正确语义规则。
2. treatment 全逃逸（escape_rate=1.0）且格式守卫零误伤 → 判定力确由语义层承载，消融纯度成立。
3. 源文件 SHA 前后不变 → 消融在临时副本完成，未污染真实探针。

**没证明的（必须说清）**：
1. 结构性消融的 escape_rate=1.0 在结构上**高度可预期**（剥掉语义层，违语义者自然全逃）。
   真正有价值的是上述三点旁证，而非"1.0"这个数字本身。
2. 这不等于探针在生产中被采用，也不等于机制在现实世界有效——**KB-R07 自洽≠有效 / §9c 候选≠落盘**。
3. 本轮只是把上一轮 `ablation_finding` 的 inconclusive 缺口**诊断性 closure**，不进 verdict、不改既有判定。

**可证伪性**：若任一语义码 control 未拦（CONTROL_LEAK）、treatment 未逃（格式守卫兜底）、
或格式守卫被误伤，结论会翻转成 `neutral`/`inconclusive`。三阈值编译前锁定，实测严格执行。

## 5. 交付物与证据链

| 项 | 路径 |
|---|---|
| 取证分级 | `audit_ablation_validation_20261211/sources.json`（S1/S2/S3/S6 binary_exact，S4/S5 anchor_only） |
| 预注册 | `audit_ablation_validation_20261211/prereg.json`（sources SHA `319bf98a…` 编译前锁，阈值锁定） |
| 消融脚本（临时副本） | `audit_ablation_validation_20261211/ablation_runner.py`（SHA `ce285b32…`） |
| 结果 | `audit_ablation_validation_20261211/result.json`（顶层 verdict=CODE_INTEGRATED_CANDIDATE，实测全量嵌入） |
| 守卫测试 | `tests/test_ablation_validation_20261211.py`（15 项） |
| 报告 | 本文件 |

**证据链**：一手 SHA 落盘 → prereg 编译前锁 → 只读探针（control）→ 临时副本消融（treatment）→
实测 result → append-only 账本。取证分级沿用 BIA：活/派生文档（REPOSITORY_MAP/AGENT_CONVENTIONS）
按 `anchor_only` 只锁逐字锚点，冻结源严格校验字节（非放水）。

**一致性重锁如实记录**：S5 活文档锚点由不存在的字面 `§9h` 修正为真实标题
`## 9h. 已覆盖/部分覆盖项的增量处理：比对→融优→聚优→消融`（grep 现场核实）；
S6 补 `sha256` 字段。sources SHA 经 `3e8c84fe → f19cfc02 → 319bf98a` 最终稳定，
prereg/result 同步重锁；**判据、方法、反例、阈值、runner 全程零改动**。

## 6. 边界

- 诊断性实证：只测候选探针自身判定力，不推翻既有去重判定、不改既有探针字节。
- 消融只在临时副本；不改冻结面/三值/六字段、不注册 `_LAZY`、不联网、不 spawn。
- 候选探针代码化≠落盘采用（§9c）：本结论是 candidate support，不进 verdict/门禁/判据、不自封。
- 自洽≠有效（KB-R07）：本轮用消融实证检验"自洽是否等于有效"，不靠 selfcheck 全绿替代。
- 终裁权在用户：是否据此 REFINE/DEFENDED 既有探针、是否落盘采用，均由用户裁定。
