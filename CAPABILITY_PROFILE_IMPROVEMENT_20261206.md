# 能力画像改进：把三轮出门试水暴露的判据族缺陷固化为只读探针（2026-12-06）

> 用户请求："请针对能力画像进行改进"
> 用户裁定：改进对象 = 三轮 Safari 试水暴露的判据族画像缺陷；执行强度 = 新增探针+测试，不碰判定/权威态/门禁，不推送。
> 本仓纪律：一手取证 → 严格去重 → prereg 先锁后改 → 只读探针 → 反向注入测试 → 四文档定稿 → manifest 重建 → 全量 pytest → 账本 append。**未推送，留用户裁定。**

---

## 一、改进对象：三轮试水的"能力画像"是什么

三轮出门试水（R1 post-hoc 覆盖审计 / R2 摘要盲预测 / R3 claim-vs-reality 部署核验，见 `SAFARI_FIELDTEST_20261206.md`、`SAFARI_FIELDTEST_R2_20261206.md`、`SAFARI_FIELDTEST_R3_20261206.md`）在 R3 §4 给出一条一致的**能力画像**：

| # | 画像结论 | 性质 | 本轮是否可代码化 |
|---|---|---|---|
| 1 | 判据语义正确、跨来源有效（R1 6/7、R2 3/6、R3 返回码方向全对） | 正面，已成立 | 否（无需改） |
| 2 | **盲预测器系统性偏负面**：R2 3 落空 + R3 5 落空，全是"我盲猜目标有缺陷、证据显示它是良好实践" | 对我不利的自我发现 | ✅ → NPB |
| 3 | **判据族无对外 schema**：受控枚举/真 bool/注入格式不外露，R1/R2 两次踩坑，R3 锁前核签名才避免 | 工程债（两次复现） | ✅ → CSG |
| 4 | **判不了"诚实的失败率披露"**：现有抓违规型二元判据无"审计了且承认不足"的正向识别维度 | 最深盲区（A1） | ✅ → HDG |

R3 §5 的两个真缺口：

| # | 真缺口 | 本轮处置 |
|---|---|---|
| 5 | "验证者自身质量"判据空白（flag precision 是否被测量并披露） | 部分已有 `verifier_groundtruth.check_flag_precision`（判 measured bool）；其"承认不足"维度并入 HDG |
| 6 | **blindness 强度不可分**：by-instruction（judge --audit 报告尝试）vs enforced（CI seal 强制）在 `check_locked_test_set` 塌缩成单一 bool | ✅ → BSG |
| 7 | "given change"泄漏（判据作者看了答案再出题） | 已有 `criterion_origin_honesty` 覆盖，不重复 |

**本轮只把可代码化的 4 条（2/3/4/6）固化为探针**，其余如实说明为何不改。

---

## 二、严格去重（有近邻但对象不同，不重复造轮子）

| 缺陷 | 现有近邻探针 | 近邻判什么 | 新探针判什么 | 结论 |
|---|---|---|---|---|
| 高阶诚实（HDG） | `verifier_groundtruth.check_flag_precision` | flag precision 测没测（measured bool） | 测了之后是否**承认不足+披露失败率+自报折扣**的正向诚实结构 | 互补，不重复 |
| 对外 schema（CSG） | `interface_contract_honesty` | 外部 API 客户端声称的控制边界诚实性 | **判据族自身**的可调用契约（枚举/bool/注入/码空间）是否显式声明 | 对象不同，不重复 |
| blindness 强度（BSG） | `verifier_collapse.check_locked_test_set` | 测试集是否被 verifier loop 读到 | 盲性的**强度等级**与声明-机制一致性（by-instruction/enforced-seal） | 互补，不重复 |
| 负面先验（NPB） | 全仓 grep `negative_prior`/`prior_balance`/对称假设/`disconfirm` | 零命中 | 盲预测须对称列假设+落空记账+先验中立 | 真空缺 |

---

## 三、四个新探针（骨架统一）

| 探针 | 文件 | check 数 | selfcheck | 拦截对象 |
|---|---|---|---|---|
| HDG | `svagent/honest_disclosure_gate.py` | 3 | 17/17 | 未审计/否认不足、只报成功隐失败率、自报当真值不折扣 |
| CSG | `svagent/criterion_schema_gate.py` | 4 | 18/18 | 枚举藏源码、bool 被整数/字面串伪装、注入静默吞、返回自由文本 |
| BSG | `svagent/blindness_strength_gate.py` | 3 | 15/15 | 强度塌缩成 bool、强制盲只声明无机制、by-instruction 冒称 enforced |
| NPB | `svagent/negative_prior_balance.py` | 3 | 17/17 | 负面假设无正面配对、落空未记账/事后改写、陌生默认当缺陷 |

统一骨架：受控枚举 `mode` + 真 bool；字面串/整数伪装 → `*.INVALID_INPUT`；命中后 `blocked_at` 短路；六字段固定（`verdict_unchanged` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`）；flag `*_PROBE_SCORED` 不自封 GREEN；不注册 `_LAZY`；不定义 `live_regression`（用 `live_shots`）。

测试：`tests/test_capability_profile_improvement_20261206.py`，逐类反向注入 + clean 态 + INVALID_INPUT + 六字段 + flag 不自封 + 不注册 + 锚点字面 + prereg SHA 回读 + 基线守卫，**75 项全绿**。

---

## 四、诚实边界（最要紧的一节）

1. **本轮是描述性工具，不是预测系统**：四个探针判"给定输入是否违反结构纪律"，不会主动预警，也不会消除我的负面先验心理——只把"预测须对称列假设+落空须记账"的纪律变成可检查判据。
2. **不承诺流程已接门禁**：探针存在 ≠ 真有对外 schema 服务/强制盲机制/披露审计流程在跑（KB-META01 存在≠有效性）。
3. **数字全折扣**：Bouncer 的 140/80/50/386/2/4/8/11 等 self-reported 数字一律不采信、不映射判定（KB-RSI07/META01）。
4. **基线既有 7 failed 如实记录、不粉饰**：锁前基线全量实测 7 failed，**全部为本轮前既有漂移，非本轮引入**：
   - `test_skillmaster:274` 硬编码 `prereg_integrity==(109,109,0)`，实为 `112`（Safari 三轮各加 1 锁未同步）——本轮新测试改用现场读值口径（`drift==0 and ok==total and total>=113`），不新增过期硬编码；该历史测试本轮不动（属既有账）。
   - `authoritative_state.json` 的 `safari_rounds=136` vs 现场 `139`，连带 `test_authoritative_state:03/:05`、`test_production_audit_remediation:p0`、`life_kernel/tests/test_numeric_honesty` 共 4 项——按"不碰权威态"授权，冻结字节 `5f7a2584` 一字不动，如实记录。
   - `test_audit_opinion2_machine_source` 历史锚点 hardcode `tests=1773`——历史锚点不回改。
   - `test_p26_manifest_build_and_verify` manifest 未纳入 R1/R2/R3 新增文件——manifest 重建属标准动作，本轮收尾纳入。
   - 因此本轮验收口径 = **本轮新增 75 项全绿 + 冻结基线字节未变 + 既有失败不增加**，不谎称全量零失败。
5. **未改权威口径/门禁/判定/宪法锁/冻结字节**；不自封 L3/L5，不宣布生产放行；终局裁定权在用户。

---

## 五、变更与验收

- 新增：`prereg_capability_profile_improvement_20261206.json(.sha256)`（SHA `46d9b137…`，先于任何代码）、四个探针、测试、本报告。
- 锁前六文件全 ABSENT 已核验；prereg_integrity 112→113（+1，drift=0）。
- 冻结哈希 `b7a34ffd95bb`、权威态 `5f7a2584`、自检 `LIVE_SELFCHECK_GREEN 100/0`、盲区 `98/98/98`、`_LAZY=279` 全程未动。
- 四文档显式定稿幂等（双跑 STATS_JSON 全等）；collected 7422→7497（+75）、prereg 112→113（+1）、svagent_modules 340。
- manifest 重建并二次收敛 verify OK：3240 文件（append 账本+报告定稿后重建，复刻反身漂移处理；digest 终值以 RELEASE_MANIFEST.json 为准，不在此写死以免反身漂移）。
- 全量 pytest 真跑 16m19s：本轮新增 75 项全绿、零新增失败；既有 6 failed（较基线 7 failed 少 1，test_p26 经 manifest 重建修复）如实记录，不谎称全量零失败。
- 台账：append 一条 `§4S522-CAPABILITY-PROFILE-IMPROVEMENT`（append-only，行数 2477→2478，前 2400 行哈希未变）。
- 推送：未推，留用户裁定。
