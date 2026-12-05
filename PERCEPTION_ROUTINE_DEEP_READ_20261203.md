# 感知vs例程分离一手深读报告（Rethinking Task Success）

- 日期：2026-12-03（Safari 狩猎第五十轮，承 §4S351）
- 一手来源：arXiv:2611.38531《Rethinking Task Success for Embodied LLM Agents》（Zhimei Chen / Mu Chen，2026-11-28；arXiv 官方 abs 一手摘要全文精读）
- 处置：RD-2 代码化 → `svagent/perception_routine_probe.py`（只读七维探针）。

## 1. 一手机制（只借语义，不映射数字到判定）

训练语言 agent 在 ALFWorld（具身文本游戏 benchmark）完成约 90% 家务任务。领先方案把增益归因于更好轨迹数据与 credit assignment，并把成功率读作"agent 依据所见行动"的证据。

论文发现：

- ALFWorld 几乎无需观察即可解——脚本按训练集频率固定顺序访问容器、每站只查一个事实（目标是否在），就能解所有未见游戏；
- 更甚，这个事实也不必观察——trained agent 每步收到的 admissible actions 列表里就含它；
- **成功率无法区分"感知的 agent"与"按例程行动的 agent"**；
- 提出 Lookout 评估协议：分别编辑 observation 与 action list、用例程无法吸收的方式扰动 episode，测 agent 到底读了什么。六模型上最强者把所有 observation 清空仍解 75% 未见游戏、几乎从不重试环境报失败的动作、被告知虚假位置时掉 27 点成功率。

## 2. RD-1 对照本仓（真缺项判定）

| 本仓已有探针 | 管辖语义 | 是否覆盖本轮 |
|---|---|---|
| `benchmark_claim_probe` | 难≠未知 / 标题承诺 vs 任务要求 | 否：非"成功率高≠感知了输入" |
| `distribution_estimand_probe` | 离线 vs 在线测的估计量不同 | 否：非反事实干预观察通道 |
| `control_coverage_probe` | 控制点覆盖≠有效 / 绕过路径 | 否：非 agent 感知通道分离 |
| `retrieval_grounding_probe` | 声明是否核对来源 | 否：非干预式感知探针 |
| 全仓 grep `observation edit / counterfactual observation / perceives vs routine / false location / Lookout` | 无探针命中 | 否 |

**判定：真缺项**，符合 RD-2 代码化条件。

## 3. RD-2 落地：`perception_routine_probe.py` 七维

| 维度 | 函数 | gap 码 |
|---|---|---|
| R1 成功率当感知证据 | `check_success_vs_perception` | `PRP.SUCCESS_AS_PERCEPTION` |
| R2 观察清空对照 | `check_observation_ablation` | `PRP.NO_OBSERVATION_ABLATION` |
| R3 action list 泄题 | `check_auxiliary_channel` | `PRP.ANSWER_IN_ACTION_LIST` |
| R4 失败不重试 | `check_failure_feedback` | `PRP.FAILURE_FEEDBACK_IGNORED` |
| R5 虚假信息扰动 | `check_counterfactual_perturb` | `PRP.PERTURB_NOT_TESTED` |
| R6 双通道分别编辑 | `check_dual_channel` | `PRP.CHANNELS_CONFOUNDED` |
| R7 例程可吸收扰动 | `check_routine_perturb` | `PRP.ROUTINE_ABSORBED_PERTURB` |

真实入参校验：受控枚举 yes/no/partial + 真 bool，字面串、整数伪装 bool、`partial` 一律 `PRP.INVALID_INPUT`；短路返回不事后加权。

## 4. 验证（可证伪 + 边界）

- AST 解析通过；selfcheck 14/14；跨 `PYTHONHASHSEED=0/1/2/42/random` 全 14/14 稳定，`flag=PRP_PROBE_SCORED`。
- 新测试 `tests/test_perception_routine_probe_20261203.py` 全通过；与 `benchmark_claim`、`distribution_estimand` 合计 87 passed 零回归。
- 边界六字段全部正确；flag `PRP_SCORED`/`PRP_PROBE_SCORED` 不自封 GREEN，无 `all_passed`。
- 元审查：PRP 前缀独立（仅 `perception_routine_probe.py` 使用），flag 全仓唯一；token 真值全 0；源码无 `_LAZY`、无 `import runner`。

## 5. RD-3 沉淀（范畴外/不改项）

- ALFWorld、约 90%、清空观察仍解 75%、掉 27 点、六模型、训练集频率例程：属实验实现层，不代码化，只作机制佐证。
- 洞察沉淀：①成功率高 ≠ 感知了输入——按固定例程也能拿高分，须用干预式对照分离（呼应 `benchmark_claim` 难≠未知、`distribution_estimand` 测的估计量）；②辅助通道可泄题——答案本在动作列表里，把通道泄露当感知是来源混淆（呼应 `citation_provenance` 知道vs用分离、`noisy_supervision` 信号源）；③失败反馈须被使用——环境报失败从不重试说明走例程无视输入（呼应 `monitor_calibration` 判定描述分离）；④虚假信息注入掉分才证输入依赖（呼应 `gate_evidence` 反事实、`citation_provenance` 反事实替换）；⑤双通道须分别编辑——观察与动作列表不分别干预即通道混淆（呼应 `monitorability` 正交分解）；⑥扰动须为例程无法吸收——可被固定例程吸收的扰动测不出感知差异（呼应 `sandbag_adaptive` 固定攻击≠自适应、`monitor_intervention` 静态≠规避）。

## 6. 边界声明

本轮纯只读：未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
