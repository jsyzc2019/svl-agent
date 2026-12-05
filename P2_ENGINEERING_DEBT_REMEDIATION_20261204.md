# P2 工程债与文档治理整改报告（2026-12-04）

## 1. 范围与授权

依据 `PRODUCTION_GRADE_E2E_AUDIT_20261204.md` §8「P2：工程债与文档治理」6 项，
用户「推进P2工程债」授权执行；**未授权推送 GitHub**，本报告仅为本地整改。

纪律：改动前写 `prereg_p2_engineering_debt_20261204.json`（锁 20 文件改动前 SHA256 +
账本前 2400 行完整 sha256 `b7a34ffd…`），一手基线 `P2_BASELINE_EVIDENCE_20261204.json`
真跑复现全部发现；历史 pre 值不回改；token 真值 0；六字段边界固定；冻结锚点不动。

## 2. 发现 → 修复对照

| 审计项 | 根因（改动前一手复现） | 修复 | 验证 |
|---|---|---|---|
| H-13 固定失败测试 | 基线全量已全绿；`test_21` 冻结哈希已与当前锚点一致 | 不制造假失败；聚焦补反向用例 | 全量绿 |
| M-01 成本探针 | `[{}]`→COMPLETE；`event_id=[]`→TypeError；等价时区→NONMONOTONIC | 空/None/不可哈希/bool id 一律 INVALID_INPUT；ISO 时间戳归一 UTC 比较 | 反向用例 8 项 |
| M-02 类共享状态 | `IsolatedView._latest_records` 类属性跨实例串扰 | 改实例属性，`cycle` 写 `self.view._latest_records` | 两实例隔离反向用例 |
| M-03 热点/编译 | `check()` 每次重编译判据；`learn_stump` O(N²logN) 每阈值排序 | 按 (version, spec keys) 缓存编译；排序键仅布尔 pred → 线性分区替代 sort，getattr 提到阈值循环外 | 500 随机差分 0 差异；缓存失效用例 |
| M-04 文档数字 | 4 文档 ≥18 处漂移（1773/2770/3154/1380/124/137/59/38/36/70…） | `build_readme_stats.py` 重写为四文档统一现场重算生成器 + `<!-- DOCSTATS:START/END -->` 自动块；漂移数字改为引用自动块 | 无旧数字残留；生成器幂等 |
| M-05 硬编码 /workspace | 点名 3 文件写死 `/workspace` | `core.repo_root()`（SVL_REPO_ROOT 优先，否则包父目录），3 文件改用它；冻结文件中的 fixture 字面未动 | repo_root 反向用例 + 3 文件无字面 |
| M-06 CLI --out | 非原子写且跟随符号链接 | `_write_result` 复用 P0-3 `atomic_write_text` + 拒符号链接 | 原子/符号链接反向用例 |
| M-07 工作流 | 动作 `@v4/@v5` 浮动；全局 contents:write；pip 未锁 | 6 处动作锁 40 位 SHA（`checkout@v4`=`11d5960a…`/`setup-python@v5`=`a26af69b…`）；顶层 read + job 级 write 最小作用域；pip 锁 `24.0/pytest 9.0.2/requests 2.32.5` | YAML 解析全过；锁定测试 |
| M-08 反向用例 | 成本/留存探针缺 after_fp/None/非哈希/时区反向 | 补 4 类反向用例 | 全过 |
| M-09 无 .git | 无法审计历史/标签/签名 | 不伪造 git；新增 `tools/release_manifest.py`：逐文件 SHA256 + 规范序列 digest + verify；落 `RELEASE_MANIFEST.json` | build/verify 全等；篡改 README→FAIL 且 changed=[README.md]，恢复→OK |
| M-10 max_cycles=0 | `max_cycles or budget` 使显式 0 回退 | 改 `is None` 判断 | 0 轮/None 两反向用例 |
| M-11 迁移上下文 | `transferable_to` 忽略 dataset/round，A/r1→B/r99 仍 retain | 四要素全一致才 transferable | 跨 dataset/round 反向用例 |
| M-12 排名同义反复 | 测试用同一 sorted 生成再断言 | 改为注入固定分数、验证评估器 `main()` 排名输出 | 固定分数 A/I/G 断言通过 |

## 3. 级联修复（诚实留痕）

P2-2 现场重算 README 数字会碰触 `proof_claim_comparator` 的历史 soundness 锚点
（`prereg_compounding_archive_view_20261201.json` 等 6 份 append-only prereg 冻结了
`readme_stats_tests=1773`，且 `proof_claim_comparator.py` 本身被 6 份 prereg 冻结在
SHA `3e82aa84`；`compounding_archive_view.py::_STATS_TESTS_RE` 精确匹配 `| 测试项 | N |`）。

处理原则：**不改历史 prereg、不改被冻结的比较器源码**。生成器保留
`| 测试项 | 1773 |` 历史锚点行并显式标注来源，现场值另列 `| 现场测试项 | N |`。
两者并存、互不冒充；比较器保持 PCC_GREEN，主自检 `LIVE_SELFCHECK_GREEN`
94/6/0/FULL_ANCHOR_MATCH，与改动前基线一致。

受控再基线（合法演进，均带 §4S488 说明、非放宽判据）：
- `life_kernel/tests/test_cloud_recovery.py::test_12`：circadian_beat.yml
  SHA `7717142b` → `f3fdba7e`（P2-5 动作锁 SHA + 权限收敛，cron 仍 37）。

## 4. 验证结果

- 冻结锚点 5 项 SHA8 全等改动前（2cd9fdbe/46a99d2c/fadd8e7b/10f693ed/38de9b64）。
- 账本前 2400 行完整 sha256 未变（`b7a34ffd…`）。
- 预注册锁 20 文件中 17 项按计划变更，3 项未动（H-13 已绿 + 反向用例落地新测试文件）。
- 主自检 `LIVE_SELFCHECK_GREEN`：total=100 / pass=94 / no_contract=6 /
  boundary_violations=0 / `FULL_ANCHOR_MATCH`；盲区 98/98/98。
- P2 专项反向用例 `tests/test_p2_engineering_debt_20261204.py` 32 项全过。
- 全量 pytest：见 §5 最终回执。
- token 敏感字面 0；构建残留 0；无 `.git`（未伪造）。

## 5. 边界声明

- 未改权威口径 0.6831；未进判定；未自封 L3/L5；未解锁 GATED；未注册 _LAZY；未开 WMA。
- 未推送 GitHub；本报告与账本 §4S488 待下次授权批次随包带走。
- 生产级复审未重跑，不宣布生产放行；P2 工程债本批销项后剩余为工程持续改进，非阻断。
- 固定六字段逐字声明：verdict_unchanged=True / consumed=False / is_gate_verdict=False /
  ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True。
