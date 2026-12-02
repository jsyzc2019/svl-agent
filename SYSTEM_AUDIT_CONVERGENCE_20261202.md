# 体系自检收敛报告 — 判据去重与盲区审计

> 方向 4：对 131 个承接层模块做**只读**去重与盲区审计，收敛真实缺口清单。审计日期 2026-12-02，账本 §4S259 基线。本轮**不新增任何判据、不碰冻结字节、不动判定三值、不改任何模块**——只审计、只报告、只交给用户裁定。
>
>  companion 网页版见 [SYSTEM_AUDIT_CONVERGENCE_20261202.html](SYSTEM_AUDIT_CONVERGENCE_20261202.html)。所有数字可现场回源，命令见文末。

---

## 结论先行

审计覆盖 **131 模块 / 102 注册 / 273 入口 / 94 自检 case**，最终收敛出：

| 类别 | 数量 | 处置 |
|---|---|---|
| **真缺口（需裁定）** | 2 类 | 交用户裁定，不擅自修 |
| **设计如此（非缺口）** | 4 类 | 澄清口径，无需动作 |
| **已覆盖/健康** | 3 项 | 确认守恒 |

自检 runner 实跑结果：`total=94 / pass=56 / no_contract=38 / boundary_violations=0`，**异常 case（ERROR/BAD_RETURN/TIMEOUT/BOUNDARY_VIOLATION）= 0**。判据体系**没有运行性故障**，缺口是"完整性与一致性"层面的，不是"能不能跑"层面的。

---

## 真缺口（GAP — 需用户裁定，本轮不修）

### GAP-1：`ssq_diagnose.py` 是唯一孤儿模块
- **证据**：105 行；`svagent/` 内 **0 引用**、`tests/` **0 引用**、无 `__main__`、无 CLI 注册；全仓仅在 `REPOSITORY_MAP.md` 被提及一次。
- **对比**：其余 28 个未注册核心模块均被 L0 调用（如 `core` 被 16 个模块引用、`mechanism` 被 11 个、`verifiers` 10 个、`harness` 9 个）或至少被测试引用。
- **性质**：研究线 C（彩票诊断）残留脚本，既非可执行入口也非判据依赖，处于"冻存未纳管"状态。
- **可能处置（三选一，交用户）**：① 标记 `evidence_scope: archived` 纳入显式冻存；② 补一个 live 入口纳入自检；③ 删除（需用户行使删仓/删文件否决权，本轮绝不擅删）。
- **不擅自动作**：本轮只报告，不改文件、不删、不注册。

### GAP-2：契约口径不统一——38/94 入口无 `all_passed` 字段
- **证据**：94 个自检 case 中 56 个有 `all_passed/all_pass` 契约（PASS），38 个被 runner 如实标 `NO_CONTRACT`。
- **核实**：逐一看过 38 个入口源码，它们**并非空壳**——用 `flag`/`ok`/`checks[]` 等自有字段做实质自检（例：`proof_claim_comparator` 用 `pcc_flag=PCC_GREEN`、`external_monitor` 用 `ok=all(checks.values())`）。被标 NO_CONTRACT 只是因为字段名不是 runner 认的那两个。
- **性质**：不是"没跑"或"判不了"，是**契约接口不统一**——runner 无法用统一布尔判断这些入口的健康，只能记为"仅边界守卫"。（§4S213 已明确 NO_CONTRACT 不算失败、受边界红线约束，属已知设计。）
- **可能处置（交用户）**：① 维持现状（NO_CONTRACT 已是诚实标注，非失败）；② 统一契约（38 个入口改名/补字段，工作量大且可能扰动历史预注册锁定）；③ 引入二级契约字段白名单（让 runner 认 `flag`/`ok` 等，需预注册）。
- **不擅自动作**：改契约会触碰 38 个模块与历史预注册，必须用户裁定。

---

## 设计如此（BY DESIGN — 非缺口，澄清即可）

### D-1：`total=94` vs 盲区 `registered=92` 的口径差
- runner 按 **key 含 `live_regression`** 跑（94 个 key），盲区审计按 **attr == `live_regression`** 算 registered（92 个 module）。
- 差异来自 `heartbeat_observable_crosscheck` 的 2 个别名入口：`sync_overwrite_guard_live_regression`、`sync_plan_guard_live_regression`（key 含 live、attr 是自身函数名）。
- 实测这 2 个别名**确实被 runner 执行**，状态均为 NO_CONTRACT、边界合规。**两个别名不是漏跑，是同一模块的额外自检入口**。属设计如此，无需改。

### D-2：`forensic_gates_ext4~10` 判定函数存在但未注册
- ext4~10 各只注册 1 个 `live_regression` 入口，但模块内各有 1 个 `adjudicate_*_honesty` 判定函数**未注册进 `_LAZY`**。
- 这些判定函数经 `forensic_gates` 主链的 `adjudicate_all` 或对应模块间接调用，且 live 自检覆盖了其逻辑。**通过 live 自检触达，无需单独注册**。属分层设计（扩展层只暴露自检、判定并入主链），非缺口。

### D-3：9 个入口空 docstring
- 空 docstring 的入口（如 `adversarial_criteria_audit`、`compounding_archive_view`、`evolvable_keyframe`）经源码核实均有 26~31 行实质自检逻辑，用 `ck()`/`checks[]`+`all()` 判定。**空的是注释，不是逻辑**。属文档完整性可优化项，不影响运行。

### D-4：honesty 门禁同源模块
- 4 个 `no-arxiv` 来源的 honesty 模块（`interface_contract`/`proof_boundary`/`self_knowledge`/`verification_boundary`）docstring 未标 arXiv 号，但各自编译的是不同论文机制（Claude Code 验证、FlashProve、批判性清单、绿灯边界）。**来源标注缺失不等于功能重复**，判定语义各异，非去重对象。

---

## 已覆盖/健康（CONFIRMED）

| 项 | 结果 |
|---|---|
| 自检无运行故障 | 94 case，异常（ERROR/BAD_RETURN/TIMEOUT/BOUNDARY_VIOLATION）= 0 |
| 盲区注册守恒 | defined=registered=covered=92，unreg=() ghost=() |
| 28/29 核心模块被 L0 调用 | 除 ssq_diagnose 外均有引用链 |

---

## 审计纪律

- **只读**：全程 AST 解析 + 内存调用，不改任何模块、不写工作区、不联网、不读凭证。
- **不进判定**：verdict 恒 `GAP_INCONCLUSIVE` / `consumed=False` / `is_gate_verdict=False`，Ambient=0，不自封 L5。
- **不造玩具判据**：本轮未新增任何 `check_*`/`live_regression` 入口，未改 selfcheck 计数（total 仍 94 / noc 38 / 盲区 92）。
- **不碰冻结字节**：heartbeat_log `ea749f76`、authoritative_state `5f7a2584`、constitution `2ad148c7` 零漂移。
- **裁定权在用户**：GAP-1/GAP-2 只列选项、不擅自处置；删仓否决权完好；三条红线+三禁区守住；零出域（未推 GitHub）。

---

## 回源命令

```
python3 -c "import svagent as S; print(len(S._LAZY))"                       # 273
python3 -c "import svagent.mechanism_selfcheck as M; v=M.run_mechanism_selfcheck(); print(v.total,v.n_pass,v.n_no_contract,len(v.boundary_violations))"  # 94 56 38 0
python3 -c "import svagent.mechanism_selfcheck as M; a=M.detect_registration_blindspot(); print(a.defined_count,a.registered_count,a.covered_count,a.unregistered,a.ghost)"  # 92 92 92 () ()
grep -c 'ssq_diagnose' svagent/*.py tests/*.py                              # 仅注释/文档提及
```

---

本轮为只读审计，新增于 2026-12-02 §4S261，未修改任何判据模块或冻结字节。深入请读 [MECHANISM_MAP.md](MECHANISM_MAP.md) · [START_HERE.md](START_HERE.md) · [SESSION_HANDOFF.md](SESSION_HANDOFF.md)。
