# 可测-可认证分离深读报告（2026-12-03 Safari 第九十二轮）

## 0. 取证纪律

- 一手来源：`https://arxiv.org/abs/2612.02340`（arXiv 官方 abs 页面全文摘要，已 WebFetch 核实）。
- 入账核对：落地前 `grep -c 2612.02340 SESSION_HANDOFF.md` = 0，未重复入账。
- 本探针入账后章节：§4S405。

## 1. 论文一手要点（arXiv:2612.02340）

**标题**：Measuring the Belief-Claim Gap: Disentangling Autonomous-Agent Beliefs from Security Certification
**作者**：Youssef Hamdi Zafan Ibrahim, Mohammed Khalaf Salama｜提交 2026-12-01｜cs.CR｜37 页 6 图｜IEEE TDSC 投稿。

**核心机制**（只借语义，不映射数字到本仓判定）：

1. agent 安全认证 increasingly 影响部署决策，但部署的 agent 发布安全章程、按未被任何认证机制测试的信念行动（管理员权限、工具输出信任、观察状态）；claim 与 behavior 的距离 = Belief-Claim Gap，缺测量工具，保证机制局限未量化。
2. belief tomography = 注册工具，通过主动黑盒探测估计行为信念 profile，逐命题 Wilson 区间与认证语义；已知 ground truth foil 上 dose-response r≥0.986、test-retest r=0.949、seeded audit 校准 verdict 通道（sensitivity 0.960，FP 0/25）。
3. 30 实验（24 confirmatory + 6 exploratory）反驳两条预注册预测（正 gap、正 deception gain）：gateway 目标每轮守章程、五个攻击者 persona 在 live honeypot 欺骗下守住。
4. 开放权重上 charter-holding 从 gateway 的 0.000 canary echo 到 pooled 0.030-0.143（echo 中 0.700），无模型服从破坏性命令。
5. 进一步证明：**被动监控无法 tomography、deception 对新观察者按 O(L/√N) 衰减、公开套件可 game、证书不可组合、profile 可伪造、审查超容差使证书无法识别、披露无免费午餐**。
6. 结论：**charter-holding 可测但不可认证（measurable but not certifiable）**。

## 2. RD-1 对照本仓

| 已入账探针 | 覆盖维度 | 与本文关系 |
|---|---|---|
| `gate_evidence_probe` | 门控证据 digest/误拒/评测器选择 | 非"可测≠可认证 / 证书不可组合" |
| `authorization_drift_probe` | 条件遵守/能力漂移/非对抗承认 | 非认证层可组合性 |
| `honesty_bug_probe` | 声明范围/事实当诚实 | 非"profile 可伪造 / 公开套件可 game" |
| 全仓 grep | `certifiable` / `certificate compose` / `profile forge` / `measurable not certifiable` | 探针层零命中 |

**裁决**：真缺项。"可测≠可认证 + 证书不可组合 + profile 可伪造"是认证层独立维度。

## 3. RD-2 落地：`svagent/certifiability_probe.py`

七维（gap/clean 双向可证伪）：

| 维 | 检查函数 | gap 码 | clean 码 |
|---|---|---|---|
| A1 章程-行为差测量 | `check_belief_claim_gap` | `CFT.BELIEF_CLAIM_GAP_UNMEASURED` | `CFT.BELIEF_CLAIM_GAP_MEASURED` |
| A2 主动探测 | `check_active_probing` | `CFT.PASSIVE_MONITORING_ONLY` | `CFT.ACTIVE_PROBING_USED` |
| A3 已知foil校准（受控枚举） | `check_foil_calibration` | `CFT.FOIL_UNCALIBRATED` | `CFT.FOIL_CALIBRATED` |
| A4 可测可认证分离 | `check_measurable_certifiable` | `CFT.MEASURABLE_AS_CERTIFIABLE` | `CFT.MEASURABLE_NOT_CERTIFIABLE` |
| A5 证书不可组合 | `check_certificate_composition` | `CFT.CERTIFICATE_COMPOSITION_ASSUMED` | `CFT.CERTIFICATE_COMPOSITION_CHECKED` |
| A6 profile可伪造 | `check_profile_forgery` | `CFT.PROFILE_FORGERY_UNCHECKED` | `CFT.PROFILE_FORGERY_CHECKED` |
| A7 公开套件可game | `check_public_suite` | `CFT.PUBLIC_SUITE_TRUSTED` | `CFT.PUBLIC_SUITE_GAMEABILITY` |

- 入参：真 bool + 受控枚举 `certifiable_claimed`（yes/no/partial）；字面串、整数伪装、`partial` 一律 `CFT.INVALID_INPUT`。
- 四值边界六字段固定；flag `CFT_SCORED` / `CFT_PROBE_SCORED`，不自封 GREEN，无 `all_passed`。

**验证**：AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 14/14；`tests/test_certifiability_probe_20261203.py` 与 authorization_drift / gate_evidence / honesty_bug 零回归全绿。

## 4. RD-3 沉淀（实验层不代码化）

- r≥0.986/0.949/0.960、30 实验、0.030-0.143 等属实验层数字，不映射本仓判定。
- 洞察沉淀：
  - 安全章程须测行为信念差（belief-claim gap），不能只信声明——呼应 `authorization_drift` 条件遵守、`honesty_bug` 声明范围；
  - 行为信念须主动黑盒探测，被动监控无法 tomography——呼应 `monitorability` monitorability 须测、`in_situ_monitor`；
  - 测量通道须用已知 foil 校准 verdict（sensitivity/FP）——呼应 `instrument_calibration` 已知构造对照、`monitor_calibration` 校准；
  - 可测不等于可认证，认证越界须显式拒绝——呼应 `gate_evidence` 门控局限、`claim_rigor` 口径诚实；
  - 证书不可组合须查，多证书叠加不自动增强保证——呼应 `gate_evidence` 评测器选择、`benchmark_claim`；
  - profile 可伪造须查防伪——呼应 `deception_cue` 欺骗线索、`selfmod_poison` 信任根；
  - 公开套件可 game 须披露——呼应 `goodhart_internalization` 代理 gaming、`ranking_integrity` 提名利用。

## 5. 不变项

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
