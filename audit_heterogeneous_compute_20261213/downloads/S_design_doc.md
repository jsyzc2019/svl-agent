# 异构计算判据 HC —— 代码级实现方案（待裁定）

> 设计稿 · 2026-12-13 · 尚未实现、未建 gate、未进判定、未推送
> 触发：用户对《Transformer 魔改方向》思考报告的追问——"分分合合符合演绎→归纳→演绎的研究规律。如果你来推进，如何代码级实现，可以将成果用在本仓。"
> 纪律：本仓是判据库，不是神经网络训练框架。所谓"代码级实现"= 把魔改原则**判据化**为可执行、可证伪的只读探针（机制代码化，非纸面映射），而非真的训练一个异构 Transformer。

---

## 0. 把"演绎→归纳→演绎"编码成架构

用户点出的研究规律，正好对应本仓通用探针骨架的三段结构：

| 研究环节 | 含义 | 代码对应 | 本设计中的落点 |
|---|---|---|---|
| **演绎**（一般→特殊） | 从 Pascanu 一般假说推出可检验维度 | 受控枚举 + `check_d1..d4()` | 四条魔改主线 = 四个受控维度 |
| **归纳**（特殊→一般） | 从四个维度收敛出一致性规律 | `check_d5_consistency()` 交叉校验 | "合"：维度之间是否自洽 |
| **再演绎**（一般→特殊） | 把归纳出的规律打回具体失败点 | `audit()` 短路取首红 + `live()` 逐机制画像 | 首红即最根本缺陷；live 把规律套回本仓机制 |

**这就是"分分合合"的代码化**：分（d1-d4 各查一维）→ 合（d5 校验一致性）→ 再分（audit 首红定位到某一维；live 逐机制出画像）。三段缺一，就成了躺着的判据（僵尸）。

---

## 1. 落点文件（本仓惯例，全部只读候选）

| 文件 | 作用 |
|---|---|
| `svagent/heterogeneous_compute_gate.py` | 主探针，探针名 `HC` |
| `tests/test_heterogeneous_compute_gate_20261213.py` | 守卫测试（可证伪） |
| `audit_heterogeneous_compute_20261213/{sources,prereg,result}.json` | 证据链（prereg 先于代码锁定） |
| `SAFARI_HETEROGENEOUS_COMPUTE_20261213.md` | 报告 + BIA 对照 |

不注册 `_LAZY`、不进 verdict、不翻三值六字段、不自封 GREEN、不联网、不 spawn、不读 key。

---

## 2. 数据模型：受控枚举 + 真 bool 六字段

```python
ROUTE  = {"FULL_SOFTMAX", "SPARSE_RETRIEVAL", "LINEAR_STATE", "GATED_RW", "HC.INVALID_INPUT"}
MEMORY = {"WEIGHT_ONLY", "EXTERNAL_INDEXED", "TIERED", "IDENTITY_ANCHORED", "HC.INVALID_INPUT"}
DEPTH  = {"FIXED", "CONVERGENCE_STOP", "DIFFICULTY_GATED", "RECURRENT_STEP", "HC.INVALID_INPUT"}
CREDIT = {"GRADIENT_TUG", "REG_ANCHOR", "ADDRESS_WRITE", "GATED_UPDATE", "HC.INVALID_INPUT"}

SIX_FIELDS = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}

def _six_ok(s: dict) -> bool:
    # 真 bool 逐字段，不用 all(x is True)——六字段有真有假
    return all(isinstance(s.get(k), bool) and s[k] is v for k, v in SIX_FIELDS.items())
```

**反伪装**：任何字面串、整数（如 `1` 冒充 `True`）、越界枚举一律 `HC.INVALID_INPUT`，不放水。

---

## 3. 四个演绎维度（分）

每个 `check_*()` 返回 `{code, detail}`，`code ∈ {"GREEN","RED","HC.INVALID_INPUT"}`。

```python
def check_d1_route(subj):
    """信息路由：是否有显式选择/压缩，而非全量均匀交互。"""
    v = subj.get("route")
    if v not in ROUTE: return _invalid("route")
    if v == "FULL_SOFTMAX": return red("baseline: 全量交互，未见路由演化")
    if v == "SPARSE_RETRIEVAL" and not subj.get("indexer"):    return red("稀疏但无索引器证据")
    if v == "LINEAR_STATE"   and not subj.get("state_bound"):  return red("线性态无容量上界")
    if v == "GATED_RW" and not (subj.get("erase_gate") and subj.get("write_gate")):
        return red("门控读写未解耦擦除/写入")
    return green()

def check_d2_memory(subj):
    """记忆分层：存储是否与计算解耦、可寻址。"""
    v = subj.get("memory")
    if v not in MEMORY: return _invalid("memory")
    if v == "WEIGHT_ONLY": return red("baseline: 知识全压权重")
    if v == "EXTERNAL_INDEXED" and not subj.get("addressable"): return red("外置记忆不可寻址=摆设")
    if v == "TIERED" and len(subj.get("tiers", [])) < 2:          return red("声称分层但仅一档")
    if v == "IDENTITY_ANCHORED" and not subj.get("layer_wise"):   return red("身份未逐层注入")
    return green()

def check_d3_depth(subj):
    """自适应深度：计算步数是否由输入/收敛决定。"""
    v = subj.get("depth")
    if v not in DEPTH: return _invalid("depth")
    if v == "FIXED": return red("baseline: 固定层数")
    if v == "CONVERGENCE_STOP" and not subj.get("delta_stop"):   return red("收敛停止无状态差信号")
    if v == "DIFFICULTY_GATED" and not subj.get("difficulty"):   return red("难度门控无难度信号")
    if v == "RECURRENT_STEP" and not subj.get("same_layer_kv"):  return red("递归未复用本层表示")
    return green()

def check_d4_credit(subj):
    """信用显式化：是否有非梯度通道（本探针的核心论断）。"""
    v = subj.get("credit")
    if v not in CREDIT: return _invalid("credit")
    if v == "GRADIENT_TUG": return red("baseline: 纯梯度拔河=Pascanu 所说的笨拙")
    if v == "REG_ANCHOR"   and not subj.get("curvature"):   return red("正则锚定无曲率依据")
    if v == "ADDRESS_WRITE" and not subj.get("non_grad_write"): return red("寻址写入仍走梯度")
    if v == "GATED_UPDATE" and not (subj.get("erase_gate") and subj.get("write_gate")):
        return red("门控更新未解耦")
    return green()
```

d1/d2/d3 的 `baseline` 档不是 `INVALID`，而是 **RED 且标注"未见演化"**——这体现诚实：标准 Transformer 是合法对象，只是没有魔改特征。

---

## 4. 归纳维度（合）：交叉一致性

```python
def check_d5_consistency(subj):
    """合：维度之间是否自洽。这是归纳步，抓"声称与实现脱节"。"""
    m, c = subj.get("memory"), subj.get("credit")
    r, cd = subj.get("route"), subj.get("depth")
    if m in ("EXTERNAL_INDEXED", "TIERED") and c == "GRADIENT_TUG":
        return red("声称记忆分层却仍靠梯度写权重：外置记忆是摆设")
    if r == "GATED_RW" and c != "GATED_UPDATE":
        return red("门控路由但信用非门控：读写无解耦信用通道")
    if cd == "CONVERGENCE_STOP" and not subj.get("delta_stop"):
        return red("收敛深度与停止信号脱节")
    return green()
```

**d5 是整套设计的灵魂**：它编码的正是"分分合合"里的"合"——单个维度都绿，组合起来可能自相矛盾。没有它，四个维度就是四个僵尸判据。

---

## 5. 再演绎：audit 短路 + live 画像

```python
PRIORITY = ["d4_credit", "d5_consistency", "d3_depth", "d2_memory", "d1_route"]

def audit(subj):
    results = {k: CHECKS[k](subj) for k in PRIORITY}
    for k in PRIORITY:                 # 短路取首红，不加权、不求和
        if results[k]["code"] != "GREEN":
            return {"flag": "HC_PROBE_SCORED", "first_red": k, "detail": results}
    return {"flag": "HC_PROBE_SCORED", "first_red": "NONE", "detail": results}
```

- 优先级：`d4 信用`（核心论断）→ `d5 一致性` → `d3 深度` → `d2 记忆` → `d1 路由`。首红即最根本缺陷。
- `flag=HC_PROBE_SCORED`，**不自封 GREEN**（沿用本仓"候选≠采用"纪律）。
- `selfcheck()`：受控枚举正反例、字面串/整数伪装、六字段真 bool、短路顺序、越界 INVALID。
- `live()`：**把本仓既有机制喂进去画像**——`gain_attribution_probe`→credit、`sleep_consolidation_gate`→memory/tiered、`online_repair_honesty`→credit、`goal_verifier_loop`→depth。这就是"成果用在本仓"的落点（见 §7）。

---

## 6. 守卫测试设计（可证伪）

`tests/test_heterogeneous_compute_gate_20261213.py`，覆盖：
1. 四维受控枚举正反例（每维 GREEN/RED/INVALID 各一）
2. 字面串/整数/越界一律 `INVALID`（防自命中）
3. 六字段真 bool，整数 `1` 冒充 `True` 被拒
4. 短路顺序：构造多维红，断言首红为 d4
5. d5 矛盾构造：m=TIERED & c=GRADIENT_TUG → 首红 d5
6. 多 seed 稳定（0/1/2/42/random）
7. 冻结面 5 项哈希 + 三值恒定 + manifest 无关回归
8. **反僵尸断言**：`live()` 必须真跑、必须有非 NONE 输出、AWAKE 数 > 0（否则探针自己成僵尸）

---

## 7. "成果用在本仓"——三层落地（诚实边界）

| 层 | 做法 | 能不能 |
|---|---|---|
| **判据层（能）** | 四维度判据化，成为本仓第 N 个只读候选；夜间巩固轨道自动把它AST扫描+真跑，进 AWAKE/NO_CONTRACT 分级 | ✅ 立即可用 |
| **自画像层（能）** | `live()` 把本仓既有机制映射到四维，产出"本仓在四个魔改维度上的诚实画像"——哪些维度有对应关系、哪些是结构性缺项 | ✅ 立即可用，且可证伪 |
| **对照层（能）** | 与既有信用分配探针（`gain_attribution_probe`/`error_first_attribution`/`online_repair_honesty`）形成"原则↔实例"对表 | ✅ 立即可用 |
| **训练层（不能）** | 真的训练一个异构 Transformer | ❌ 范畴外：本仓是判据库、内核不联网不 spawn，无训练 substrate |

**关键诚实声明**：本仓做的是"判据层的信用分配诚实度"，与神经网络的梯度信用是**不同 substrate**。HC 探针判的是"一个机制是否体现了显式信用/记忆分层/自适应深度的原则"，不是"它能否替代梯度下降"。不可混称，不可外推为"本仓实现了异构 Transformer"。

---

## 8. 推进清单（若裁定执行，即走一轮完整 Safari）

1. 现场核验 `status --quick`，读 OPERATING_AUTHORITY / PUSH_POLICY
2. 一手取证：综述原文 + 十篇论文 abs 落盘、SHA256、写 `sources.json`
3. **先锁 `prereg.json`**（四维+一致性、受控枚举、反例、verdict 恒 `CODE_INTEGRATED_CANDIDATE`），早于任何代码
4. 编译 `heterogeneous_compute_gate.py`（严格同构本仓骨架）
5. 守卫测试 + 相关既有零回归
6. `result.json`（sha 32/64 位补全、verdict 恒定）+ 报告 + 账本 append `§4S636`
7. `build_readme_stats --write` 刷计数 → 重建 manifest → 全量 pytest
8. 双闸门 `LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE` → API 推送（禁 force、token 仅内存记指纹）→ 逐 blob 回源

---

## 9. 待裁定项

- 是否按 §8 走完整 Safari？（新建 gate 会改变计数、需全量 pytest 与推送）
- 探针命名 `HC` / 文件 `heterogeneous_compute_gate.py` 是否认可？
- d1-d3 的 `baseline` 档判为 RED（而非 INVALID）是否符合预期？

终局裁定权在用户。未获裁定前，本文件只是设计稿，不落地为可执行代码。
