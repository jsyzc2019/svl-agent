# Shift-Left 缺陷修复手册（§4S839，2026-12-28）

> 用户项目 0 原话：
> **Fix this and shift left. What could have caught this before I did? Add that, and show me that it fails without your fix.**
>
> 用户裁定（2026-12-28 23:32 GMT+8）：把这套做法**纳入本仓工作流程**，不是只写一句提醒。

一手依据：`audit_shift_left_20261228/`（推文 JSON、博客 HTML/文本、`agent-skills` 14 份关键文件、51 条逐字唯一锚点 `verbatim_anchors.json`、分析前锁 `prereg.json`）。

---

## 一、什么时候触发

任一缺陷在下列任一环节被捕获后，**修根因的同时**必须执行本手册：

- 用户/评审指出（例如「M9 为什么没实跑结果」）
- 守卫测试失败、全量 pytest 红
- manifest/旁车/精确计数校验失败
- 推送、云端回源、抓取等运行时失败
- 自己读代码时发现潜在错误

对应治理条款：`AGENTS.md` §8 与 `RULE: AGENTS-RED-002`（`must:shift_left_with_red_green_witness`）。

## 二、四步动作

1. **问最早捕获点**：什么检查能在我（人工评审）之前捕获它？
2. **加检查**：按下方阶梯选最早可自动执行的一层；已有检查就直接路由过去。
3. **证红→绿**：先在未修复版本上看到真实失败，再在修复版本上看到通过。
4. **删被覆盖的指令**：`AGENTS.md`/`CLAUDE.md` 中被新检查覆盖的请求行删掉，只留检查表达不了的上下文与主观判断。

## 三、检查阶梯（越靠前越早、越便宜）

| 层级 | kind | 何时被 agent 看到 | 典型做法 | 备注 |
|---|---|---|---|---|
| 0 | `type_check` | 保存即见 | `tsc --noEmit` / `mypy` / 类型注解 | 能靠类型表达就不写测试 |
| 1 | `lint_rule` | 保存即见 | eslint/ruff 规则、架构边界规则 | 「A line in CLAUDE.md is a request. A failing build is a check.」 |
| 2 | `unit_guard` | 任务结束前 | 回归守卫测试（本仓 pytest） | 默认首选可执行回归方式 |
| 3 | `property_test` | 任务结束前 | 属性/不变量测试 | 多个输入形态同一规则 |
| 4 | `ci_gate` | CI | 全量校验、manifest、双闸门 | 最后一道自动门 |
| 5 | `review` | 人工 | 代码评审 | **不算检查**，记录停在 review 会被拒绝 |

特殊：并发/协议类缺陷可更左移到设计期（原推文提到 TLA+）；本仓无 TLA+ 工具链，不虚构已接入，只保留为可选建议。

## 四、红→绿见证契约（本仓硬门）

一条 witness 必须同时满足：

- `without_fix = "failed"` 且退出码非 0（对 pytest，必须是 **1 = 断言失败**）
- `with_fix = "passed"` 且退出码为 0
- `error`（导入错误、收集错误、超时、退出码 2/5）**不算红**
- 「修复前就通过」的检查**什么也没证明**，必须拒绝

依据：推文末句「A check is only a check when you've seen it fail.」；`agent-skills` 的
`constraint-driven-development` 也要求「run its actual CI command against a known violation and a clean control」，其 `quality-gate.mjs` 用 `exit 2` 表示报告不可用、绝不读成通过。

## 五、工具用法

```bash
# 1. 生成原话模板与四步动作（可直接贴给后续 agent/自己）
python3.11 tools/shift_left.py prompt --error "endpoint 漏了 permission check"

# 2. 选最早检查（给候选 JSON）
python3.11 tools/shift_left.py select --candidates candidates.json

# 3. 校验一条缺陷记录（必须 ACCEPTED 才算完成修复）
python3.11 tools/shift_left.py validate --record my_record.json

# 4. 实跑红→绿见证（临时目录复制 with_fix 源 + revert_patch 生成 without_fix 源）
python3.11 tools/shift_left.py witness \
  --spec audit_shift_left_20261228/witnesses/red_green_witness_spec.json \
  --out audit_shift_left_20261228/witness_proof.json

# 5. append-only 落账（校验不过不写）
python3.11 tools/shift_left.py record --record my_record.json
```

记录 JSON 最小结构（字段含义见 `svagent/shift_left_gate.py`）：

```json
{
  "defect": "一句话缺陷",
  "caught_at": "human_review | unit | integration | runtime",
  "check_kind": "type_check | lint_rule | unit_guard | property_test | ci_gate",
  "check_ref": "tests/test_xxx.py::test_yyy",
  "earliest_possible_kind": "unit_guard",
  "witness": {
    "without_fix": "failed", "without_fix_exit_code": 1,
    "with_fix": "passed", "with_fix_exit_code": 0,
    "command": "pytest -q tests/test_xxx.py::test_yyy"
  }
}
```

已落第一条真实记录：`audit_shift_left_20261228/shift_left_record_20261228.json` →
`life_kernel/data/shift_left_log.jsonl`（1 行）。每周制约普查 `weekly_*.json` 的 `shift_left`
栏只读统计 accepted/rejected，不改判据、不并入 QUICK `all_ok`。

## 六、指令瘦身规则

- 请求型（`request`）且已被某检查覆盖的 `AGENTS.md`/`CLAUDE.md` 行 → **删除**，用检查替代。
- 上下文（`context`）与主观判断（`subjective`）→ 保留（检查表达不了）。
- 未被覆盖的请求行 → 先问能否转成检查；不能才保留。
- 既有 `svagent/instruction_placement_honesty_gate.py` 仍负责载体/范围/200 行预算；本工具只做「被检查覆盖→删行」这一判断，不替代它。

调用示例：

```python
from svagent.shift_left_gate import prune_instructions
r = prune_instructions(
    instructions=[{"id": "R1", "kind": "request", "text": "Always add a permission check"}],
    checks=[{"ref": "tests/test_endpoint_permissions.py", "covers": "permission check"}],
)
# r["decisions"][0]["action"] == "DELETE_COVERED_BY_CHECK"
```

## 七、边界与反模式

- 不把「再写一句提醒」当检查；不把检查停在人工评审。
- 不伪造红：导入错误/collection error 不是断言失败。
- 不把回放消融当真实线上收益；不自动采纳、不进 verdict、不动冻结面。
- 本仓无 `.git`，不移植 `agent-skills` 的 `floor-guard.mjs`（依赖 `git merge-base`）；只借其 exit code 纪律与「已知违规必须失败、干净对照必须通过」。
- 新检查应真正挂在本仓会运行的路径（pytest / status --quick / 周检 / 推送预检），否则只是纸面检查。
