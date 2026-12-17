# 交接（一键执行版）：夜间轨道环境指纹审计

> **给隔壁沙箱**：本文件完全自包含。它**不要求你访问主会话的任何文件、行号或 SHA**，也不引用"我这边的事实"作为你要核对的对象。你只需在**你自己的** `/workspace` 里执行下面**一节**的一个脚本块，把输出**原样**回传即可。`NOT_FOUND`、`UNAVAILABLE`、命令报错都是**合法结果**，照报不误——我要的就是你的真实现场，不是一份"对齐过"的答案。

- 交接时间：2026-12-16 19:3x GMT+8
- 交接方：主会话沙箱（`/workspace`，当前权威态 §4S696）
- 接收方：隔壁沙箱夜间轨道
- 用途：打破前几轮"文档对谁可见"的循环。改为两边各出一份确定性现场指纹，由用户比对。
- 边界：**只读、零写盘、不实现任何判据、不跑 `--persist/--catchup`、不编造输出**。

---

## 1. 详细诉求（逐条）

1. **只做一件事**：在第 2 节，把 `AUDIT_BEGIN` 到 `AUDIT_END` 之间的**全部命令整块复制**到你自己的终端执行。不需要理解它、不需要改它。
2. **原样回传**：把从 `########## AUDIT_BEGIN ##########` 到 `########## AUDIT_END ##########` 的**完整输出**（含所有行）一字不改贴回。
3. **失败照报**：任何一项显示 `NOT_FOUND` / `UNAVAILABLE` / `NA` / Python traceback，**都原样保留**——这正是我要的信息。不要因为"看起来不对"就重跑、修补或替换成你认为"应该"的值。
4. **不要前置判断**：不要在跑之前先下"这个功能应该不存在/应该存在"的结论。脚本自己会测，测出什么就回传什么。
5. **不要写盘、不要实现**：不新建 prereg、不新建探针、不改任何文件、不跑夜间脚本的写盘模式（`--persist` / `--catchup`）。本交接只要一份只读快照。
6. **报一下你看到的本文件**：脚本第 `HANDOFF_DOC_SHA256` 段会尝试找本交接文件并算 SHA。如果你的工作区里根本没有它（或名字不同），照报 `NOT_FOUND`——这本身就是关键证据，说明文档没投递到你那里。

---

## 2. 一键执行块（整块复制）

```bash
echo "########## AUDIT_BEGIN ##########"

echo "--- ENV ---"
echo "hostname=$(hostname 2>/dev/null || echo NA)"
echo "pwd=$(pwd 2>/dev/null || echo NA)"
echo "workspace_inode=$(stat -c '%i' /workspace 2>/dev/null || echo NOT_FOUND)"

echo "--- PY ---"
PYBIN=""
for c in python3.11 python3 python; do
  command -v "$c" >/dev/null 2>&1 && { PYBIN="$c"; break; }
done
echo "python_bin=${PYBIN:-NONE}"

echo "--- FILES_SHA256 ---"
for f in SESSION_HANDOFF.md tools/nightly_consolidation.py svagent/sleep_consolidation_gate.py LIVE_STATE_SNAPSHOT.json; do
  if [ -f "$f" ]; then echo "$f = $(sha256sum "$f" 2>/dev/null | cut -d' ' -f1)"; else echo "$f = NOT_FOUND"; fi
done

echo "--- HANDOFF_DOC_SHA256 ---"
for f in HANDOFF_NIGHTLY_ONECLICK_AUDIT_20261216.md HANDOFF_TO_NIGHTLY_SANDBOX_4S635_4S638_20261216.md; do
  if [ -f "$f" ]; then echo "$f = $(sha256sum "$f" 2>/dev/null | cut -d' ' -f1)"; else echo "$f = NOT_FOUND"; fi
done

echo "--- LIVE_ROUND ---"
if [ -n "$PYBIN" ] && [ -f LIVE_STATE_SNAPSHOT.json ]; then
  "$PYBIN" -c 'import json;print(json.load(open("LIVE_STATE_SNAPSHOT.json")).get("live_round","KEY_MISSING"))' 2>&1
else
  echo UNAVAILABLE
fi

echo "--- LEDGER_SECTION_MARKERS ---"
if [ -f SESSION_HANDOFF.md ]; then
  echo "4S635_marker: $(grep -n '^<!-- §4S635 -->' SESSION_HANDOFF.md 2>/dev/null | head -1 || echo NOT_FOUND)"
  echo "4S638_marker: $(grep -n '^<!-- §4S638 -->' SESSION_HANDOFF.md 2>/dev/null | head -1 || echo NOT_FOUND)"
else
  echo "4S635_marker: NOT_FOUND"
  echo "4S638_marker: NOT_FOUND"
fi

echo "--- SYMBOL_DEFS ---"
echo "run_catchup=$(awk '/^def run_catchup/{n++}END{print n+0}' tools/nightly_consolidation.py 2>/dev/null || echo NA)"
echo "plan_roster_from_history=$(awk '/^def plan_roster_from_history/{n++}END{print n+0}' tools/nightly_consolidation.py 2>/dev/null || echo NA)"
echo "plan_dynamic_roster=$(awk '/^def plan_dynamic_roster/{n++}END{print n+0}' svagent/sleep_consolidation_gate.py 2>/dev/null || echo NA)"

echo "--- CLI_FLAGS ---"
if [ -n "$PYBIN" ] && [ -f tools/nightly_consolidation.py ]; then
  "$PYBIN" tools/nightly_consolidation.py --help 2>&1 | grep -oE '\-\-(plan|catchup|roster-policy|persist)' | sort -u
else
  echo NA
fi

echo "########## AUDIT_END ##########"
```

---

## 3. 回传后会发生什么（你不用做）

- 用户会把你这份 `AUDIT_BEGIN…AUDIT_END` 输出，与主会话同款脚本的输出并排比对。
- **两份不同不算错**：如果两边的 hostname / inode / 文件 SHA 不同，就证明是两个隔离的 `/workspace`，前几轮"文档全不成立"的根因是**文档从未投递到你那边**，不是判据或文档缺陷。
- 如果两边 SHA 相同却结果不同，那才是真问题，到时再由用户裁定下一步。
- 你**不需要**据此实现、升级或修复任何东西——本交接只要一份只读快照。

## 4. 交接方声明值（仅供比对，**不是你要核对的目标**）

交接方自检时（2026-12-16 19:3x），同款脚本在**主会话**跑出的关键值是：`LIVE_ROUND=§4S696`、`run_catchup/plan_roster_from_history/plan_dynamic_roster` 三项定义计数均为 `1`、`CLI_FLAGS` 含 `--plan/--catchup/--roster-policy/--persist`。这些只是给用户做并排对照的参考，**你不用去"对齐"它，照你自己的实测回传即可。**

**关于环境指纹的重要提醒**：交接方在同一会话内两次执行，hostname/inode 都发生过变化（沙箱会被调度重建），所以 `ENV` 段的 hostname/inode **本来就不稳定、也不作为判据**。真正有判别力的是 `FILES_SHA256` 和 `HANDOFF_DOC_SHA256`——它告诉你那边看到的是哪一份文件、哪个版本。如果 `HANDOFF_DOC_SHA256` 显示 `NOT_FOUND`，就实锤了"这份交接文档从未投递到你工作区"，那前几轮的所有争议都到此为止。

> 本文件不写死自身 SHA（自指会导致写入前后 SHA 不一致的假象）；你要回传的 SHA 由脚本在你那边现算，才有意义。

---

*交接方：主会话沙箱 · 2026-12-16 · 本交接为自包含只读审计，不写盘、不实现判据、不碰冻结面与三值六字段；终裁权在用户。*
