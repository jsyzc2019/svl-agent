# 综合立项书：治理闭环 finalize + 心跳实质动作 + HL/Infra/真 RSI 机制落地（§4S811–§4S813）

> 立项时间：2026-12-26 22:44 GMT+8 起，完成于 2026-12-26 23:xx GMT+8。
> 用户授权原文：「两项在完成以下任务后，一并综合立项。请深度研究并借鉴落地两篇文章的思想和方法，要不折不扣和本Agent消融、接线和上线」。
> 性质：**综合立项（CHARTER）**，把已完成的 ① §4S811 历史提案只读回放治理、② §4S812 治理闭环推进到 finalize 与 Safari 修复、③ §4S813 两篇文章机制化消融/接线/上线 三项并入同一治理闭环视图。立项≠翻 verdict、≠自封等级、≠自动采纳历史提案。
> 分析前锁：`audit_heuristic_infra_rsi_20261226/prereg.json`（captured_at `2026-12-26T14:50:08Z`，anchors_sha8 `a1572026`，61 锚点逐字唯一命中，零豁免）；另两项前锁见 `audit_governance_replay_finalize_20261226/prereg.json` 与 `audit_safari_signal_masking_fix_20261226/prereg.json`（`b30aa3d3`）。

## 1. 三项合并的闭环结构

| 项 | 已落地事实（一手源） | 核心机制 | 验收 |
|---|---|---|---|
| ① §4S811 历史提案只读回放治理 | `GOVERNANCE_REPLAY_FINALIZE_20261226.md`、`audit_governance_replay_finalize_20261226/` | `tools/evolution_governance.py` 增 `historical_lock_status` / `replay_historical_proposals` / `adjudicate_historical_replay` / `governance_closeout` / `governance_sync_closeout` / `governance_invariants`；212 条全 `REALIZED_IN_KB`、`DRIFTED_MECHANISM=0`、`auto_accepted=True` 0 行 | 21 守卫；`FINALIZE_ALL_OK`；60/60 锚点全绿；既有 prereg 锁 `96a778a2e5690698` 字节未动 |
| ② §4S812 治理闭环 finalize + Safari 修复 | `SAFARI_SIGNAL_MASKING_20261226.md`、`audit_safari_signal_masking_fix_20261226/` | `tools/evolution_cycle.py` `finalize` 双段式治理前置硬守卫 + 验收后 `SYNC_CLOSEOUT`；`tools/heartbeat_evolution.py::safari_once` 全候选逐条判重 + 事实确定性 `fact_ts` + 候选级 `signal_sha` + 标签级严格锚点 | 9 守卫；`all_ok=true`；稳态幂等 228→231→233→233→233；全量 13013 passed |
| ③ §4S813 两篇文章机制化消融/接线/上线 | `HEURISTIC_INFRA_RSI_BORROWING_20261226.md`、`audit_heuristic_infra_rsi_20261226/` | `tools/heuristic_infra_evolution.py`；接线到 `heartbeat_evolution.py`（评判前移 + HL/Infra/RSI 事件流）与 `evolution_cycle.py::accept`（只读姿态核验） | 20 守卫；消融 `DEGRADES`（6/6 机制 + 4/4 接线）；幂等 rerun_appended=0；六字段守恒 |

## 2. 两篇文章的思想抽取与不折扣映射

### A. Beating Neural Nets with Code（2026-12-24）
- **Heuristic Learning**：一次更新由任意形式的智能直接改 policy 代码；`action = policy(obs, step)` 只读公开观测与步数、可记历史、不读 `env` 内部、不调 NN、运行时 0 token → `hl_policy_contract`（AST 自审 + 公开观测白名单 + 0 token / 0 NN 调用）。
- **极简标量反馈 + 盲选**：围棋每轮只给 3 个胜率，不给棋谱；ImageNet 每轮 4 会话改同一 seed、开发集 16,000 图排名、平局字典序、选择后才释放 20,000 张训练图 → `hl_blind_select`（dev 13 例极简标量排名，选择后释放 held-out 9 例复核；SHA-256 绑定策略源码）。
- **reflex = 智能缓存**：把昂贵搜索结论固化为表/规则，下次直接反射 → `reflex_cache_get/put`（键含 `source_digest` + `contract_version`，源码/契约变即失效，命中仍跑冻结反例回放）。
- **谱系与独立复算**：`lineage.csv` 以 SHA-256 绑定代码与权重，`verify.py`/`replay.py` 独立重算，未完/争议计分母 → `handoff_bundle.handoff_lineage_sha256` + `verify_audit` / `accept` 既有独立复核链。

### B. 做训练其实是做数据，做数据其实是做 Infra（2026-12-22）
- **缩短 feedback 周期 / 评判前移 / 优质轨迹续跑** → `preflight_before_action`（动作前只读确定性预检）+ 既有失败不消耗配额与跨夜幂等重试。
- **事实 > 经验；能确定性验证的绝不用 LLM 判断** → `hl_policy_contract` 禁 `llm_judge_flag` 与关键词式策略，`four_layer_eval` L4 检 `LLM_JUDGE_OVER_DETERMINISTIC`，`llm_judge_mode` 消融实证逃逸。
- **四层评测** → `four_layer_eval`：L1 题/样本覆盖与防作弊、L2 评测器确定/超时/隔离、L3 固定口径跨版本可比、L4 **轨迹质量层**（直接编译 §4S811/§4S812 真实踩过的墙钟幂等漂移、候选遮蔽、无界增长、脏上下文四类缺陷）。
- **轮间显式交接 + 清空脏上下文 + 三合取替换 + 破坏性重构** → `handoff_bundle`（只传冻结最佳策略 SHA + 极简标量 + 预算）、`best_baseline_replace`（反例全过 ∧ 零退化 ∧ 实测改善）、`destructive_reframe_trigger`（连续 3 轮无改善/退化 → 提案，不自动改生产判据）。
- **真 RSI 三标准** → `rsi_meta_contract`：M1 改进者本身被改进（同起点 + 匹配预算的 meta-level 对照，不把输出改善冒充改进者变强）；M2 验证器引导层可共进化但独立底线哈希 `BOTTOM_LINE_TAMPER` 不可自改；M3 只接受真实环境长程反馈，合成/自报如实标 `INSUFFICIENT_REAL_FEEDBACK`。

**聚优元原则（HL-META-INVARIANT）**：两篇文章在「改进机制本身必须能变强，且独立正确性底线绝不能被自改放水」上收敛——纯代码策略可演化 + 独立验证底线不可自改，二者必须同时成立；缺前者是 Self-Training，缺后者是刷榜 Hack。

## 3. 消融实证（唯一变量、临时副本）

`audit_heuristic_infra_rsi_20261226/ablation_runner.py` 真跑输出 `ablation_result.json`（结论 `DEGRADES`）：

| 唯一变量（ablation） | 判别力探针 | 结果 |
|---|---|---|
| `no_blind_select` | `winner_heldout_correct` | degrades（盲选盲排名失效） |
| `no_reflex_cache` | `cache_hit` | degrades（反馈周期成本退化） |
| `no_trajectory_layer` | `trajectory_defects_caught` | degrades（3 类真实轨迹缺陷全逃逸） |
| `no_handoff_gate` | `bad_baseline_rejected` | degrades（退化基线被错误替换） |
| `no_rsi_meta` | `bottom_line_tamper_named` | degrades（底线自改不再被命名拒绝） |
| `llm_judge_mode` | `deterministic_reject` | degrades（关键词/LLM 判断放行违规） |

接线消融（同一真实缺陷样本，唯一变量=是否接入 L4）：4/4 `degrades`；真实心跳 `criterion_improve_once` 接线后产出 5 条 HL 事件，二次运行 `rerun_appended=0`，六字段违例 0。

判据自咬实录（全为改实现/改锚点/改探针，零放宽）：① 首轮 5 条锚点非唯一→改锚点；② dev 缺「缓存命中但底层失效」样本致 `reflex_only` 侥幸胜出→增 c13/h09；③ `no_rsi_meta` 用 `all_ok` 布尔混淆「明确拒绝」与「未评估」→改探针 `bottom_line_tamper_named`；④ 消融结论键 `verdict` 与治理六字段 `verdict` 展开冲突→改名 `ablation_verdict`；⑤ 字面串 `"environ"` 误伤 `"environment_long_horizon"`→改 AST 级精确检查。

## 4. 边界与未裁定项（终裁权在用户）

- 冻结五件套 `b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd` 零漂移；判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与六字段零漂移；`kernel.py` 一字未改，内核不联网不 spawn；不编译门禁、不注册 `_LAZY`、不进 verdict、不 consumed、不自封 L3/L5。
- 两篇正文证据层级：用户给定 URL 的 WebFetch 正文提取（原始 HTML 直连超时/反爬 650B，如实标注，不冒充原始 HTML 字节）；publisher 自报数字（16/16、52/58、66.0%、75% 等）**只作方法动机，不吸收为本仓能力证据**。
- 212 条历史提案的采纳/淘汰、E1 双闸门阈值 X/Y、workflow 凭证 scope 均**未裁定**，本立项不代为裁定。
- 后续（需逐项裁定）：把 HL 策略谱系接入真实跨夜 held-out 独立复核曲线；对 `meta_level_gain` 做同起点匹配预算的真实消融；将 `four_layer_eval` L4 的防 hack 判据与 E1 冻结集对接。

## 5. 综合立项验收清单

1. 三项各自 prereg 前锁与锚点全绿、判据自咬留痕完整；
2. 20 项新机制守卫 + 既有心跳/治理/进化周期守卫零回归；
3. 消融实证 `DEGRADES` 且仅在临时副本；
4. 接线后真实心跳动作幂等、六字段守恒、治理台账 `ablation_conclusion_leak=[]`；
5. 全量 pytest + manifest verify + 双闸门推送 + 推后独立回源全绿；
6. 账本 append-only §4S813，WORK_ITEMS / PUSH_POLICY 同步。

## §4S815 增补：M1 真实驱动收口

上文「需逐项裁定」中的「对 `meta_level_gain` 做同起点匹配预算的真实消融」已按用户「按①②③④把 meta_level_gain 改成真实驱动」裁定落地：`tools/meta_improver_pair.py` 只读回放真实跨夜台账派生 P1–P5 与 `improver_heldout_delta`，`rsi_meta_contract` 取消裸布尔自封，心跳记录 11 项配对字段，真实台账首次出现 HL 事件流与 `RSI_META_CONTRACT`。M2 底线哈希不可自改、M3 仅真实长程反馈不变；终裁权在用户。详见 `META_LEVEL_GAIN_REAL_DRIVE_20261226.md`。
