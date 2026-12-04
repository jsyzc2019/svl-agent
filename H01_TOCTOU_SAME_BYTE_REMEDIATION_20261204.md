# H-01 验读同源 TOCTOU 整改报告（2026-12-04）

## 1. 范围与结论

审计 H-01 列出四个子项：manifest 漏项、路径穿越、无锁证据放行、验读同源 TOCTOU。
本轮按用户 2026-12-04 18:11 指令，**只推进验读同源 TOCTOU**。

| 子项 | 状态 | 说明 |
|---|---|---|
| manifest 漏项 | 已修（F2 批次） | `verify_sources()` 递归收集 `*.sha256`/`ALL_SHA256.txt`/`manifest.json` 的 `{path,sha256}` |
| 无锁证据放行 | 已修（F3 批次） | `verify_sources()` 返回 `None=unlocked`，`_require_chain()` 默认拒判，显式降级才放行并写 `chain_honesty` |
| 验读同源 TOCTOU | **本轮真修** | 一次读盘冻结字节，验哈希与取内容共用同一份 |
| 路径穿越 | **仍未销项** | 本轮一手复核：`../outside.txt` 仍被 basename 索引接受（见 §6），留待用户裁定 |

**结论：TOCTOU 子项已真修并收敛；H-01 整项不宣布全销。**

## 2. 漏洞一手复现（改动前）

复现方式：复制 `audit_harnesspro` 到临时目录，在 `_require_chain()` 的
`verify_sources()` 验哈希完成之后、`EvidenceBundle.from_files()` 读内容之前，
给两份证据各追加一行无害文本。

| 观测 | 结果 |
|---|---|
| 原始证据哈希 | `6cc23e37…78e`、`ed99c5c9…457` |
| 注入后磁盘哈希 | `6fd7f7eb…946`、`a8dc25cf…357` |
| trace `source_sha256` | **记录注入后哈希** `6fd7f7eb…946`、`a8dc25cf…357` |
| trace `source_verification.checks` | **全部 `true`**（声称所验字节匹配锁） |
| trace `chain.intact` | `true` |
| 最终 `verdict.action` | **`ok`** / `CRITERION_ORIGIN.SELF_CONSISTENT` |

证据：`H01_TOCTOU_BASELINE_EVIDENCE_20261204.json`（sha256 `cd568d8c…aecc`），
预注册：`prereg_h01_toctou_20261204.json`（sha256 `8b07e0dc…21a1`）。

矛盾点：判定所依据的内容已被替换，但链校验声称通过；trace 自证不一致。

## 3. 修复设计

1. **`svagent/forensics.py`**
   - 新增 `read_sources_snapshot(paths)`：一次读盘冻结原始字节，键为 `str(Path(raw))`。
   - 新增 `EvidenceBundle.from_snapshot(paths, snapshot)`：只从冻结字节构造，
     **绝不重新读盘**；快照缺路径抛 `KeyError`，不回退读盘重新开窗口。
   - 原 `from_files()` 保留向后兼容，改为委托上述两者，文档标注取证入口禁用。

2. **`svagent/evidence_chain.py`**
   - `verify_sources(directory, sources, snapshot=None)`：snapshot 非 None 时用
     冻结字节算哈希，返回 `verified_digests`（所验字节哈希）、`same_byte_mode`、
     `snapshot_missing`；无 snapshot 的旧调用路径保留。

3. **13 个取证入口**（`forensic_gates.py` 3 处 + `forensic_gates_ext*.py` 10 个模块）
   - 统一为：`read_sources_snapshot()` → `_require_chain(..., snapshot=snapshot)`
     → `EvidenceBundle.from_snapshot()`。
   - `_require_chain()` 增加 `snapshot_missing` 拒判与 `same_byte_sealed` 标注。

修复后可逐字对拍：`trace.source_sha256 == trace.source_verification.verified_digests`。

## 4. 改动清单

| 文件 | sha256 |
|---|---|
| `svagent/forensics.py` | `7f59e1fe…18b6` |
| `svagent/evidence_chain.py` | `d3406cc2…fed6` |
| `svagent/forensic_gates.py` | `b820aae3…3cf9` |
| `svagent/forensic_gates_ext.py` | `5386922d…96a86` |
| `svagent/forensic_gates_ext2.py` | `6e8e3938…60869e` |
| `svagent/forensic_gates_ext3.py` | `b15a6e43…78cb48` |
| `svagent/forensic_gates_ext4.py` | `3a17bb19…568ff9` |
| `svagent/forensic_gates_ext5.py` | `92e7ee4d…44fba8` |
| `svagent/forensic_gates_ext6.py` | `f63824a1…80e076dab` |
| `svagent/forensic_gates_ext7.py` | `8c103b98…2f354ab` |
| `svagent/forensic_gates_ext8.py` | `8ecfb689…f5ba776d` |
| `svagent/forensic_gates_ext9.py` | `2f3a7807…b40dd48f` |
| `svagent/forensic_gates_ext10.py` | `5bbdeebd…77d68c648` |
| `tests/test_h01_toctou_same_byte_20261204.py` | `adee3944…d3674` |

预注册锁定 13 个源文件的改动前 SHA256 与账本前 2400 行完整锚点
（`b7a34ffd…70b9b`），锚点改动前后不变，历史 pre 值未回改。

## 5. 验证结果

| 项 | 结果 |
|---|---|
| 新增 H01 回归测试 | **9/9 通过** |
| 取证相关既有测试（`forensics` / `forensic_gates` / F2 / P1） | **49/49 通过** |
| 主自检 | `LIVE_SELFCHECK_GREEN`，`total=100 / pass=94 / no_contract=6 / boundary_violations=0 / full_anchor=FULL_ANCHOR_MATCH` |
| 全量 pytest | **6435 collected / 0 failed / PYTEST_RC=0** |
| token 敏感字面 | `sensitive_count=0` / `TOKEN_LITERALS_ZERO` |
| 构建残留 | `build/dist/*.egg-info` 共 0 个 |

测试演进：P0 收敛 6406 项 → P1 收敛 6426 项 → 本轮 +9 项 H01 回归 → **6435 项/0 failed**。

新增测试覆盖：13 入口静态无 `from_files` 残留、主/扩展门禁哈希自洽、二次读盘禁用、
snapshot 模式禁读盘、`snapshot_missing` 拒判、冻结后注入不污染 trace、旧接口兼容。

## 6. H-01 其余子项一手复核

| 子项 | 实测 | 判定 |
|---|---|---|
| 无锁证据 | `verify_sources()` 对无锁文件返回 `None` | 已修，默认拒判 |
| 路径穿越 | 锁文件写 `../outside.txt`，`_collect_source_locks()` 按 basename 建索引为 `outside.txt`，`verify_sources()` 对该越界文件返回 `True` | **未修**；需另立 containment 修复（与 H-02 的同步路径修复不同源） |

## 7. 边界与裁定

- 权威口径 `0.6831` 未变；未进判定、未自封等级、未解锁 GATED、未注册 `_LAZY`、未开 WMA。
- token 真值 0；账本 append-only 仅追加；**未推送 GitHub**。
- H-01 路径穿越子项与 P2 工程债仍待裁定；终局裁定权在用户。

固定六字段逐字声明：`verdict_unchanged=True` / `consumed=False` /
`is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` /
`never_self_declare_L5=True`。
