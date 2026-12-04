# H-01 路径穿越 / containment 整改报告（2026-12-04）

## 1. 范围与结论

本轮按用户 2026-12-04 21:14 指令，推进 H-01 最后一个未销子项——路径穿越。

| H-01 子项 | 状态 |
|---|---|
| manifest 漏项 | 已修（F2 批次，递归收集三类锁） |
| 无锁证据放行 | 已修（F3 批次，默认拒判 + 显式降级标注） |
| 验读同源 TOCTOU | 已修（本日 `H01_TOCTOU_SAME_BYTE_REMEDIATION_20261204.md`） |
| **路径穿越** | **本轮真修** |

**结论：H-01 四个子项现已全部销项。** 本报告不对生产放行作任何声明。

## 2. 根因与一手复现

根因：`_collect_source_locks()` 用 `Path(raw_path).name` 建索引，丢弃全部路径信息；
锁内路径基准本应相对锁文件所在目录（如 `downloads/ALL_SHA256.txt` 内写纯 basename），
却未按此解析并校验 realpath。结果：

- 锁内写 `../outside.txt` → 索引键变成 `outside.txt`，被当作证据根内文件接受；
- source 自身在证据根外 → 仍可用 basename 查到锁并通过哈希校验；
- 指向根外的符号链接 → 同样通过。

改动前真跑复现（基线 `H01_PATH_TRAVERSAL_BASELINE_20261204.json`，sha256 `97a9a36c…796e9`）：

| 场景 | 修复前 | 修复后 |
|---|---|---|
| 锁内 `../outside.txt`，source 为根外 `outside.txt` | `checks=True`（放行） | `checks=None`、`out_of_root` 非空、`all_verified=False` |
| 根内同名文件内容逐字相同 | 可借越界锁 | `checks=None`，不得借用 |
| 根内符号链接指向根外 | `checks=True` | `checks=None`、`out_of_root` 非空 |
| 锁内绝对路径 `/etc/hostname` | 按 basename 索引 | 拒收，原因 `ABSOLUTE_PATH` |

## 3. 修复设计（`svagent/evidence_chain.py`）

1. 新增 `_resolve_lock_target(raw, lock_path, root) -> (Path|None, reason)`：
   - 绝对路径 / 含 `..` → `ABSOLUTE_PATH` / `TRAVERSAL`，不建索引；
   - 候选文件存在但 realpath 越界（含符号链接外指）→ `OUT_OF_ROOT`，不建索引；
   - 候选均不存在 → `MISSING_TARGET`（历史锁列了未下载文件），**诚实标注为真缺失而非穿越**；
   - 合法条目同时建「相对证据根路径」主键与「basename」兼容键（历史清单多写 basename）。

2. `_check_manifest()` 改用同一解析，越界条目记为失配（detail 带具体原因）。

3. `verify_sources()` 增加 source 侧 containment：
   - `p.resolve()` 必须落在证据根内；越界源记入 `out_of_root`，按无锁 `None` 处理；
   - 默认拒判（与 F3 一致）；显式 `allow_unlocked_sources=True` 降级时 trace 仍带 `out_of_root` 标注；
   - 优先用相对根路径查锁，basename 仅作根内文件兼容；不再跨根按 basename 匹配。
   - 与验读同源叠加：snapshot 有效也不放行越界源。

4. `live_regression()` 增加三项路径穿越自测，纳入主自检闭环。

## 4. 改动清单

| 文件 | sha256 |
|---|---|
| `svagent/evidence_chain.py` | `810a40c7…2684c0` |
| `tests/test_h01_path_containment_20261204.py` | `895401f1…aae9` |
| `prereg_h01_path_containment_20261204.json` | `b0e7e2a9…3dff`（sha256 文件同值） |
| `H01_PATH_TRAVERSAL_BASELINE_20261204.json` | `97a9a36c…796e9` |

预注册锁定改动前 SHA 与账本前 2400 行完整锚点 `b7a34ffd…70b9b`，历史 pre 值未回改。

## 5. 验证结果

| 项 | 结果 |
|---|---|
| 新增路径穿越回归测试 | **10/10 通过** |
| 路径穿越 + 验读同源 + F2 + forensics 相关测试 | **44/44 通过** |
| `evidence_chain.live_regression()` | `all_passed=True`（含 3 项新增穿越自测） |
| 主自检 | `LIVE_SELFCHECK_GREEN`，`total=100 / pass=94 / no_contract=6 / boundary_violations=0 / full_anchor=FULL_ANCHOR_MATCH` |
| 历史证据统计（防误伤） | `audit_all`：`total=78 / five=34 / intact=31 / both=30`，与改动前**逐项一致** |
| 真实门禁 | criterion / silent_failure 均 `action=ok`，`out_of_root=[]` |
| 全量 pytest | **6445 collected / 0 failed / PYTEST_RC=0** |
| token 敏感字面 | `sensitive_count=0` / `TOKEN_LITERALS_ZERO` |
| 构建残留 | `build/dist/*.egg-info` 共 0 个 |

测试演进：P0 收敛 6406 项 → P1 收敛 6426 项 → 验读同源 6435 项 → 本轮 +10 项 → **6445 项/0 failed**。

## 6. 诚实标注

真实证据目录中被拒的锁条目经复核为 `MISSING_TARGET`（`audit_harnesspro` 的
`S01_arxiv_pdf.pdf`、`audit_flashprove` 的 `S02_techreport.pdf` 等历史锁列了未下载的
PDF），不是路径穿越；本轮将其与真正的 `TRAVERSAL`/`OUT_OF_ROOT` 分开标注，
避免把历史证据缺失误报为攻击。

## 7. 边界与裁定

- 权威口径 `0.6831` 未变；未进判定、未自封等级、未解锁 GATED、未注册 `_LAZY`、未开 WMA。
- token 真值 0；账本 append-only 仅追加；**未推送 GitHub**。
- H-01 四子项全部销项，但生产级复审未重跑，不宣布生产放行；P2 工程债仍待裁定。

固定六字段逐字声明：`verdict_unchanged=True` / `consumed=False` /
`is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` /
`never_self_declare_L5=True`。
