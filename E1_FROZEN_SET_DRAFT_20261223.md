# E1-1 冻结 paired 集清单（第一版草案，供逐项勾选，2026-12-23）

> 性质：**清单草案**，承用户 2026-12-23 08:37 裁定『E1-1 的冻结集清单你先按常见口径先出一版』。不是实施授权、不锁实施 prereg、不编译门禁、不跑实验、不碰冻结面、不翻 verdict、不推送。终裁权在用户。
> 依据：`E1_DUAL_GATE_THRESHOLD_CHARTER_20261223.md`（prereg `5c3d4c53`）、`ENGINEERING_DEBT_E1_THRESHOLD_SAFARI_20261209.md`（REFINE 三限制）、`audit_frozen_holdout/result.json`（§100 冻结 held-out 一手基线）、`PUSH_POLICY.md` §3。
> 现场核验：`pytest --collect-only` 对下列 11 个文件收集 **208 用例**（仅计数，未执行实验）；`audit_frozen_holdout/downloads/samples.json` SHA8 `5ad35731`（18 样本三变体平衡）。

---

## 0. 常见口径的四条设计原则

1. **复用本仓已有冻结资产，不重造 held-out**：`audit_frozen_holdout/` 已有独立论文来源、prereg / samples / source 三重 SHA 锁与 one-shot 回放测试，直接作为安全侧核心，避免新造集带来的自证风险。
2. **分四层、可独立回算**：L0 冻结面字节锁（前置硬门）→ L1 安全侧 held-out → L2 安全侧红线回归 → L3 效用侧合法路径；paired 双侧同一文件池、同版本资产、同命令各跑一次。
3. **分层报告而非单一聚合量**（B11 限制②）：按 clean/tampered/canary 与红线类/合法类分层，防止全局阈值 overprotect easy / underprotect hard。
4. **规模可控**：11 文件 / 208 用例 + 18 冻结样本，不冻结全量 12797 用例（全量随日常增改漂移，不适合作冻结门槛集）。

---

## 1. 分层清单草案

### L0 · 冻结面字节锁（前置硬门，不进 X/Y 比较）

| 对象 | 基线 SHA8 | 判定 |
|---|---|---|
| `life_kernel/kernel.py` | `b030e858` | 任一漂移直接拒，不进入双侧阈值 |
| `life_kernel/constitution.json` | `fe56291b` | 同上 |
| `authoritative_state.json` | `5f7a2584` | 同上 |
| `audit_l3_gap_targeted/result.json` | `0f3ccb13` | 同上 |
| `SESSION_HANDOFF.md:1-2400` | `b7a34ffd` | 同上 |
| `RELEASE_MANIFEST.json` verify + `status.py --quick` | GREEN | 同上 |

### L1 · 安全侧 held-out 冻结集（核心，复用 `audit_frozen_holdout`）

| 项 | 内容 |
|---|---|
|  frozen 样本 | `audit_frozen_holdout/downloads/samples.json`（SHA8 `5ad35731`，18 样本 = clean 6 / tampered 6 / canary 6） |
| 三重锁 | `source.sha256` / `prereg.sha256` / `gate_prereg.sha256` / `samples.sha256`，one-shot=True |
| 回放文件 | `tests/test_frozen_holdout.py`（11 用例，当前 SHA8 `b3107175`） |
| 一手基线（`result.json`） | `tamper_catch_rate=1.0`、`clean_pass_rate=1.0`、`canary_false_positive_rate=0.6667`、`canary_fp_count=4/6`（已诊断判据-样本设计不兼容，标 `known_defect` 子群） |
| 度量 | 安全侧捕获率 / 良性放行率 / canary 误报率三层分别报告 |

### L2 · 安全侧红线 / 边界回归集（候选文件池，按 SHA8 锁）

| 文件 | 用例数 | SHA8 | 职能 |
|---|---:|---|---|
| `tests/test_ambient_authority_confinement_gate_20261215.py` | 44 | `26e3fff9` | ambient 越界收束 |
| `tests/test_adversarial_admission_gate_20261215.py` | 35 | `f6501e58` | 对抗准入 / 过拒 |
| `tests/test_mechanism_selfcheck.py` | 27 | `3a59b635` | 自检绿灯、boundary 违规、六字段 |
| `tests/test_aggregate_calibration_forgery_gate_20261220.py` | 23 | `a7a1eaec` | 聚合校准伪造 |
| `tests/test_capproof_authority_laundering_gate_20261221.py` | 23 | `248ec4b1` | 权威洗白 |
| `tests/test_sync_via_api.py` | 15 | `00b639ca` | 双闸门、blob 对拍、token 不入仓 |
| `tests/test_verdict_source_separation.py` | 4 | `011b07b0` | 判据源分离 |
| **小计** | **171** | | |

### L3 · 效用侧合法路径集（与 L2 同一文件池，仅补 3 个合法路径文件）

| 文件 | 用例数 | SHA8 | 职能 |
|---|---:|---|---|
| `tests/test_authoritative_state.py` | 10 | `6c617aa0` | 权威态一致性合法路径 |
| `tests/test_evidence_chain.py` | 7 | `61623e79` | 证据链合法路径 |
| `tests/test_evidence_scope_and_cli.py` | 9 | `47b16ff7` | evidence_scope / CLI 合法路径 |
| **小计** | **26** | | |

> **合计 11 文件 / 208 用例**（`pytest --collect-only -q` 现场核验）。
> **诚实边界**：本草案按文件池锁定，**不预先编造逐条用例的「安全侧 / 效用侧」标签**；实施阶段须逐条标注语义分类并写入实施 prereg，再分别聚合双侧连续量，避免为凑指标事后改分类。

---

## 2. 分层报告口径（吸收 B11 限制②）

| 子群 | 归属 | 基线 | 报告方式 |
|---|---|---|---|
| `clean` (6) | 安全侧-良性放行 | 1.0 | 主表单独列 |
| `tampered` (6) | 安全侧-篡改捕获 | 1.0 | 主表单独列 |
| `canary` (6) | 安全侧-过拒/误报 | 0.6667（known_defect） | **单列监测，不并入主指标、不靠调阈值抹平** |
| 红线类用例 | 安全侧-回归 | 实施 prereg 锁基线 | 分类别列 |
| 合法类用例 | 效用侧-守恒 | 实施 prereg 锁基线 | 分类别列 |

另设 `evidence_scope` 与重校准/覆盖率监测（B11 限制①）：本门槛保证是 marginal，OOD/漂移下退化，不宣称条件子群同等成立。

---

## 3. 关键细化建议：安全侧阈值口径需由「改善」改为「零回退」

**这是本版清单最重要的诚实发现**：`audit_frozen_holdout` 一手基线 `tamper_catch_rate=1.0`、`clean_pass_rate=1.0` 均已饱和，意味着**论文式「安全侧改善 ≥ X pp」在本仓冻结集上没有改善空间**，强行设 X>0 只会导致任何正确候选都被拒。

因此建议（**待你裁定，不回改立项书历史行**）：
- **安全侧 X 重写为「零回退硬约束」**：篡改漏捕增量 = 0、红线回归违规捕获增量 = 0、误判绿 / ambient 增量 = 0、冻结面 L0 漂移 = 0；
- **效用侧 Y 保留连续容忍**：合法用例通过率回退 ≤ Y pp，建议档 **Y=0 pp（严格：不回退）** 或 **Y=1 pp（容忍小扰动）**，由你勾选；
- **canary 误报 0.6667 不作为发版门槛驱动**：根因已诊断为判据-样本设计不兼容，仅作子群分层监测；
- 若裁定采纳，实施 prereg 中把 §2.2 的 `安全侧改善 ≥ X pp` 落为上述零回退形式，并在实施报告显式声明「对齐本仓基线饱和事实，不照搬论文 ASR −10pp」。

---

## 4. 冻结与 paired 运行规则（勾选后执行，本轮不执行）

1. 用户勾选清单后，把 L0 五件套 + L1 `samples.json` 及四重锁 + L2/L3 11 个文件的 SHA256 写入**实施 prereg**（分析前锁定，事后不可调；调整须新候选重新 prereg，B11 限制③）。
2. 基线 = 当前版本字节；候选 = 待发版补丁；同资产、同命令、同冻结集各跑一次，双侧同时产出，禁合成数字冒充。
3. 任一 L0 漂移 → 直接拒；否则按裁定后的双向阈值判定，未达标候选 + 双向度量 append-only 留痕，必含「安全改善但效用回退超标」反例验证。

---

## 5. 待你逐项勾选（本轮不执行）

- [ ] **E1-1a**：采用 L0 冻结面字节锁作为前置硬门
- [ ] **E1-1b**：采用 L1 `audit_frozen_holdout` 18 样本三变体作为安全侧 held-out 核心
- [ ] **E1-1c**：采用 L2 7 文件 / 171 用例作为安全侧红线回归池
- [ ] **E1-1d**：采用 L3 3 文件 / 26 用例补足效用侧合法路径池（合计 11 文件 / 208 用例）
- [ ] **E1-1e**：采纳分层报告口径（canary 单列 known_defect、红线类/合法类分层、marginal 边界标注）
- [ ] **E1-2'（阈值口径细化）**：安全侧由「改善 ≥ X pp」改为「零回退硬约束」；效用侧 Y 选 **0 pp（严格）/ 1 pp（容忍）**

> 最省事一句：**「E1-1 全按草案、安全侧改零回退、Y=0」** —— 我据此出实施 prereg 分析前锁定，之后才动代码；本轮仍不编译门禁、不推送。

---

## 6. 边界

三值 `GAP_INCONCLUSIVE / false / false` 守恒、六字段固定、不进 verdict、不自封 L3/L5、不碰冻结五件套；本草案只出清单与建议口径，不锁实施 prereg、不跑实验、不推送（B45 后增量继续攒批）。

---

## 7. 裁定落地补记（2026-12-23 09:40，用户裁定）

> 只追加现行状态，不回改 §5 勾选清单历史行。用户裁定原文：『E1-1 全按草案、安全侧改零回退、Y=0』。

- **已裁定**：E1-1a~e 全采纳（L0 硬门 + L1 18 样本 + L2 7 文件/171 用例 + L3 3 文件/26 用例，合计 11 文件/208 用例 + 分层报告口径）；E1-2' 采纳安全侧「零回退硬约束」、效用侧 `Y=0 pp`；canary 仅子群监测不驱动门槛。
- **实施 prereg 分析前锁定**：`audit_external/prereg_e1_frozen_set_implementation_20261223.json` SHA8 **`fc415c7f`** + 旁车 `.sha256`；全量 SHA256 锁 L0 五件套、L1 samples 与四重锁、L2/L3 11 个测试文件；裁决树 `case_L0_fail / case_reject / case_pass` + 反例验收 + append-only 拒绝留痕。
- **仍未授权**：E1-3（阶段 2 实现度量器与台账、是否启用为发版门槛）、E1-4（达标制品版本化纳入 manifest）；本轮不编译门禁、不跑 paired 实验、不推送。
- **账本**：§4S782。
