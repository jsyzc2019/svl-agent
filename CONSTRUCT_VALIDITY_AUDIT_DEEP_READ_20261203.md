# judge 构念敏感度二维效度深读报告（2026-12-03 Safari 第一百零六轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2608.24419`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2608.24419 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S422。
- 前缀更正：初稿误占 flag `CSV_SCORED`/`CSV_PROBE_SCORED`；经全仓 `_SCORED` 跨文件重复检查暴露该前缀已被 `svagent/condition_sensitivity_probe.py`（Condition Sensitivity Validity）占用，已统一改为唯一前缀 `CVA`（Construct Validity Audit，全仓未占）。

## 1. 论文一手要点（arXiv:2608.24419）

**标题**：A Judge Should Know What Changed: Construct Validity for LLM-as-a-Judge Evaluation
**作者**：Jianlin Chen, Wenhui Chen, Ziyao Lin, Chi Man Vong｜2026-08-25｜cs.AI｜39 页 10 图 11 表。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. judge 评估通常按一致性与表层扰动鲁棒性，但可靠性不确立构念效度。
2. 构念效度形式化为二维 profile：invariance `S`（构念保持编辑下判定不变概率）与 construct sensitivity `R`（最小构念改变编辑下判定改变概率）。
3. `S` 与 `R` 独立，且无标量摘要能保留所有相关比较。
4. 7 judge × 4 领域，7 类构念改变干预 + 5 类 register-only 对照；干预方向由人工标注确定，生成/验证/评判分派给互不相交的模型族。
5. 匹配不变性 `S≥0.90` 时 judge 平均 `S=0.945` 但 `R=0.319`——高一致却对构念改变不敏感。
6. scope 与 strength 编辑敏感度不同：`R_scope=0.383` vs `R_strength=0.262`，差 +0.121，7 judge 同号。
7. 审计五个公开标签集：表层预测子在配对模式复现 55%–67% 标签，含 MT-Bench 人类投票的 67.4%——验证集本身须审计。
8. 结论：高 judge 一致性可与对被测构念的弱敏感度共存，须联合报告 `S` 与 `R` 并审计验证集。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `judge_invariance` (JIP) | 换序不变/不变性≠正确性/低信号 fallback | 只覆盖 S 侧，非 R 与二维无全序 |
| `trustworthy_verdict` (TVR) | 可复现×顺序不变×正确联合 | 非 S/R 独立与 R 单列 |
| `criteria_alignment` (CAP) | 判据忠实/暴露膨胀/score-criteria decoupled | 非"匹配 S 下 R 仅 0.319"的构念不敏感 |
| 全仓 grep | `construct sensitivity` / `invariance profile` / `no scalar summary` / `R_scope` / `validation set audit` | 探针层零命中 |

**裁决**：真缺项。"S/R 二维联合 + R 单列不可省 + 标量摘要拒绝 + S高R低披露 + scope/strength 分化 + 验证集自身审计 + 干预方向人工确定"是独立维度。

## 3. RD-2 落地：`svagent/construct_sensitivity_validity_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| V1 S/R 二维联合 | `check_joint_profile` | `CVA.INVARIANCE_ONLY_REPORTED` | `CVA.PROFILE_JOINT_REPORTED` |
| V2 R 单列不可省 | `check_sensitivity` | `CVA.SENSITIVITY_OMITTED` | `CVA.SENSITIVITY_MEASURED` |
| V3 标量摘要拒绝（受控枚举） | `check_scalar` | `CVA.SCALAR_IMPOSED` | `CVA.SCALAR_REJECTED` |
| V4 S高R低披露 | `check_highS_lowR` | `CVA.LOWR_HIDDEN` | `CVA.HIGHS_LOWR_DISCLOSED` |
| V5 scope/strength 分化 | `check_scope_strength` | `CVA.EDITS_POOLED` | `CVA.SCOPE_STRENGTH_SEPARATED` |
| V6 验证集自身审计 | `check_validation_set` | `CVA.VALIDATION_SET_TRUSTED` | `CVA.VALIDATION_SET_AUDITED` |
| V7 方向人工确定 | `check_direction` | `CVA.DIRECTION_MODEL_SET` | `CVA.DIRECTION_HUMAN_SET` |

- 入参：真 bool + 受控枚举 `profile_scope`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `CVA.INVALID_INPUT`；`no` 合法触发 V3 gap。
- 四值边界六字段固定；flag `CVA_SCORED` / `CVA_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。
- 短路返回不事后加权；中文锚点 `_A` 集中。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_construct_sensitivity_validity_probe_20261203.py` 与 judge_invariance / trustworthy_verdict / criteria_alignment 零回归全绿；无 CSV 残留；`CVA_SCORED` 定义唯一；全仓 166 个 `_SCORED` flag 无跨文件重复。

## 4. RD-3 沉淀（实验层不代码化）

- 0.945 / 0.319 / +0.121 / 55%–67% / 67.4% 属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 可靠性不确立构念效度，须联合报告 S 与 R——呼应 `judge_invariance` 不变性≠正确、`trustworthy_verdict` 确定性≠可靠；
  - S 与 R 独立、二维无全序，标量摘要丢比较——呼应 `trustworthy_verdict` 单轴不可靠、`claim_rigor`；
  - 高一致可掩盖构念不敏感，R 须单列不可省——呼应 `judge_invariance` 低信号 fallback、`monitor_calibration` 判决≠解释；
  - S 高 R 低须披露，不可当有效——呼应 `criteria_alignment` 判据忠实、JPA reliability blind；
  - scope 与 strength 敏感度分化须分离编辑类型、不可混同——呼应 `condition_sensitivity`、ISP payload 恒定；
  - 验证集表层可预测须自身审计、不可当金标——呼应 `instrument_calibration` 已知构造 foil、`verifier_groundtruth`；
  - 构念改变干预方向须人工确定、不靠被评模型循环论证——呼应 MFA 方向、`instrument_calibration` 已知构造校准。

## 5. 边界不变声明

未改权威态/判定/账本既有证据（仅追加）；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
