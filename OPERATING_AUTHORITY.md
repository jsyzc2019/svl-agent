# 操作授权边界（用户裁定 2026-12-09 12:59 GMT+8）

> 来源：用户原话——"严守'内核层不联网'这一条，其余均根据你的需要放开，不必我逐一裁定。"
> 性质：治理规则，跨会话遵守。效力：对 A5-EGRESS-PROXY / A6 / A7「真实出域取料需用户另行授权」的**概括授权**——用户本人行使终局裁定权，把能力层的"逐次裁定"改为"按需自主"，**不修改任何冻结的宪法修正案文件**。

## 1. 不可放开的红线（用户明确要求严守）

| 红线 | 内容 | 当前一手状态 |
|---|---|---|
| **内核层不联网** | `life_kernel/kernel.py` 判定/决策/日历/摄食决策函数一律不联网、不 spawn；SEEK 是"需求声明"，非内核自行摄食 | 已核验：kernel 无 `urlopen/requests/socket` 调用；唯一 `urlparse` 为纯字符串解析；多处自述"内核自身不联网（L0）" |
| 冻结基线 | kernel `b030e858`、宪法 `fe56291b`、权威态 `5f7a2584`、账本前 2400 行 `b7a34ffd` | 本裁定落地后复核全部未动 |
| 判定边界 | verdict 三值、六字段边界固定，不自封 L3/L5、终局裁定权归用户 | 不变 |

## 2. 已放开的范围（Agent 按需自主，不必逐次裁定）

| 放开项 | 说明 | 既有约束仍然有效 |
|---|---|---|
| **域外取料** | `egress_forager.py` 在 allowlist 内自主出域检索（arxiv/github/crossref/semanticscholar/preprints） | allowlist 硬约束、只读 GET、token 不落盘、留痕 SHA256、伪装/裸域拒绝——一条不放松 |
| **外部大模型调用** | `audit_*/call_vendor.py` 等异厂商审计/设计/evaluator 调用 | API key 仅环境变量内存注入不写盘、干净 context、失败记 failed 不伪造、不伪造判据 |
| **能力层工具运用** | 为完成当前任务所需的检索、取料、探针、对照等能力层操作 | 仍需遵守一手取证、严格去重、只读探针、append-only 账本等总纲纪律 |

## 3. 明确不放开（防止误读）

用户"其余放开"仅指**能力层操作授权**，不覆盖以下任何一项——这些即便"按需"也不得自主变更：

1. **改冻结基线**：kernel / 宪法 / 权威态 / 账本前 2400 行。
2. **翻 verdict / 自封 L3/L5 / 吞掉终局裁定权**：六字段边界 `verdict_unchanged=True, enters_verdict=False, never_self_declare_L5=True` 恒定。
3. **放宽推送纪律**：`PUSH_POLICY.md` 的双闸门、禁 force、token 自管、推后独立回源、冻结基线不动全部有效。
4. **绕过凭证边界**：token 仅内存 header、不打印不入仓；askpass 即用即删。
5. **出域allowlist 之外**：新增域名（如曾实测不可达的 huggingface.co 等）仍需一手实测可达 + 用户裁定，不因本授权自动纳入。

## 4. 效力说明

- 本文件是 A5/A6/A7 逐次授权要求的**概括授权替代**，由用户终局裁定权背书；不改动冻结修正案本身（宪法原文保持 `fe56291b`）。
- 与 `PUSH_POLICY.md` 并列为治理层文件；两者冲突时，更晚的用户裁定优先。
- 本裁定属"零散治理留痕"，按 `PUSH_POLICY.md` 攒批推送，不触发即时推送；终局裁定权仍归用户。

## 5. 治理规则元数据（四字段模板，§4S790 NK-2 追加）

> 以下仅对上文已有授权边界做元数据化复述，不新增放行条件、不改冻结面、不改判定三值六字段；原文前缀逐字不变。模板来源：`audit_negative_knowledge_schema_20261223/rule_template.md`；分析前锁 `audit_negative_knowledge_closure_20261223/prereg.json`（SHA8 `01bfb6e5`）。

## RULE: AUTH-RED-001
- 触发条件: 能力层操作涉及内核层联网、冻结基线、判定边界、推送纪律、凭证边界或 allowlist 新增域名
- 适用范围: 本仓操作授权边界，终局裁定权归用户；不跨上下文自动迁移
- 反例与区分案例: 若把「其余放开」误读为可改冻结基线或翻 verdict，须以本文件 §3 明确不放开清单与 status.py --quick 冻结面字节核对区分
- 状态: active
- 指令: must:preserve_frozen_baseline_and_verdict_boundary
