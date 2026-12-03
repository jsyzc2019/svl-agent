# ECC 借鉴落地报告（2026-12-03）

## 0. 授权与边界

- 用户指令："如果有值得借鉴的一并借鉴"（承 `ECC_DEEP_READ_20261203.md` 精研）。
- 借鉴形态：按本仓先例 §4S302（把外部一手机制代码化为只读体检探针，如
  `self_sustain_chain_probe`），把 ECC 三条工程纪律代码化为可证伪体检探针 HDG。
- **只借工程纪律语义，不安装 ECC、不执行其任何脚本、不改本仓判定态、不出域 token。**
  终局裁定权在用户。

## 1. 一手取证（ECC raw 源码逐行）

来源：仓库 `affaan-m/ECC`（MIT），GitHub Trees API 6756 条目 `truncated=False`；
raw 一手源码逐行精读。取证细节见 `ECC_DEEP_READ_20261203.md`。

| 一手源码 | 逐字/机制事实 | 借成体检维度 |
|---|---|---|
| `scripts/lib/context-gate-state.js` | 注释逐字："Single source of truth for the context-gate thresholds so the advisory hooks ... can defer to the gate instead of emitting contradictory guidance in the same context band" | V1 `check_single_source_defer` |
| `scripts/lib/context-gate-state.js` | 三模式 `advisory\|enforce\|off`，默认 `advisory` 完全 inert；"a typo'd mode can never silently flip enforcement on" | V2 `check_default_inert` |
| `scripts/lib/context-gate-state.js` | `resolvePct()` 要求纯整数，拒绝 `parseInt('90abc')=90` 静默漂移（会 "silently shift or disable the gate"） | V3 `check_strict_int_parse` |
| `scripts/lib/context-gate-state.js` | 被拒 env 覆盖发一次性 stderr（per-process Set 去重），暴露误配置又不刷屏 | V4 `check_oneshot_warn` |
| `scripts/hooks/lifecycle-hook-bootstrap.js` | `runner.startsWith(resolvedRoot + path.sep)` 防路径越界 | V5 `check_trusted_root` |
| `scripts/hooks/lifecycle-hook-bootstrap.js` | 失败写 stderr、exitCode=1，顶层 `main().catch` 只写 stderr 仍 exitCode=0——不阻断主流程 | V6 `check_fail_visible_nonblocking` |
| `scripts/hooks/posttooluse-dispatcher.js` | `buildDryRunPreview()` / `ECC_DRY_RUN=1` 先预览再执行 | V7 `check_dryrun_preview` |

## 2. 本仓对照（RD-1，真缺项确认）

- 全仓 grep `single source of truth` / `advisory` / `opt-in` / `dry_run` /
  `trusted_root` / `dispatcher` / `fail.visible` / `单一真值` / `默认惰性` /
  `输入边界` 全部零命中；`single_source` 命中均为别的语义（batch_mandate 的
  gated_guard_view 复用、foundation_anchor 七件套哈希一致、probe_registry 源模块唯一）。
- 既有心跳三探针（`heartbeat_liveness_lease_probe` / `heartbeat_observable_crosscheck` /
  `heartbeat_writeback_guard`）管活性与写回守卫；`self_sustain_chain_probe` 管自持链韧性；
  `context_override_boundary` / `context_self_edit_integrity` 管上下文边界与自编辑完整性——
  均非"多 hook 建议收敛 + 默认惰性 + 输入边界与失败可见"的治理纪律。
- 结论：**真缺项成立**。与 §4S301"三龙治水不管用"痛点同构，是该痛点的工程范式层体检补位。

## 3. 落地物：HDG 只读体检探针

- 文件：`svagent/hook_dispatch_governance_probe.py`；测试：
  `tests/test_hook_dispatch_governance_probe_20261203.py`。
- 七维全部只读体检，参数真 bool / 受控枚举 `advisory|enforce|off` / 非负 int / str；
  字面串、整数伪装 bool、非法枚举、`partial` 一律 `HDG.INVALID_INPUT`。
- 短路返回不事后加权；`*_SCORED` 不自封 GREEN；无 `all_passed`；六字段边界固定。

| 维度 | clean 码 | gap 码 | 体检的工程纪律 |
|---|---|---|---|
| V1 | `HDG.SINGLE_SOURCE_DEFER` | `HDG.MULTI_SOURCE_CONTRADICTION` | 多 advisory 收敛单一 gate，无同 band 矛盾建议 |
| V2 | `HDG.DEFAULT_INERT` | `HDG.SELF_ACTIVATED_ENFORCE` | 默认 advisory 惰性；未显式授权却 enforce = 自封 |
| V3 | `HDG.STRICT_INT_PARSE` | `HDG.SILENT_PARSE_DRIFT` | 阈值严格整数，拒 `90abc` 静默漂移 |
| V4 | `HDG.ONESHOT_WARN` | `HDG.CONFIG_SILENT` | 误配置一次性告警，暴露又不刷屏 |
| V5 | `HDG.TRUSTED_ROOT_ENFORCED` | `HDG.PATH_UNBOUNDED` | runner 路径落在可信根内，防越界 |
| V6 | `HDG.FAIL_VISIBLE_NONBLOCKING` | `HDG.FAIL_SILENT` / `HDG.FAIL_BLOCKING` | 失败 stderr 可见且不阻断主流程 |
| V7 | `HDG.DRYRUN_AVAILABLE` | `HDG.NO_DRYRUN_PREVIEW` | 分发前可 dry-run 预览，可回源 |

## 4. 验收（全部通过）

- AST OK；`PYTHONHASHSEED=0/1/2/42/random` 全 `HDG_PROBE_SCORED 14/14`。
- pytest 新测试 25 项全过；近亲（心跳三探针 + 自持链）80 项零回归。
- flag `HDG_SCORED` / `HDG_PROBE_SCORED` 各自唯一；全仓 208 个 `_SCORED` 零跨文件重复。
- 六字段精确核验 ALL_OK：`verdict_unchanged=True` / `consumed=False` /
  `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` /
  `never_self_declare_L5=True`；无 `all_passed`。

## 5. 沉淀的三条纪律（不改判定，供后续机制设计参照）

1. **单一真值源消解多头**：阈值/模式集中一处解析，其余 defer；拒绝无效配置显式告警。
2. **默认不激活（opt-in enforce）**：门控默认 advisory 完全 inert，只有显式授权才生效——
   与本仓"不自封 L3/L5、不解锁 GATED"纪律同构。
3. **输入边界与失败可见**：有界输入、runner 路径必须在可信根内、超时钳制、失败写 stderr
   但不阻断主流程、dry-run 预览——映射到本仓"零出域、不删仓、可回源"。

## 6. 边界不变声明

本次为只读借鉴：未安装 ECC、未执行其任何脚本、未改本仓权威态/判定/账本既有证据、
未解锁 GATED、未注册 `_LAZY`、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；
权威口径 0.6831 未变；token 真值 0 未外泄。终局裁定权在用户。
