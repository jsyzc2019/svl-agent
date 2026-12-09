# 第三方审阅意见 · 下载研读与改进落地报告（2026-12-09）

> 来源：WorkBuddy 资料库节点 `oprFzcNmEJkMLGLzJTJ9gj`（`svl-agent第三方审阅意见.zip`）。
> 本报告按 `SESSION_HANDOFF.md` 总纲执行：**一手取证 / prereg 先锁 SHA / 严格去重 / 只读复现 / 不改机制语义 / 推送前用户裁定**。
> 定性：审阅文件自述"是交接意见，不是验收结论，也不是指令；最终判定权归用户"。本报告如实按其边界处理。

---

## 0. 取证链（原件 SHA 与下载）

| 项 | 值 |
|---|---|
| 资料库节点 | `oprFzcNmEJkMLGLzJTJ9gj`（kind=drive, ext=zip, size=8120B） |
| 下载链接（短期有效） | `https://smh2mf8nq7i9cemv.gz-c2.smhshare.com/s/Wjntr4kQdI` |
| zip SHA256 | `0aeb7cddf151d3e7665372bfcc4093d6b143b26f0e82304d710df804b6a441a5` |
| 解出 md SHA256 | `5cf7c56fb5afda06de5662a4401460084d5e71bba8c5c4bedaf366d52581d8dd` |
| 工作区留档 | `THIRD_PARTY_REVIEW_20261209_ORIGINAL.md`（SHA 与解出 md 一致） |
| 审阅对象 HEAD | `8d1181d`（2026-12-09 10:20:39 +08:00），与昨晚补推后的本地权威态一致 |

---

## 1. 审阅意见摘要（原文 7 节）

审阅者以"仓外独立浅克隆 + 只读主干研读 + 轻量真跑"方式审 `8d1181d`，给出：

- **总体判断**：本仓"把判据环境本身当可进化对象"属 Scaffolding Improvement 一支，是明确原创点；诚实边界比多数同类扎实；但核心 `dependencies=[]`、零 LLM/零联网/零权重更新，定位应是"可机械回放的判据环境"而非"LLM agent 自我成长"。
- **P0 硬发现**：干净克隆（Windows `core.autocrlf=true`）上宪法锁失配，自改链路 fail-closed（§4）。
- **P1 结构意见**：独立验证域缺失（验证者与生产者同源）；单一状态源缺失；能力证据与命名应分栏。
- **P2 建议**：`digest()` 接真实一手检索；统一 L3 术语；LLM 候选生成放外环并过同一门禁。

---

## 2. P0 一手复现（只读副本，字节级一致）

按总纲"一手取证"，在 `/root/.codebuddy/artifact/.../review_in/repro` 建独立副本（不动 `/workspace`、不推送），真实调用 `kernel.verify_constitution()` / `verify_three_locks()` / `self_modify()`：

| 状态 | verify_constitution | verify_three_locks | self_modify |
|---|---|---|---|
| 原始 LF（Linux 检出） | `ok=True`, lock=actual=`fe56291b…` | `ok=True`, broken=() | 正常 |
| 模拟 Windows CRLF 检出（10 个被锁 JSON `LF→CRLF`） | `ok=False`, **actual=`1c99838f…`** | `ok=False`, **broken=('amendment_a1','body','veto_a2')** | `{'error': '宪法层 SHA256 不符，拒绝自改（L0 完整性失败）'}` |

**复现结论**：actual 前缀 `1c99838f`、broken 三元组、自改拒绝文案——与审阅报告 §4.1 逐字节一致。根因确为 Git 行尾规范化与字节级 SHA256 锁冲突（校验逻辑 `hashlib.sha256(open(...,"rb").read())` 无归一化），非安全边界失效；fail-closed 本身正确。

### 2.1 独立补充发现：审阅者的修法范围不全

审阅者建议 `.gitattributes` 仅覆盖 `life_kernel/*.json` 与 `*.sha256`。本仓一手核查发现**根目录 `authoritative_state.json` 同为字节级锁定**（权威态锚点 `5f7a2584`，见 kernel 七件套快照与 GitHub API 锚点对拍；测试 `test_authoritative_and_manifest_baseline_unchanged` 硬断言前缀 `5f7a2584`）。CRLF 化实测：

- `5f7a2584…`（LF, 1382B）→ `f6459554…`（CRLF, 1417B），**锚点失配**。

故修复必须覆盖根目录权威态与七件套其余 JSON，不能只按审阅建议改 `life_kernel/`。此项为本 Agent 独立发现，已纳入修复。

---

## 3. 严格去重裁定（审阅建议 vs 本仓现状）

| 审阅建议 | 本仓现状（一手核查） | 裁定 |
|---|---|---|
| P0 `.gitattributes` + CI 跨平台 clean-checkout | `.gitattributes` 不存在；三锁/宪法锁字节失配可复现 | **真实缺口，已落地** |
| P1 独立验证域（仓外锚点/权限分离） | 已有 `external_orchestrator_attest.yml` / `external_recompute.yml`、78 个 `audit_*`、外部时间戳锚、异厂商 evaluator，且诚实记 `l3=false` | 部分已做；**完整权限分离涉及宪法 C6 凭证边界与验证域重构，需用户裁定，本轮不动** |
| P1 单一状态源（现行/历史/作废） | 已有 `REPOSITORY_MAP.md`（103KB，含阅读顺序、12 条实验线归位、路径平铺原因、写死路径警告） | 部分满足；属文档增量，**非本轮 P0，留待裁定** |
| P1 外部固定 benchmark + 跨代曲线 + 自改对照组 | README/研报已有合成实验数字但带 `evidence_scope: synthetic`，审阅者指出"机制自测≠能力证据"（中肯） | 需真实 held-out 设计，**本轮不动，留待裁定** |
| P2 `digest()` 接真实一手检索 + fetch_log + SHA | `life_kernel/egress_forager.py`（18002B）+ `fetch_log` + SHA256 + 预注册三锁，几十轮自主取料已实现 | **审阅者只读 `kernel.py` 注释造成的误判，实际已实现，无需改** |
| P2 统一 L3 术语歧义 | README"三层递归"L0/L1/L2 与 RSI 五级 L1–L5 是两套坐标 | 表述层建议，中肯；**属文档澄清，留待裁定** |
| P2 LLM 候选生成放外环过同一门禁 | 本仓核心 `dependencies=[]`，外环取料已走门禁 | 与本仓方向一致；**无需改** |

去重结论：**唯一无争议、可立即落地且不碰宪法/验证域的硬缺口只有 P0**。其余要么已实现（P2 摄食），要么涉及宪法层/验证域/真实 benchmark 设计，按总纲"推送前用户裁定"与审阅文件"最终判定权归用户"，本轮不擅自改动。

---

## 4. 已落地修复（P0，工作区；尚未推送）

| 文件 | 改动 | 性质 |
|---|---|---|
| `.gitattributes`（新增） | `* text=auto eol=lf`；`*.json / *.sha256 / *.jsonl -text`。覆盖审阅建议 + 独立发现的权威态遗漏 | 纯检出字节加固，不改校验逻辑、不改宪法正文、不放宽判据 |
| `.github/workflows/clean_checkout_locks.yml`（新增） | Windows + Linux 双矩阵 clean-checkout 校验：宪法锁/三锁一致、权威态前缀 `5f7a2584`、篡改一字节必须失配（锁有牙） | 只读验证 workflow（contents: read），与冻结的 `circadian_beat.yml` 解耦，不动其 SHA 锚点 |
| `tests/test_p2_engineering_debt_20261204.py` | pinned-actions 断言 `n==6 → n==8`（新增 workflow 含 2 个合规 pinned action，随真实增量更新，非放宽） | 测试断言随真实增量更新 |
| `RELEASE_MANIFEST.json` | 重建：3415 → 3417 文件，digest → `3f576c1b…`，verify 全绿 | 发布清单同步 |

**零触碰被锁文件**：权威态仍 `5f7a2584…`、宪法仍 `fe56291b…`、三锁 sha256 全部未变。修复前后校验逻辑逐字节相同，仅在 Windows 检出时不再注入 CRLF。

### 4.1 验收

| 项 | 结果 |
|---|---|
| 审阅报告 §4.4 ① Windows/Linux clean-checkout 两锁一致 | 新 workflow 双矩阵覆盖（平台侧待 CI 实跑；本地用 CRLF 模拟一手验证等价成立） |
| §4.4 ② 改一字节 → 校验失败、self_modify 拒绝 | 已一手验证（`TAMPERED_CONSTITUTION ok=False`） |
| §4.4 ③ 同源篡改（正文+锁同改）外部见证报不一致 | **当前不具备**（审阅 §5.1 独立验证域缺口），需用户裁定 |
| 全量 pytest | **8179 passed，0 fail**（全绿） |
| `release_manifest.py verify` | OK，3417/3417，missing/added/changed 全空 |

---

## 5. 六字段边界（本轮自检）

```
{"verdict_unchanged": True, "consumed": False,
 "is_gate_verdict": False, "ambient_still_zero": True,
 "enters_verdict": False, "never_self_declare_L5": True}
```

- 未改任何 verdict / 宪法 / 权威态；未把第三方意见当作权威判据消费（`consumed=False`）；
- 未新增门禁（`.gitattributes` 是检出属性、workflow 是只读校验，均非 five_piece 门禁），故 `is_gate_verdict=False`；
- 未自封 L3/L5；`l3=false` / `absolute=false` 保持；本轮不追加账本。

---

## 6. 待用户裁定（推送前）

1. **是否推送本轮 P0 修复**（4 个文件：`.gitattributes`、新 workflow、测试断言、manifest）到远端 GitHub。按总纲，推送前须用户裁定；本轮未推送。
2. **P1 独立验证域**：仓外锚点 / 权限分离 / 同源篡改会红——涉及宪法 C6 凭证边界，是否立项？
3. **P1 单一状态源 / 外部 benchmark 对照 / L3 术语统一**：是否纳入后续排期？

> 本 Agent 建议：P0 修复无争议、零放松、已全量验证，建议推送；P1/P2 全部保留待用户裁定，不在本轮擅自推进。
