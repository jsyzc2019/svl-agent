# STANDARDS/ERROR.md — 错误规范（分层）

> 管辖：认错、判据自咬、失败留痕、负向自咬。一手源 `life_kernel/correction_ledger.py:59`、各模块 `negative_self_bite`。

## L0 · 红线（不可破）

1. **失败记 failed 不伪造**：取数/调用失败如实记 `failed`，不补样本、不调参、不伪造交付来"通过"。
2. **锚点 miss 改工具不放水**：判据没命中一律改工具/分级，不改规则、不放宽阈值；如实记录。
3. **真 self-bite 才升级**：只有真实认知错误升级为 CORR-REAL（认错台账）；工具 bug 就地记 `self_bites`，不为表演认错而制造认错。
4. **不伪造判据/不冒领**：外部调用失败不伪造判据；阴性是证据但阴性≠证明；自洽≠有效。

## L1 · 制度

- **认错通道四链**：detect → record（sha256 自锁）→ propagate → verify（`correction_ledger.py:59 make_correction` / `:81 verify_chain`）。"我错了"机械落档，权威行随之修正。
- **负向自咬**：每个判据须有注入反例测试——改工具能检出反例，才证明判据有效（非"声明干净"）；例：`authoritative_state.negative_selfbite` 6 项注入全抓。
- **首用快照不追认失败**：首跑的失败/失配快照固化只读（before=MISMATCH/after=CONSISTENT），重跑不改写历史审计快照。
- **judgment_fork 归用户**：真实分歧（口径两可）显式并列、交用户裁定，不自行抹平。
- **诚实分层**：工具 bug / 口径修正 / 认知错误分层标注；召回率提升若是口径修正，不包装成能力提升。

## L2 · 操作（典型坑与规避）

- **误触全局计数探针**：`svagent/remediation_convergence._loading_tests_recomputed()` 扫描 `test_*.py` 且同时含动态加载器字面串 + "kernel"，锁存 22。新增测试若用动态加载器 import 工具且注释含该字面串，会被误计为第 23 个 → 撞破 `run_mechanism_selfcheck()`。**规避**：用标准 `import`，且注释里不出现该字面串（本仓 2026-12-10 实测踩坑并修复）。
- **运行期写文件撞 manifest**：pytest 运行期间改文件 → manifest verify 失配（中间态）。**规避**：全量 pytest 期间不改文件；改完统一 `release_manifest.py build` 再验。
- **超长行正则断**：权威数字靠散文正则会断（rounded/tests fragile）。**规避**：现场抽取 + `LIVE_STATE_SNAPSHOT` 机器化。

## 自检清单

- [ ] 失败如实记 failed、无伪造
- [ ] 判据自咬改工具不放水、有注入反例测试
- [ ] 真 self-bite 才升级 CORR-REAL，工具 bug 就地记
- [ ] 首用快照未追认失败、分歧交用户
- [ ] 未误触全局计数探针、未在运行期写文件撞 manifest
