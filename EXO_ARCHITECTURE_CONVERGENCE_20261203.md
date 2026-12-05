# Exo 架构与本仓收敛深读（2026-12-03 · Safari 狩猎第五轮）

> 承 §4S306。用户“请持续至中午12时”——本轮锁定 arXiv:2611.00463。
> 本轮结论特殊：**全面印证、零缺项、不落新探针**（RD-3）。这正是"不重复造轮子"纪律的兑现。

## 0. 一句话结论

arXiv:2611.00463（Exo，UC Berkeley/Stanford）的运行时自改进架构，逐条对应本仓早已落地的纪律：protected mechanism layer ≈ 本仓 token 真值 0 + 不读 key；append-only execution history ≈ 本仓 `SESSION_HANDOFF.md`；independent guardian ≈ 本仓"裁定权不进自改进循环/不自封 L5"；versioned artifacts rollback ≈ 本仓证据不删、口径替换。**没有一条是本仓缺项**，故不代码化，只做外部印证沉淀。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2611.00463 HTML v1 | **S1 一手全文** | 官方 HTML §1/§3.1/§3.2/§4.1/§4.2/§4.3 | 架构分区、状态合约、guardian、append-only 边界 |
| RSI 清单 | S2 线索 | 发现入口 | 只提供 ID |

> 论文成本数字（12–53%/35–61%/14%）**不进判定**（KB-RSI07，只借架构不映射性能）。

## 2. Exo 机制与本仓逐条收敛（RD-1 对照）

| Exo 机制（一手 §号） | 本仓对应承接层 | 判定 |
|---|---|---|
| protected mechanism layer：credential storage 边界以下（§4.1） | token 真值 0、内存读取即焚、不落盘不外泄（长期纪律） | **已覆盖** |
| canonical execution history append-only `H(d_t)⪯H(d_{t+1})`，不可覆盖删除（§3.2/§4.1） | `SESSION_HANDOFF.md` append-only 账本；证据不删、口径替换 | **已覆盖** |
| independent guardian `G(s_t,π′)`，激活检查须在 policy 自身之外（§3.2/§4.2） | `aei_verification.check_proposal_approval_separated`（SELF_APPROVED 拦截）、`falsification_gated_memory`（提案/裁定分离）、`human_gated_coordination`（host 强制 allowed list，消息不能改权限） | **已覆盖** |
| versioned artifact store 保留 prior versions for recovery（§4.1/§4.2） | `memory_provenance_honesty`（可逆性/检查点）、`generational_evidence_audit`（版本历史可回滚）、账本口径替换 | **已覆盖** |
| replacement preserves durable data、leaves sandbox unchanged（§3.2） | 本仓七件套冻结哈希、GATED 不解锁、地基字节不改 | **已覆盖** |
| operationally homoiconic：policy 是 code 且作为 data 在环境中（§3.1） | 本仓"文献→代码化探针"——判据以源码形式存在、可被检验 | **已覆盖** |
| contracts 只保安全可恢复、不保每次 edit 变好（§3.2 明确限制） | 本仓"存在≠有效""GAP_INCONCLUSIVE 不等于证成""不自封 L5" | **已覆盖** |
| default guardian checks build success（§4.2） | 本仓 selfcheck 验"能否检出反例" | 部分同构（本仓更严：验反例检出而非仅 build） |

## 3. 为什么本轮不落探针（RD-2 的反向纪律）

前四轮每轮都发现 6–7 维真缺项，本轮逐条核对后**没有一条本仓没有对应承接层**。若此时为了"有产出"而硬造一个 `exo_protection_probe.py`，只会：
- 与 `aei_verification` / `human_gated_coordination` / `memory_provenance_honesty` 语义重叠（违反去重纪律）；
- 制造"又一个探针 = 又进步"的错觉——恰是本轮 §4S306 刚代码化的 `gain_attribution_probe` 要拦的"活动量≠能力"。

故按 §4S290 RD-1"对照本仓缺项/弱项"的判据，判定 **零缺项 → 只做 RD-3 沉淀**。

## 4. RD-3 沉淀（不进判定）

1. **架构层独立验证**：Exo 由 UC Berkeley/Stanford 作者提出，与本仓无渊源，其"保护机制层 vs 可编辑策略层"的 kernel/userspace 类比，从系统设计角度印证了本仓"token 真值 0 + 裁定权不入循环 + append-only 账本"不是特例，而是运行时自改进系统的通用安全要求。
2. **contracts 的天花板**：Exo 明示保护层只保证"edits 不能擦除历史或绕过检查"，不保证"改进真的变好"——这与本仓"自洽≠有效"完全一致，也再次说明探针的全绿 selfcheck 只是"门控在位"，不是"能力证成"。
3. **guardian 必须外置**是硬要求：`G(s_t,π′)` 若在 policy 内部，等于被改进者自批。本仓 `aei_verification.SELF_APPROVED` 与 `falsification_gated_memory.PROPOSER_DECIDES` 已是这条的现成尺子，无需重造。

## 5. 边界

本轮未新增代码/探针/测试，未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
