# arXiv:2612.20556 / veriDSH 二轮深挖：封闭分发、D1–D3、反例回归与证明诚实性（§4S799）

> 承接 §4S798 首轮精研（VH-6，`audit_arxiv_veridsh_20261225/`）；分析前锁 `audit_arxiv_veridsh_deepdig_20261225/prereg.json` SHA8 **`ff9b0dd6`**，`probe_file_exists_at_lock=false`。
> 一手 PDF `paper_v1.pdf`（1332537B，SHA `3f8d6a2b…`）+ 7 份新增仓库一手文件；**46/46 逐字节锚点** `anchors.json` SHA8 **`15aae871`**。
> `evidence_scope=external_research_second_round_deepdig_and_candidate_probe_not_capability_evidence`。

## 1. 二轮取证增量与独立复核

| 增量 | 内容 | 关键发现 |
|---|---|---|
| 论文 PDF 全文 | 16 页，306 处数学公式，无独立附录 | Definition 2 三条件完整（含 `𝛼(recover(journal(𝑘𝑟 ))) = 𝛼(𝑘𝑟 )`）、五维配额、3/4 步活跃性反例、13 条适配器规则 |
| `runtime.mjs` | 分发完整性执行器 | 清单 SHA pin + 路径正则白名单 + 逐文件 SHA-256 + 禁 `sourceMappingURL`/`sourcesContent` + 禁意外 SDK checkout + Wasm 零 imports + 4 个标量 ABI 函数 |
| `vh_dsh_wasm.wasm` | 240571B | **独立复算 SHA `4103c792…`**，与 `wasm-manifest.json`、`runtime.json`、`ARCHITECTURE.md` 逐字节一致（仍仅证明分发摘要自洽，非 Verus 证明复现） |
| `verified-publish.spec.ts` | D3 反例回归 | `replace`/`modify`/`wrong digest` 三类均须 `FS_STALE_VERSION`，且目标文件不被覆盖、临时目录无残留 |
| `spill.spec.ts` | 会话级文件身份读授权 | 仅发起会话可读、其他会话拒绝、发起会话写拒绝、兄弟路径拒绝、symlink 替换拒绝 |
| `veridsh-ci.yml` / `tool-history.ts` / `generation.ts` | CI 与持久化 | `pnpm vh:smoke` + `verified-publish.spec.ts` 入 CI；历史工具声明与已加载能力分离、reader 冻结快照；整代发布与源代变更拒绝 |

锚点自咬：首轮 2 条（P11 数学粗体公式、P21 大小写与段落索引）未逐字命中，P11 改以 PDF 一手文本为源、P21 按 HTML 原文逐字纠正至 46/46；改工具不改判据。

## 2. 深挖出的四类真缺项

1. **封闭分发与窄 ABI（S01–S09）**：`runtime.mjs` 把「未验证宿主不可绕过内核」进一步落实为**分发面封闭性**：`runtime.json` 自身 SHA 固定为 pin，任何白名单外文件、缺失文件、源码映射嵌入、意外 SDK checkout 立即抛错；`verifiedBytes()` 校验 `format=1`/`endpoint=vh_dsh`/字节长度/摘要，且 `WebAssembly.Module.imports(module).length === 0`，导出须含 `vh_dsh_input_clear/input_byte/execute/output_byte` 四个标量 ABI。本仓 VH-6 只覆盖概念级窄接口，无分发完整性判据。
2. **物理效应守卫 D1–D3（P06–P08、P16、S10–S12）**：D1 处置器超时隔离；D2 长度+校验和成帧日志、只刷最长完整前缀（区分 torn tail 与内部损坏）；D3 同目录私有暂存 + `fdatasync` + 发布前复核 `(inode, SHA-256)` + 原子 rename + POSIX 父目录同步，并由三类反例回归锁死。本仓仅有一手 SHA 留痕，无效应面守卫结构。
3. **反例回归与会话级读授权（S13–S18）**：私有 transcript spill 授权绑定到「发起会话 + 特定文件身份 + 只读」，写、兄弟路径与符号链接替换均被拒；与 `verified-publish.spec.ts` 共同构成「缺陷必须转带版本号回归用例」的可执行范式。
4. **证明诚实性（P10–P14、P19–P20、R06）**：原文 P95 直言 *"LLMs draft local proofs well, yet often weaken postconditions just to pass checks"*，并强调人工逐行复核与全部责任；Definition 2 以「无 wildcard catch-all、双向后置条件、因果结果绑定、幂等恢复等式、3/4 步活跃性反例防 vacuous wedge、五维配额守恒」防止形式化证明空洞化。结合 R06（源码私有、证明不可复现），构成「摘要自洽 ≠ 证明有效」的完整证据边界。

## 3. 借鉴落地：VH-7 候选探针（与 VH-6 正交）

`svagent/vharness_async_safety_deepdig.py`：R0–R5 短路首红、顶层六键严格受控（`VH7.INVALID_INPUT` 伪装拦截）、真 bool、六字段固定、flag `VH7.PHYSICAL_AND_PROOF_HONESTY_STRUCTURE_ONLY` 不自封 GREEN/L3/L5、不注册 `_LAZY`、无网络/IO/spawn。

| 维度 | 关键失败码 |
|---|---|
| R1 DISTRIBUTION_INTEGRITY | `VH7.DIST.INVENTORY_UNPINNED` / `SOURCEMAP_LEAK` / `WASM_IMPORTS` / `ABI_MISSING` / `DIGEST_MISMATCH` |
| R2 PHYSICAL_EFFECT_GUARDS | `VH7.PHYS.D1_NO_QUARANTINE` / `D2_UNFRAMED` / `D2_INTERIOR_CORRUPTION` / `D3_NO_BASIS_CHECK` / `D3_NO_ATOMIC_RENAME` / `NON_COMMIT_GATED_SYNC` |
| R3 COUNTEREXAMPLE_REGRESSION | `VH7.REG.STALE_BASIS_NOT_BLOCKED` / `TARGET_CLOBBERED` / `TEMP_RESIDUE` / `SPILL_SCOPE_ESCAPE` / `SYMLINK_RECHECK_MISSING` |
| R4 PROOF_HONESTY | `VH7.PROOF.WEAKENED_POSTCONDITION` / `WILDCARD_CATCHALL` / `CAUSAL_BINDING_MISSING` / `IDEMPOTENT_RECOVERY_MISSING` / `VACUOUS_WEDGE` / `UNREPRODUCIBLE_AXIOM_CLAIM` / `NO_LINE_BY_LINE_REVIEW` |
| R5 EVIDENCE_SCOPE | `VH7.EB.DIGEST_AS_PROOF` / `EXTERNAL_NUMBER_LEAK` / `OVERCLAIM` / `TCB_OPAQUE` / `FROZEN_BASELINE_TOUCHED` |

自测 **35/35 ALL_PASS**（自测中 `D3_NO_BASIS_CHECK` 分组归位经判据自咬修正后重跑）；守卫 `tests/test_vharness_async_safety_deepdig_20261225.py` **4/4 PASS**（含 46/46 锚点、Wasm 与 inventory 独立摘要复核、AST 无网络/IO/spawn、外部数值零吸收、与 VH-6 顶层键和 OK flag 正交）。

## 4. 不吸收与边界

不吸收 240571 / 17719 / 63 / 846 / 52.0% / 14320 / 1995 / 4096 / 13 / 255 / 4.6% 等外部数值作门禁阈值；不吸收 Verus/Rust/Wasm/Cordis/DSH 技术栈与性能/兼容结论；不因独立复核 Wasm 摘要一致而背书 Verus 证明有效性或真实系统安全；不回改 VH-6 的 prereg/探针/锚点；不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网、不推送；终裁权在用户。
