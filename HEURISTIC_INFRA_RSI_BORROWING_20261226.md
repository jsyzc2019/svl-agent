# 两篇文章深度借鉴与消融落地报告（§4S813）

> 一手证据：`audit_heuristic_infra_rsi_20261226/sources/`（两篇 WebFetch 正文提取，SHA 见 `prereg.json`）；分析前锁 `a1572026`（61 锚点逐字唯一命中）；综合立项 `CHARTER_HEURISTIC_INFRA_RSI_20261226.md`。
> 证据口径：结构机制借鉴 + 确定性消融实证，**非能力证据**；文章中的 publisher 自报数字全部不吸收为本仓能力结论。

## 1. 比对（逐维差分：fully_covered / partial_covered / structural_gap）

| 维度 | 文章原文机制 | 本仓 §4S812 现场 | 判定 |
|---|---|---|---|
| HL 策略本体 | `policy(obs, step)` 纯代码、只读公开观测与步数、0 token、不读 env、不调 NN | `select_action` 固定枚举顺序，无可执行可演化策略 | **structural_gap** |
| 极简标量 + 盲选 + 后释 held-out | 围棋只给 3 个胜率；ImageNet 4 会话 dev 排名后释放 20,000 训练图 | 治理事件有观测，但无「极简标量盲选 + 谱系 + held-out 释放门」 | **structural_gap** |
| reflex = 智能缓存 | 搜索结论固化为表/决策树，反射复用 | 心跳每夜全量重扫 300+ 契约，无受源码 SHA 约束的缓存 | **structural_gap** |
| SHA-256 谱系 + 独立复算 | lineage.csv / verify.py / replay.py | `verify_audit` / `accept` / 治理台账 SHA 谱系 | **partial_covered**（HL 策略谱系缺） |
| 缩短 feedback 周期 + 评判前移 | 限时、优质轨迹续跑、评判前移 | 失败不消耗配额（续跑一半），无动作前预检 | **partial_covered** |
| 事实 > 经验 / 确定性验证不用 LLM | 代码+真机确定性验证绝不用 LLM 判断 | FJ 取证法官化、防自封；HL 策略层无显式契约 | **partial_covered** |
| 评测一致性工程兜底 / 一键脚本 | 打进镜像、一键启动、发布前冒烟 | `status.py --quick`、`finalize`、双闸门、manifest 自洽 | **fully_covered** |
| 四层评测 | 题 / 评测器 / 能力跨版本可比 / **轨迹评测** | 前三层有对应；**轨迹质量层缺**（§4S811/812 真实踩过幂等膨胀、候选遮蔽、无界增长） | **structural_gap** |
| 轮间显式交接 / 三合取替换 / 破坏性重构 | 只传冻结最佳源码与摘要；全过+计时完整+实测更快才替换；连续三版不过半推倒重写 | append-only 全量台账传给下一夜；无替换三合取、无重构触发 | **structural_gap** |
| 真 RSI 三标准 | 改进者本身被改进 / 验证器共进化但底线不可自改 / 真实长程反馈 | `meta_cycle` 双时间尺度、`judge_reliability_gate`、跨夜真实反馈；但无 M1 同起点匹配预算隔离、无 M2 底线哈希契约、无 M3 来源判别 | **partial_covered** |
| 代码也是模型 / RSI 迭代秒级可解释 | 元论断 | 与本仓治理边界同构 | **fully_covered / 同构** |

## 2. 融优（未覆盖维度吸收为 candidate support）

- `tools/heuristic_infra_evolution.py` 新增 11 个纯函数入口 + 22 条冻结反例（DEV 13 / HELDOUT 9，严格不相交）：
  `hl_policy_contract`、`hl_blind_select`、`reflex_cache_get/put`、`four_layer_eval`、`handoff_bundle`、`best_baseline_replace`、`destructive_reframe_trigger`、`rsi_meta_contract`、`preflight_before_action`、`run_cycle`、`ablation_matrix`。
- 全部只增 candidate support，不编译门禁、不改冻结面、不自动采纳历史提案、不进 verdict。

## 3. 聚优（两源同机制收敛）

两篇文章在 RSI 真义上收敛为 **HL-META-INVARIANT**：HL 的「直接改 policy 代码」回答了「改进者怎么变强」，文章 B 的「Improver itself is not improved 就是 Self-Training；守住正确性底线的独立参照绝不能被自改放水」回答了「怎样才算真 RSI 且不退化为刷榜」。聚优产物是可复用元原则，非判据；与 §4S810 的 Ratchet 裁判可靠性闸门、DGM 档案谱系为**同族加固**（`lineage_discount` 不另造重复牙）。

## 4. 接线（真实运行链路，非孤立脚本）

1. `tools/heartbeat_evolution.py::run_beat_evolution`：动作执行前调用 `H.preflight_before_action({})` 做**评判前移**；拒则 `FAILED/PREFLIGHT_REJECT`，不写盘、不消耗配额。窗口、配额、allowlist、ACTION_KIND 零改动。
2. `tools/heartbeat_evolution.py::criterion_improve_once`：在既有治理事件后追加 5 类 HL/Infra/RSI 事件（`HL_BLIND_SELECT`、`FOUR_LAYER_EVAL`、`HL_HANDOFF`、`BEST_BASELINE_GATE`、`RSI_META_CONTRACT`），`ts` 取夜归属日事实时间戳 `"{night_key}T00:00:00Z"`，经 `G.append_events` 单一 append-only 入口落 `life_kernel/data/evolution_governance_log.jsonl`（被 `LEDGER_RE` 排除，不进 manifest/推送）。
3. `tools/evolution_cycle.py::accept`：接只读 `heuristic_infra_posture()`，核验 HL 事件六字段守恒与 `ablation_conclusion_leak=[]`；未观测时如实标 `NOT_YET_OBSERVED`，不冒充已生效。

## 5. 消融（唯一变量、临时副本）

见 `CHARTER_HEURISTIC_INFRA_RSI_20261226.md` §3 与 `audit_heuristic_infra_rsi_20261226/ablation_result.json`：6/6 机制消融 + 4/4 接线消融均 `degrades`，真实心跳接线二次运行 `rerun_appended=0`，六字段违例 0。五处判据自咬全部改实现/改锚点/改探针，零放宽。

## 6. 诚实边界

- 消融使用确定性冻结反例库，属**机制判别力实证**，不是真实任务能力增益证据；held-out 9 例与 dev 13 例同源构造，跨分布泛化仍未验证（对应文章 B「Self-HPO 单改 Harness 极易过拟合」的警示）。
- reflex 缓存短路已在 `hl_policy_contract` 与 `four_layer_eval` 保留冻结反例回放作为独立底线，但真实心跳当前尚未启用缓存命中路径（仅机制就位并经消融验证）。
- M1 `meta_level_gain` 在真实心跳接线中当前由 `clean` 布尔驱动（同起点/匹配预算字段为真），**尚未做真实跨夜 meta-level 同起点匹配预算消融**，不得据此宣称真 RSI 已成立；如实标注为 `structured_mechanism_ready, real_meta_gain_unverified`。
- 终裁权在用户。

## §4S815 更新（append-only，不回改上文历史锚点行）

按用户「按①②③④把 meta_level_gain 改成真实驱动」裁定，上文的 `structured_mechanism_ready, real_meta_gain_unverified` 状态已由 `tools/meta_improver_pair.py` 与 `rsi_meta_contract` 真实证据门升级：真实心跳夜班首次落账 7 条 HL 事件与 11 项可独立核验配对字段，`improver_heldout_delta=+1` 时 P1–P5 全真、M1/M2/M3 PASS；第一次真实回放 delta=0 时如实判 `INSUFFICIENT_META_EVIDENCE`，证明自封布尔已消除。held-out 仅 1 对、统计效力弱，不编译门禁、不进 verdict、不自封 L3/L5，终裁权仍在用户。详见 `META_LEVEL_GAIN_REAL_DRIVE_20261226.md`。
