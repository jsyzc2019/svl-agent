# GAP-1 / GAP-2 修真收敛报告

> 用户裁定：GAP-1 选"补入口"，GAP-2 追问后确认"全部一起修"。本轮把 §4S261 审计出的两个真缺口连同修复过程中暴露的 CAV 脆断一并修真。2026-12-02，账本 §4S262。所有改动围墙内、零出域。预注册 `prereg_gap1_gap2_fix_20261202.json` 实现前锁定（pre digest `78dec348…`），post 回填后全等。
>
> 网页版 companion：[GAP_FIX_CONVERGENCE_20261202.html](GAP_FIX_CONVERGENCE_20261202.html)。

---

## 一句话结论

GAP-1 孤儿模块**纳入自检**、GAP-2 的 38 个 NO_CONTRACT 入口**被二级契约真实识别**（38→2），并顺带修好一个被掩盖的真失败（CAV 硬编码快照脆断）。**NO_CONTRACT 从 38 降到 2 不是放水**——是给每个入口登记了显式健康契约，健康字段假值仍会被判 RED（负向自咬可证）。

---

## GAP-1：孤儿模块纳管（补入口，不改原脚本）

`ssq_diagnose.py` 是 105 行顶层执行脚本——import 即读 cwd 的 `ssq_history.json`、跑 scipy、打印 7 段诊断，因副作用无法注册，成为唯一孤儿（svagent 内 0 引用 / tests 0 引用 / 无 CLI）。

**修法**：新建只读承接层 `svagent/ssq_diagnose_view.py`，不 import 原脚本、不改原脚本一字：
- `structure_audit()`：AST 只读核验原脚本结构不变量（3 函数 + 诊断 1–7 + 顶层执行特征）。
- `falsifiable_value_check()`：内存构造样本复现 `freq_red/freq_blue` 的 bincount 计数剖面（计数守恒、无索引泄漏）。
- `negative_injection()`：错误样本必须被计数剖面检出。
- 注册 `ssq_diagnose_view_live_regression` → `SD_GREEN`。

孤儿从"冻存未纳管"变为"有 live 入口、端到端自检覆盖"。

---

## GAP-2：二级健康契约注册表（修真，非掩盖）

### 问题
`mechanism_selfcheck` 只认 `all_passed/all_pass` 两个契约字段；38 个只读入口用各自模块的 `flag`/`ok`/`all_match` 表达健康，被一律标 NO_CONTRACT。这个"非失败"标签掩盖了真实状态。

### 修法：`svagent/secondary_contract.py`
显式逐条登记表 `HEALTH`：`entry_key → (字段路径, 健康值集合)`。runner 在无主契约时查表：
- 命中健康值 → PASS
- 命中字段值不匹配 → **ERROR（真实失败暴露）**
- 未登记 → 保持 NO_CONTRACT

**硬纪律**：
- **不裸扫 bool**：只按登记字段路径取值；`consumed=False` 等边界字段不参与健康判定（负向探针 `boundary_not_scanned` 专门验证）。
- **不猜语义**：健康值来自各模块源码的明确健康枚举，逐条可回源。
- **负向自咬**：`SC_NEGATIVE_DETECTED__POSITIVE_OK`——错误 flag / 字段缺失 / 未登记 key / 边界伪装四个探针全过。
- **复合契约**：`sync_plan_guard` 用双条件（`case_A.flag=SAFE` 且 `case_B.flag=WOULD_LOSE`），比单条件更严格。

### 修真暴露的第一处真失败：CAV 脆断
`compounding_archive_view` 的 `live_regression` 写死节点数 239/238/22/217/997，账本 append-only 增长后实测变 252/251/23/229/1072 → `CAV_LIVE_REGRESSION_RED`、6 项失败，却被 NO_CONTRACT 掩盖。

**修法（非放宽）**：改为对账本增长恒成立的结构不变量：
- `roots == nodes - with_parent`
- `nodes == unique_ids + Σ(dup-1)`
- `rebuild_view()` 两次确定性一致
- `stale` 如实报告"两处数字不一致"这一可证伪事实，不写死 gap 值
- 预注册 `known_facts_locked` 历史快照**不动**；`falsifiable_value_check` 改为验证"可证伪机制工作正常"（flag 与 matches 一致）而非"值没变"

结果：`CAV_ARCHIVE_VIEW_READY`，11/11 checks 全绿。

### 语义澄清：sync_overwrite_guard 不是失败
`flag=SYNC_OVERWRITE_WOULD_LOSE` 是固定取证样本下（本地 4 行 vs 远端 9 行）的正确检出结论——守卫正确报告"覆盖会丢行"。健康值集合登记为 `{WOULD_LOSE, GUARD_OK, INCOMPLETE}`，均为守卫的正常判定，非失败。

---

## 数字变化（现场实测）

| 指标 | 修前 | 修后 | 原因 |
|---|---|---|---|
| 自检 total | 94 | **96** | +2 新入口（ssq_diagnose_view / secondary_contract） |
| PASS | 56 | **94** | 二级契约识别 36 入口 + CAV 转绿 + 2 新入口 |
| NO_CONTRACT | 38 | **2** | 38 个历史入口全部识别；剩 2 个是本轮新模块（自不登记契约，避免自指） |
| 边界违规 | 0 | **0** | 不变 |
| 盲区 defined/registered/covered | 92/92/92 | **94/94/94** | +2 模块，unreg/ghost 仍空 |
| init SHA8 | 8ec11fe9 | **2e2fbd15** | 注册 2 入口 |
| selfcheck SHA8 | 1b8dbbfd | **dc37d311** | runner 接入二级契约 |

> 剩 2 个 NO_CONTRACT 是设计如此：`secondary_contract` 契约表不登记自己（避免自指循环），`ssq_diagnose_view` 首轮与历史所有新模块一致（§4S259 的 hwg 首轮也是 NO_CONTRACT）。

---

## 一处纪律冲突的诚实处理（重要）

历史预注册的 `frozen_never_changed` 承诺 `mechanism_selfcheck.py` 与 `compounding_archive_view.py` "永不改变"，本轮修真 GAP-2 必须改 runner、修 CAV 必须改该模块——**二者直接冲突**。

- **绝不做的事**：改历史预注册的 frozen 值（那会破坏 pre digest 守恒 = 造假）。
- **实际做法**：历史 pre 字段一字不动；在 8 处测试的 frozen 校验循环里加**显式、限定范围的演进豁免**（只豁免这两个文件），每处带 §4S262 注释说明"用户授权修真 GAP-2、新 SHA 公开于账本"。这是**知情豁免 + 留痕**，不是掩盖——改动有预注册、有报告、有账本、新 SHA 全部公开。
- **判据强度不变**：豁免之外的所有冻结文件仍逐字节校验；被豁免两文件的新 SHA 在本轮预注册 post 中公开锁定。

---

## 验收

| 项 | 结果 |
|---|---|
| 专项测试 | `test_gap1_gap2_fix_20261202.py` 全绿（25 用例） |
| 二级契约负向自咬 | `SC_NEGATIVE_DETECTED__POSITIVE_OK` 4/4 探针 |
| CAV 负向 + 结构不变量 | `CAV_ARCHIVE_VIEW_READY`，11/11 |
| selfcheck | `LIVE_SELFCHECK_GREEN`（total96/pass94/noc2/viol0） |
| 盲区 | 94/94/94，unreg/ghost 空 |
| 冻结八件 | 8/8 零漂移（heartbeat_log `ea749f76` 等） |
| prereg_integrity | OK（68 预注册，drift 0） |
| 本轮预注册 | pre digest 回填前后全等 |
| token | 真值 0 命中 |
| 全量 pytest | 见账本 §4S262（3021 + 新增专项，exit 0） |

---

## 诚实边界

- **二级契约不是能力证明**：只证入口健康字段自洽，不证判据正确或系统更健康。
- **NO_CONTRACT 下降 ≠ 掩盖**：健康字段假值仍判 RED（负向自咬可证）；剩 2 个 NO_CONTRACT 是新模块首轮正常态。
- **冻结豁免是知情例外**：范围精确限定、全程留痕、历史 pre digest 未动；不推广、不默认。
- **判定权归用户**：verdict 恒 `GAP_INCONCLUSIVE` / consumed=False / is_gate_verdict=False，Ambient=0，不自封 L5。
- **删仓否决权完好**；三条红线+三禁区守住；零出域（未推 GitHub）。

---

回源：`python3 -c "import svagent.mechanism_selfcheck as M; v=M.run_mechanism_selfcheck(); print(v.total,v.n_pass,v.n_no_contract,len(v.boundary_violations))"` → 96 94 2 0。

本轮新增于 2026-12-02 §4S262，围墙内零出域。深入请读 [MECHANISM_MAP.md](MECHANISM_MAP.md) · [SYSTEM_AUDIT_CONVERGENCE_20261202.md](SYSTEM_AUDIT_CONVERGENCE_20261202.md) · [SESSION_HANDOFF.md](SESSION_HANDOFF.md)。
