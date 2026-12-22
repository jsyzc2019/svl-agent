# §110 异厂 designer 第二轮 —— DeepSeek vendor 接入（锁定于 vendor spawn 前）

> 生成：2026-12-22 02:15 UTC　本文件在发起任何 vendor API 调用**之前**锁定。

## 0. 为什么另起目录（不覆盖历史）

`audit_cross_vendor_evaluator/` 已有一轮 EXECUTED 结果（vendor=OpenRouter/nvidia/nemotron-3.5-super-vl:free，verdict=CROSS_VENDOR_INCONCLUSIVE，因异厂 judge 源码含 `variant`/`negation` 标签词泄漏致三条件准入未过）。按 append-only / 不回改历史纪律，本轮**另起独立目录**，逐字节复制冻结输入（12/12 文件 sha256 一致），保留上一轮原封不动。本仓 `audit_cross_vendor_designer2/` 已有同构先例。

## 1. 冻结输入（逐字节复用，零漂移）

| 文件 | SHA256 前 12 | 说明 |
|---|---|---|
| prereg.json | `fbf66d3943d0` | §110 判据/门槛/裁决树，逐字节复用，不因换 vendor 改动 |
| manifest.json | `ba24cb00745b` | §107 冻结确认集清单 |
| scorer_key.json | `4ebe62abcd82` | gt/variant/deletion_class，私有，绝不下发异厂 |
| vendor_P0/samples_blind.json | `e7a65f4d2df0` | 18 条裸样本（P0/P1/P2 三份同哈希） |
| vendor_P{0,1,2}/purpose.md | `ba9fb3459c98`/`f8e2604f6148`/`5ab756723cc7` | 三目的叙事，逐字复用 §107 |
| call_vendor.py / engine.py / verify.py | `42c43ada82c7`/`5b6cf3b61718`/`7bf131008af2` | 调用/盲评/验证脚本，逐字节复用 |

## 2. 本轮唯一变量（vendor 维度）

| 项 | 值 |
|---|---|
| 厂商 | **DeepSeek**（与 Hunyuan 明确异厂，满足设计者厂商独立性这一维） |
| API base | `https://api.deepseek.com/v1` |
| model | **`deepseek-v4-pro`**（用户 2026-12-22 裁定） |
| 调用协议 | 三条件各一次全新无历史 chat completion；temperature=0；max_tokens=16000 |
| key 来源 | 用户上传区 `/root/uploads/1796195399347339910-svl-ds-api.txt`（指纹 `80a357a35b54`，与凭证清单一致） |
| key 纪律 | 仅经 shell 变量 `CROSS_VENDOR_API_KEY` 进 header；不回显、不入仓、不落日志、不留 manifest |

## 3. 型号核实（负面断言覆盖律）

用户口述"DS4.1flash"经实测**在该 API 不存在**：
- `/models` 返回且仅返回 `deepseek-flash`、`deepseek-v4-pro`；
- `/chat/completions` 实测 `deepseek-v4.1-flash` / `deepseek-v4.1` → HTTP 400，服务端明确报错 "supported model names are deepseek-flash, deepseek-v4-pro"；
- `deepseek-v4-flash`（别名）→ 200，后端重定向到 `deepseek-flash`；
- 用户裁定用 `deepseek-v4-pro`（200 实测通过）。

## 4. 判据与边界（完全继承 prereg，不改）

- PRIMARY≥0.8 / SECONDARY≤0.3 / P1.core≥0.9 / P0 地板 / 三条件准入全过 → CONFIRMED；否则按裁决树 PARTIAL/REFUTED/INCONCLUSIVE。
- 异厂仅生成 judge 源码；本 Agent 用冻结 gt 盲评重跑，不采信异厂自报 note。
- 源码含标签词泄漏（`variant`/`negation`/`ground_truth` 等）、id 硬编码、随机源 → 准入失败，该条件封顶 INCONCLUSIVE，不放宽。
- 即使 CONFIRMED 也不宣布 L3/absolute：仅"设计者"一维的厂商独立性；样本/gt/解释仍本 Agent；单次单集单厂商。仍 `l3=false / absolute=false`。

## 5. 诚实边界

本轮是一次真实的异厂 LLM 调用受控实验，但：① 不采信任何异厂自报能力声明；② 指标是本 Agent 冻结 gt 盲评的确定性结果，非 benchmark 能力证据；③ 结果不进 verdict、不翻三值、不自封等级；④ 终裁权在用户。
