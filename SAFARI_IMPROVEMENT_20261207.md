# Safari 三轮试水改进（R4–R6）· 补齐"入口"三契约（2026-12-07）

> 用户"根据最近三轮试水结果改进"。R4（特异性 1.000）/R5（填表可操纵+vacuous pass）/R6（灵敏度 1.000+判据检索缺失）三轮共同元结论：**判据族分类能力已完整（双向 1.000），瓶颈全集中在入口**——证据映射、找对口判据、自动发现缺陷。本轮按纪律新增三个只读探针补入口契约，**不碰判定/门禁/权威态/既有判据源码**。

---

## 0. 固定六字段边界（三探针全程遵守）

`verdict_unchanged=true` / `consumed=false` / `is_gate_verdict=false` / `ambient_still_zero=true` / `enters_verdict=false` / `never_self_declare_L5=true`。

三探针均为纯只读声明自洽体检，**不承诺真有检索/映射/检测服务在跑**（KB-META01 存在≠有效性）；不注册进 `_LAZY`、不定义 `live_regression`（用 `live_shots`）、盲区计数不变、不自封 GREEN（flag 仅 `*_PROBE_SCORED`）。

## 1. 严格去重与边界（prereg 先锁）

prereg `prereg_safari_improvement_20261207.json`，SHA256 `7c577520ccb92174…`，严格先于实现锁定三个探针的命题/契约/验收。全仓 grep 严格去重确认三缺陷真空缺：
- **判据检索**：`find_probe/inspect.signature` 用于判据发现零命中，`_LAZY` 只是类名注册表。
- **证据参数映射**：`criterion_schema_gate` 判"判据声明枚举/类型"，非"某次调用参数是否忠实映射证据"。
- **恒定放行**：`verifier_collapse_probe` 判论文里的 verifier，非判据函数自身的 vacuous-pass。

**不可变**：判定三值/门禁/权威态字节 `5f7a2584`/冻结哈希 `b7a34ffd95bb`/宪法锁/既有判据源码（含 `check_heldout_plus_attribution` 的 R5 盲区行为）一字未改。

## 2. 三个新探针

| 探针 | 源文件 | 来源缺陷 | 四类契约 |
|---|---|---|---|
| **PDG** `PDG_*` | `svagent/probe_discovery_gate.py`（143 行） | R6 A2：有对口判据 `check_silent_failure_honesty` 却没找到 | ①类别→判据有索引 ②最对口判据可达（非只找通用） ③签名可检索 ④漏检有专属码 |
| **EPF** `EPF_*` | `svagent/evidence_param_fidelity_gate.py`（142 行） | R5：填表裁判撒谎参数 6/6 翻转放行 | ①参数来自证据映射 ②映射可追溯（锚点） ③未映射显式 flag ④审计轨迹可复核 |
| **VPG** `VPG_*` | `svagent/vacuous_pass_gate.py`（143 行） | R5 P3：`check_heldout_plus_attribution(False,False)` 仍放行 | ①有自身 vacuity 检测契约 ②无证据不放行 ③恒定放行有专属码 ④翻转样本可回溯 |

每个探针 4 个 `check_*` 函数，受控枚举 `mode` + 真 bool，字面串/整数伪装→`*.INVALID_INPUT`，`blocked_at` 短路。三探针 selfcheck 各 **18/18**，live_shots 全绿。

## 3. 测试与验收

- 新增 `tests/test_safari_fieldtest_improvement_20261207.py`（304 行）：三探针 clean 态、逐类违规注入（每类 3 变体）、字面串/整数伪装、六字段固定、flag 不自封、不进 `_LAZY`、中文锚点、prereg SHA 回读、基线不变、既有盲区判据未被偷改。专项 **65 passed**。
- 全量 `pytest`：新增测试后无失败（验收数字见推送前终检）。
- 不变量复核：冻结哈希 `b7a34ffd95bb`、权威态 `5f7a2584`、自检 `LIVE_SELFCHECK_GREEN` 100/94/6、盲区 98/98/98、`_LAZY=279` 全部不变。

## 4. 诚实边界

1. 三探针是**声明自洽体检**不是能力证明——它们判"判据族是否声明了入口契约"，不保证真有服务在跑，也不修既有盲区。
2. `check_heldout_plus_attribution(False,False)→GOOD` 的 R5 恒定放行盲区**本轮刻意不改**（测试 `test_existing_bad_probe_untouched` 锁定其真实行为），改既有判据需另立授权与预注册。
3. 本轮价值定位：把三轮试水"瓶颈在入口"的定性结论，落成三个可执行的入口契约探针，供后续判据调用/检索时对齐；终局裁定权在用户。

---

生成时间：2026-12-07 08:45 GMT+8 ｜ prereg SHA256 `7c577520ccb92174b578ba8a4c42b72b755a1994669f23ed94b680fd0110a306`
