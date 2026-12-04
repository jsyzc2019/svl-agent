# 外部审计发现合并整改报告（2026-12-04）

## 1. 背景与范围

2026-12-04，用户通报异家模型审计报告（`jsyzc2019/svl-agent 独立审计报告`，2026-11-27 远程静态审阅）。经一手取证核查，该报告 6 项发现与本仓同日生产级审计（§4S473）高度交叉印证。用户裁定「按合并整改来做」，本轮对两家一致命中的四项阻断级缺口 F2/F3/F4/F5 实施真修复。

**处理纪律**：一手取证 → 对照本仓 → 真缺项才代码化 → 不自动采信外部身份 → 未授权不推送 GitHub。

## 2. 发现与修复

### F2 — 取证证据源无锁放行（Critical/High）

**外部指控**：取证入口在证据源无哈希锁记录时仍继续裁决，「核心预注册锁有效」≠「本次证据已锁定」。

**一手取证发现的真根因（两层）**：

1. `verify_sources` 只扫根层 `*.sha256`，漏掉 `downloads/ALL_SHA256.txt` 与 `manifest.json` 里的 `{path, sha256}` 条目——锁实际存在却被误判为 `unlocked`（假阴性）。
2. `_require_chain` 对真正的 `unlocked` 只标注不阻断；且除主 `forensic_gates.py` 外，另有 10 个 `forensic_gates_ext*.py` 各自有独立 `_require_chain`，同为无锁放行（外部报告未点名的扩展后门）。

**修复**：

- `svagent/evidence_chain.py`：新增 `_collect_source_locks` 递归收集三类锁（`*.sha256`、`*SHA256.txt`、`manifest.json` 的 sha256 字段），按 basename 建索引。
- `svagent/forensic_gates.py` + 10 个 `forensic_gates_ext*.py`：`_require_chain` 对 `unlocked` **默认拒判**（`ChainIntegrityError`）；仅调用方显式 `allow_unlocked_sources=True` 才降级放行，且产物写 `chain_honesty` 标注「不具备完整链完整性保证」。
- 三个主 `adjudicate_*` 与 10 个 ext `adjudicate_*` 加参数透传；`live_regression` 与 honesty 测试中用临时构造文本测裁决逻辑的调用，显式声明降级（生产路径仍强制锁校验）。

**验证**：默认三源（criterion/verification/proof）与 10 个 ext 默认源全部已锁且匹配、裁决不受影响；无锁临时源默认拒判、显式降级放行且标注、篡改仍拒判。

### F3 — wheel 缺运行数据、CLI 缺数据静默空跑（Critical）

**外部指控**：`pyproject.toml` 只打包 `svagent`，`audit_*` 证据目录未纳入分发；CLI 靠安装后包位置上级目录定位仓库根，wheel 安装后找不到审计输入。

**修复**：

- `pyproject.toml`：新增 `[tool.setuptools.data-files]`，将 `financials.json`、`knowledge_base_store.json`（约 1.8MB）随 wheel 安装到 `share/svl-agent/data/`。`audit_*` 历史证据档案体积大（全仓 112MB），不纳入 wheel。
- `svagent/cli.py`：新增 `_resolve_root()`（优先 `SVL_REPO_ROOT` 环境变量）+ `_require_data()`；`adjudicate`/`chain`/`bridge` 三入口接入。安装态缺证据目录时明确 `FileNotFoundError` 并指引设置 `SVL_REPO_ROOT`，不再静默产出空裁决。

**验证**：wheel 271 条目含两个数据文件；干净 venv 不设根时明确报错并给指引，设 `SVL_REPO_ROOT=/workspace` 后 `chain` 正常输出。

### F4 — 声明的 CI 工作流不存在（Critical）

**外部指控**：仓库地图提到 `ci.yml`，实际只有心跳/attest/recompute 三个工作流，PR/push 无全量测试门禁。

**修复**：新增 `.github/workflows/ci.yml`：PR + push main 触发，`permissions: contents: read` 最小权限，装 `.[dev,network]`，AST 解析全模块、全量 pytest、chain 只读冒烟、wheel 构建 + 数据文件存在性检查；失败即门槛，只读不推送。

### F5 — 零依赖声明但财报模块硬导入 requests（High）

**外部指控**：`dependencies=[]`，但 `finance_fetch.py` 顶层 `import requests`，干净环境整模块不可用。

**修复**：

- `svagent/finance_fetch.py`：删除顶层 `import requests`，改在 `_fetch()` 内延迟导入，缺依赖时明确 `RuntimeError` 指引 `pip install 'svl-agent[network]'`。
- `pyproject.toml`：`dependencies=[]` 保持离线零依赖；新增 `[network]` 可选依赖 `requests>=2.28`。

**验证**：干净 venv 无 requests 仍能导入 `finance_fetch`/`finance_audit`；调联网函数才明确报错。

## 3. 过程中的额外发现

1. **构建产物污染工作区**：在 `/workspace` 原地构建 wheel 生成 `build/`、`*.egg-info/`，其中复制的 `boundary_attestation.py` 含扫描器反例字面，被 R2 token 零字面扫描命中，导致 selfcheck 短暂转 RED。清理后可恢复。CI 用临时 runner 无此问题；本地构建须注意清理。
2. **账本 append-only 与 token 零字面红线的冲突**：账本描述若含敏感字面模式会自破红线。本轮对账本一处字面就地脱敏（红线优先于 append-only 字面不变，未删行未改语义），并留痕 §4S477。

## 4. 验证结果

| 项目 | 结果 |
|---|---|
| 新增整改回归测试 | 9 项全过 |
| 主入口 + 10 ext F2 语义 | 默认源全通过、无锁默认拒判、显式降级标注、篡改拒判 |
| 此前失败的相关测试（含 652 项批次） | 全过 |
| 干净 venv 离线导入 + CLI 缺数据报错 | 通过 |
| wheel 打包数据文件 | 271 条目，含 financials.json + KB |
| selfcheck | `LIVE_SELFCHECK_GREEN`；token 敏感字面 0 命中 |
| 全量测试 | 6391 收集 / **6389 passed / 2 failed** |

### 关于 2 项失败的说明（非本次引入）

全量测试 2 项失败均在 `tests/test_compounding_archive_view_20261201.py`，属**历史冻结快照未同步**，与本次 F2/F3/F4/F5 整改无关：

- `test_21_frozen_core_bytes_unchanged`：冻结期望 `mechanism_selfcheck.py` 的 sha8 为 `dc37d311`，实际 `0c350220`。该文件本轮**未修改**，是更早裁定变更后冻结值未同步（审计 §4S473 基线即记录此失败）。
- `test_11_stale_detected_real`：stale 检测期望账本 `max_passed=2845`，实际账本历史记录含 `6381`。

本次新增 9 项整改测试使收集数从审计基线 6382 增至 6391；失败数从 1 增至 2，是账本记录数字触发该历史 stale 检测的连锁效应。修改冻结基准/账本历史数字属于测试维护语义变更，**未擅自改动**，需用户裁定是否同步。

## 5. 改动文件（28 个）

- 核心：`pyproject.toml`、`svagent/evidence_chain.py`、`svagent/forensic_gates.py`、`svagent/cli.py`、`svagent/finance_fetch.py`、`.github/workflows/ci.yml`
- 扩展取证：`svagent/forensic_gates_ext.py` 及 ext2–ext10（10 个）
- 测试：`tests/test_audit_external_findings_fix_20261204.py`（新增）、`tests/test_forensic_gates.py`、10 个 `test_*_honesty.py`

## 6. 边界声明

本轮仅整改 F2/F3/F4/F5，未改权威口径 0.6831、未进判定、未自封等级、未解锁 GATED、未注册 `_LAZY`、未开 WMA、未删仓；token 真值保持 0；账本既有证据仅追加（一处红线脱敏例外已留痕）；**未推送 GitHub，终局裁定权在用户**。
