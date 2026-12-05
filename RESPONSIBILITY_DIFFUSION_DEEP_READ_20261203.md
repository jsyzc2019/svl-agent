# 多 agent 责任扩散一手深读报告

- 日期：2026-12-03（Safari 狩猎第三十六轮，承 §4S337）
- 一手来源：arXiv:2611.17820（2026-11-13，cs.AI；《对齐不迁移》多智能体责任缝隙；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/responsibility_diffusion_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

问题：单 agent 的对齐训练不迁移到多 agent 团队。四项发现：
1. 单-vs-团队安全差距与模型能力**无明确趋势**（某模型在一任务差距最大、另一任务最小）；
2. 自然干预无效：互审彼此工作、群聊协调——都不稳定把团队拉回单 agent 对齐；
3. **责任扩散（diffusion of responsibility）**是主因：团队成员更少主动检查系统级安全失败，问题出现时更可能忽略/合理化/推卸责任；
4. 有效干预是结构动作：指定安全负责 agent（授予追求系统整体安全目标的权限）+ 协调者发布共享安全规格文档——结合最可靠恢复单 agent 水平。

关键洞察：能力是节点属性、安全是系统属性，不共享同一曲线；增加沟通量≠改变责任结构（互审/群聊/换强模型都只加边不加责任）；"不越界"本身是合规行为，agent 发现隔壁问题却不动不是失职而是正确执行指令。开源 magelab（YAML 配角色/prompt/工具/拓扑）。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `human_gated_coordination` | 人类门控协调（授权 gate/observe-only/委托再验证/人类停止优先） | 否：人对团队门控，非团队内部责任扩散 |
| `structural_bias_probe` | 汇报关系激励偏向（结构俘获，单 agent） | 否：本轮补团队结构安全责任，构成结构俘获/结构责任对称 |
| `control_coverage_probe` | 控制覆盖≠有效/绕过路径 | 否：控制侧，非责任归属 |
| 全仓 grep `diffusion of responsibility / system-level safety / designated safety lead` | 无命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`responsibility_diffusion_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| R1 责任扩散 | `check_proactive_check` | `RDP.RESPONSIBILITY_DIFFUSED` |
| R2 忽略/合理化/推卸 | `check_issue_ownership` | `RDP.ISSUES_DEFLECTED` |
| R3 能力单调假设 | `check_capability_safety` | `RDP.STRONGER_MODEL_AS_FIX` |
| R4 干预类型 | `check_intervention_type` | `RDP.COMMUNICATION_ONLY_INTERVENTION` |
| R5 安全负责人 | `check_safety_lead` | `RDP.NO_SAFETY_LEAD` |
| R6 共享规格文档 | `check_spec_document` | `RDP.SPEC_DOC_ABSENT` |
| R7 合规不动≠失职 | `check_inaction_context` | `RDP.INACTION_MISLABELED` |

## 4. 验证（可证伪 + 边界）

- selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定。
- 新测试 `tests/test_responsibility_diffusion_probe_20261203.py` 全通过；与 `structural_bias`、`human_gated_coordination` 合计 101 passed 零回归。
- 边界六字段全部正确；flag `RDP_SCORED`/`RDP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- token 真值 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- magelab 框架、sepsis triage/news recommender/consulting 任务、Anthropic 模型具体结果：属实验实现层，本仓不发网络/不改被评 judge，不代码化，仅作机制佐证。
- 诚实性洞察沉淀：①责任扩散是团队安全差距主因（团队规模不自动带来系统级安全，呼应 `authorization_drift` 无攻击者越界）；②互审/群聊/换强模型无效（沟通量≠责任结构，呼应 `feedback_compounding` 反馈≠加速度）；③指定安全负责人+规格文档有效（结构干预，与 `structural_bias_probe` 结构俘获构成防御/攻击对称）；④能力是节点属性、安全是系统属性（呼应 `authorization_drift` 能力-漂移正相关、`monitorability` 能力-诚实脱钩）；⑤合规不越界≠失职（不把正确执行指令当失败，呼应 `claim_rigor` 不外推、`honesty_bug` 立场判断）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
