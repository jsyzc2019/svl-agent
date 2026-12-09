# EverydayBench 借鉴研读：固定成功标准，而非固定答案

> 生成：2026-12-09 20:2x (GMT+8)　范围：能力层出域取料、防御性诚实审读　证据口径：`external_paper_pdf_and_project_page_firsthand_publisher_reported`
> 论文：*EverydayBench: Evaluating Satisfactory Completion of Live User-Facing Digital Work*，arXiv:2611.25146v2（v1 11-18 / v2 11-21），Stanford + 产业界 18 位作者（Fangrui Huang 等）
> 来源 SHA：PDF `803f863a…`（33 页，1846 行文本）、abs `e43ad12b…`、项目主页 `c391631a…`；HTML v2 全文实读方法/验证章节，PDF 逐字核对关键表（seeded faults 1146-1149 行、web drift 449-450 行一致）
> prereg：`audit_external/prereg_everydaybench_2611.25146_20261209.json` SHA `8158e2ca…`（3 来源 SHA + 15 锚点 + 红线 + 六字段，sidecar 校验 OK）
> 边界：**不编译门禁、不翻 verdict、不碰冻结面、不把判定器当独立 veto 引入、不把 publisher 数字当本仓能力证据**。属一般性借鉴，按 `PUSH_POLICY` §1 并入 B9 攒批，本轮不推。

## 一、核心设计（与本仓最同构的一条）

> "Our central design principle is to **fix the standard of completion, not the solution**."（§1）
> "Each task pairs a natural-language user request with a task-specific success specification established **before agent execution**."（§1）

- 77 个真人撰写任务、8 领域、5 类目标（比较选择 25 / 查询提取 16 / 交付物工具 13 / 规划 12 / 分析审计 11），**live web 上运行**。
- 每任务平均 **7.6 条成功标准**，至少 **3 名 curators 共识**逐步策展；标准"不列举可接受结果"，agent 自选来源、工作流、具体结果。
- 三阶段判据：① 确定性 direct tests（算术/跨字段一致/工件结构）② source-grounded checks（对 agent 引用网页**在评测时重新抓取**核验断言，不可访问 = `unverified` 而非事实性拒绝）③ rubric component scoring（每 component 1/3/5 锚点，格式违规每 component 记 0）。
- 通过阈值：**overall ≥ 85% 且每个 rubric component ≥ 3**（85% ↔ 加权 component 4.25/5；floor 防强项掩盖弱项）。
- **findings 不是独立 veto**："Direct-test and grounding findings **inform the rubric judge rather than act as separate vetoes**"（§4.1）。

→ 与本仓 **prereg 先锁判据 + FJ 一手取证 + 六字段"不进 verdict"** 高度同构：判据先固定、按路分流、单一判定出口。但**关键差异必须记牢**：本仓 `verdict` 是三值确定性判定且六字段 `enters_verdict=false`，**不引入连续 rubric 分数、不把 grounding finding 做成第二 veto**——论文的做法是其自身权衡（"isolated finding may matter little"），本仓更保守。

## 二、协议自验证（本轮最有借鉴价值的增量）

论文不只报 agent 成绩，还**验证判据本身**——这正是本仓 G3 "见证者也要被验证"、FJ "取证链可证伪" 的产业界同构：

| 验证项 | 做法 | 数字 | 本仓对照 |
|---|---|---|---|
| 固定证据重复打分 | 同一 fixed 77-task run 多次 judge | 85.52%–86.26%，SE 0.24%，p=0.611 无系统漂移 | 相当于本仓"同一冻结集重复跑应稳定" |
| judge 稳定性 ablation | 50 冻结 trace × 5 次 rerun | Full SD **1.41%** < rubric-only 2.64% < one-prompt 4.51% | 分路判据优于单 prompt 总分 → 佐证本仓判据分离 |
| 人工一致性 | 90 claim–URL / 72 rubric components | grounding κ=0.709 vs 人-人 0.810；rubric κ=0.628 vs 人-人 0.642 | judge 与人工"接近但非完全一致"→ 本仓不自封 L5 的诚实边界 |
| **seeded grounding faults** | 故意注入 4 类故障（跨域换引用/同站换引用/数值扰动/实体替换），472 例 | Full 检出 **428/472=90.7%**；分类 97.4%/88.9%/85.8%/90.8%；对照未改动 120 例误报 14 (11.7%) | **直击本仓 G3 的 NS3 真同源篡改测试同构**：主动造篡改看见证门能否报出 |
| web drift 量化 | 固定 agent 输出、延迟评测 | 68.98% → 20 天 63.01% → 30 天 61.42%（固定 trace）；fresh runs 排序不变、299/342=87.4% pair 序保持 | 证据随源变化 → 本仓权威态/冻结基线的必要性旁证 |

**真正增量（可入 R3-2 候选，均不实施）**：
1. **seeded faults 作为判据/见证门的验收必备**——本仓 G3 已有 NS3 真同源篡改实证，可借论文"4 类故障 × 检出率 × 未改动误报率"的**量化格式**写成 R3-2 验收表（不新增测试、不接线）。
2. **fixed-evidence 重复评分稳定性门槛**——判据变动前先证明"同一冻结集重复判无系统漂移"，可作本仓双闸门阈值化候选（E1）的对照设计脚注。
3. **web/源漂移的"证据时效性"字段**——论文按"评测时抓取"判定，本仓权威态是冻结快照；此差异本身值得在 R3-2 标注 evidence_scope 时区分"冻结态判定"与"live 判定"。

## 三、诚实边界（publisher 自陈，必须随数字记）

- 23 个 agent-model 配置，Opus 5.5 / Fable 5.1 并列 strict pass **54.55%**；全部 **1,771 runs 仅 32.30% 通过**。
- "no system dominates every kind of everyday work"——查询/规划/比较/定制交付各由不同模型领先（如定制交付 Astra+Sonnet 76.92% 但总通过率更低）。聚合排名压缩差异。
- judge 非完美（κ 0.628–0.709，非 1.0）；**findings 非 veto** 意味着单个 grounding failure 未必判失败——作者自陈的权衡。
- 超时/执行错误剔除重试，但已完成却缺输出/违反 schema 记 0（属真失败不剔除）——口径诚实。
- 77 任务完整集、判据、trace、评测代码"in preparation"，尚未公开；本轮**未下载/执行任何任务、模型或评测代码**。

## 四、与本仓一句话对照

| 本仓已有 | EverydayBench 同构 | 真增量（候选，不实施） |
|---|---|---|
| prereg 先锁判据、六字段不进 verdict | 成功标准在 agent 运行前固定、findings 非 veto | 无（强印证，不动） |
| G3 NS3 真同源篡改实证 | seeded faults 472 例 90.7% 检出 + 11.7% 误报 | 量化验收表格式 |
| 冻结基线 / 权威态快照 | web drift 固定 trace 30 天 68.98→61.42% | evidence_scope 区分冻结态 vs live |
| 双闸门（布尔） | fixed-evidence 重复评分 SE 0.24% / p=0.611 | E1 阈值化候选的对照脚注 |
| 不自封 L5 / 六字段恒定 | judge κ 非 1.0、findings 非 veto 自陈 | 无（诚实边界印证） |

## 五、处置

笔记 `EVERYDAYBENCH_REVIEW_20261209.md`；prereg sidecar 校验 OK；冻结基线 kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / 账本 2400 行 `b7a34ffd` 4/4 零漂移；verdict 三值未动、127 既有六字段文件未改、ambient 恒 0、未自封等级。一般性借鉴并入 **B9 待推**（第 4 批），按 §1 攒批本轮不推；终裁权归用户。

### 六字段声明
```json
{"verdict_unchanged": true, "consumed": false, "is_gate_verdict": false, "ambient_still_zero": true, "enters_verdict": false, "never_self_declare_L5": true}
```
