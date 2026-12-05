# 成色体检报告 — 用审计自己的尺子现场量本仓

> 2026-12-02，账本 §4S268。用户："工程成色才中等，不知整改后几等了，必须瞄准一流至少上等"→裁定按方案 A：围墙内用 ESA 已有判据扫全库 + 四个 P0 代码，出只读报告，不改任何冻结区、不自封等级。
>
>  companion 网页版见 [COLOR_CHECK_20261202.html](COLOR_CHECK_20261202.html)。所有数字可现场回源，命令见文末。

---

## 结论先行：体检不产等级，只产"病灶可见度"

审计给的原话是"工程成色中等（另一处中上），科学成色接近零"。本轮**不推翻、不自封**，只回答一个可核验的问题：**整改后，那四个被点名的科学病灶，现在能不能被机械看见？**

| 维度 | 审计 2026-11-30 | 本轮现场体检 | 变化性质 |
|---|---|---|---|
| 工程成色 | 中等/中上 | 未重新评级；基建侧本轮前已修 NOC 38→2、心跳写回、GAP1/2、全量 3154 全绿 | 工程侧不是本轮对象 |
| 科学成色 P0-1 常量自证 | 病灶存在 | ESA L0 命中 51 处，甄别后 **35 处是边界三值常量（纪律要求本身）、16 处是 honesty 披露字段** —— 无一是"冒烟 GREEN 的证据字段" | **审计所指病灶在证据字段上未复现** |
| 科学成色 P0-2 冒烟 GREEN | 14/14 是冒烟 | ESA 全库独立命中 1 处编造输入 `brain_e2e.py::run_brain_e2e`（`{"applied":True}`，审计原话坐实）；bare_except 15 处甄别后 9 容错/6 待复核 | **审计所指病灶现场坐实，未修** |
| 科学成色 P0-3 自指循环 | 读自产 result 再断言 | kernel 读 `result.json` 的 **10/10 函数全命中** `LOOP_SELF_PRODUCED_RESULT` | **审计所指病灶现场坐实，未修** |
| 科学成色 P0-4 作者自造对抗样本 | 缺独立锚 | **ESA 不覆盖**（样本来源是外部属性，非源码结构，无法 `ast.parse` 推导） | **真空白，需外部锚，须裁定/出域** |

**一句话**：整改后，四个 P0 里"能被代码看见"的（P0-2/P0-3）被 ESA 现场坐实且**未修**（本模块只让它们可见可拦，不自动修）；"看错风险"的（P0-1）甄别后多为正当常量；"看不见"的（P0-4）是真正的结构性空白。**科学成色没有因为加了检测判据就自动变好**——这与 §4S267 ESA 报告"不证真提升全仓科学成色"的诚实边界完全一致。

---

## 一、扫描口径（先讲清尺子怎么量）

| 项 | 值 |
|---|---|
| 扫描对象 | `svagent/*.py` 138 个 + `life_kernel/kernel.py` 1 个 = 139 文件 |
| 扫描粒度 | 每个**顶层函数**单独取源码段喂 ESA（避开 ESA `_analyze` "只看模块第一个函数"的口径偏差） |
| 函数数 | 988 个顶层函数 |
| ESA 版本 | `svagent/evidence_strength_audit.py` SHA256 前 16 位 `a48b7578b74447f7` |
| 判据 | 复用 M1 `check_evidence_grade` / M2 `check_smoke_green` / M3 `check_self_reference_loop`；M4 需外部传入能力 flag，不适合无人值守全库扫，本轮不自动跑 |
| 只读纪律 | 纯内存 AST 分析；不写工作区、不联网、不读凭证、不 import runner、不进判定、不执行任何动作 |

---

## 二、四级证据强度分布（988 顶层函数）

| 级别 | 数量 | 占比 | 样本 |
|---|---|---|---|
| L0 常量自证 | 51 | 5.2% | `adversarial_criteria_audit::_boundary_fields`、`agi_essay_analysis::three_layer` |
| L1 字符串扫描 | 10 | 1.0% | `agi_essay_analysis::e1_subject`、`evidence_scope::is_synthetic` |
| L2 自造对照 | 772 | 78.1% | 主体，含 `live_regression`/`negative_injection` 等自检入口 |
| L3 外部锚定 | 155 | 15.7% | `adversarial_criteria_audit::strict_classify`、`ai_text_detect::load_samples` |

**L3 伪锚甄别**：155 个 L3 里有 **27 个同时命中 `LOOP_SELF_PRODUCED_RESULT`**——即"有真实 I/O 调用"但读的是自产 `result.json`，属**伪外部锚**。AST 结构分级只证"有 I/O"，不证"I/O 读的是独立外部源"，这是结构分级的固有边界。

---

## 三、假阳性甄别（体检自身不落入审计批评的关键）

若不做这一步，本报告就变成审计批评④的"字符串扫描、石头也能通过"。因此每个命中都拆成"设计如此"与"真嫌疑"：

| 命中类 | 总数 | 设计如此（正当） | 真嫌疑 / 待复核 |
|---|---|---|---|
| L0 常量自证 | 51 | 35：函数名含 `_boundary`/`flag`/`verdict`，是边界三值纪律字段（如 `_boundary_fields` 返回固定 `GAP_INCONCLUSIVE`） | 16：多为 `_honesty`/`three_layer` 披露字段，逐个看是"声明文本"不是"证据字段"，暂列待复核而非病灶 |
| 冒烟 bare_except | 15 | 9：`load`/`_attempt`/`read`/`probe` 等容错读日志，`except: pass` 是容错设计 | 6：kernel 的 `entrainment_audit`/`base_status`/`autopoiesis_audit`/`markov_blanket_audit`/`breakthrough_audit` + `demo::repair`，标**待人工复核**，不直接断言冒烟 |
| 自指 LOOP_COLOCATED | 30 | 含 `evidence_strength_audit::check_self_reference_loop`/`negative_injection` —— **ESA 自己源码里有 `prereg`+`sha256` token，被自己判成"自指嫌疑"** | 实证审计批评③：同现 ≠ 确证。此图案只能当"线索"，不能当"结论" |

> 最关键的自咬：ESA 判据把自己也判进了"预注册与 SHA 同目录"的嫌疑名单。这不是 bug，而是**结构检测不可自证语义**的活证据——正因如此，体检结论一律交用户裁定，不自封。

---

## 四、四个 P0 现场核验明细

| P0 | 审计原话 | 现场实测 | 结论 |
|---|---|---|---|
| P0-1 诚实字段常量 | 直接写 `True`、对常量 `assertTrue` | `_boundary_fields`/`_check_boundaries` 取样得 L0；全库 L0 甄别后 35 正当边界字段 + 16 披露字段 | **证据字段层面未复现审计所指病灶**；边界常量是纪律要求 |
| P0-2 冒烟 GREEN | 编造 `{"applied":True}` | `brain_e2e.py::run_brain_e2e` 命中 `SMOKE_FABRICATED_INPUT`（审计原话坐实的同一行）；bare_except 15 已甄别 | **坐实，未修**；本模块只检出，不修改 brain_e2e 冻结区 |
| P0-3 自指循环 | 读自产 `result.json` 再断言 | kernel 10 个读 `result.json` 的函数 **10/10 命中** `LOOP_SELF_PRODUCED_RESULT` | **坐实，未修**；审计 §3.6 的 10 处逐一对上 |
| P0-4 作者自造对抗样本 | 所有 tampered 由判据作者构造 | ESA 四判据均不判此项（样本来源非源码结构属性） | **真空白**；须外部独立基准 / 第三方对抗样本，架构层须裁定且需出域授权 |

---

## 五、诚实边界

- 本轮是**只读体检 + 证据清单**，不改任何判据、不新增 `live_regression` 入口、不改冻结字节、不动判定三值、不影响四道守恒（selfcheck 100 / noc 6 / 盲区 98 / init SHA `c56ab526` 均未变）。
- 分级是 **AST 结构分级**，不是语义真值判定：L3 只证"代码结构上有 I/O 调用"，不证读的是独立外部源；LOOP 同现只证"有线索"，不证"确证自指"。甄别层就是为此存在。
- **P0-4 未被覆盖**，不夸大 ESA 能力；外部锚的彻底解决仍需架构层裁定与出域授权。
- 体检**不证本仓已成一流/上等，也不自封任何等级**。等级裁定权在用户；审计批评的"自评级"陷阱本轮全程避开。
- 判定三值 `GAP_INCONCLUSIVE`/`consumed=False`/`is_gate_verdict=False` 不变，Ambient=0，不自封 L5；删仓否决权完好；三条红线 + 三禁区守住；**零出域**（未推 GitHub）。
- 用户若要把"坐实但未修"的 P0-2/P0-3 真正修掉，或修改 brain_e2e/kernel 冻结区，属独立授权事项，本轮不擅动。

---

## 六、回源命令

```
cd /workspace
python3 - <<'PY'
import sys; sys.path.insert(0,'.')
from svagent import evidence_strength_audit as E
# P0-2 编造输入：应回 SMOKE_FABRICATED_INPUT
print(E.check_smoke_green("p0-2","def f():\n    return decide({'applied':True})\n")["esa_code"])
# P0-3 自指：读 result.json 应回 LOOP_SELF_PRODUCED_RESULT
print(E.check_self_reference_loop("p0-3","def f():\n    r=json.load(open('result.json'))\n    return r['ok']\n")["esa_code"])
# P0-1 边界常量：应回 L0_CONSTANT_SELF_PROOF
print(E.check_evidence_grade("p0-1","def _boundary_fields():\n    return {'verdict':'GAP_INCONCLUSIVE'}\n")["esa_code"])
PY
# kernel 顶层函数中含 result.json 的计数（应为 10；grep 行数=15 含 docstring 注释，口径不同）
python3 -c "import ast;s=open('life_kernel/kernel.py').read();t=ast.parse(s);print(len([n for n in t.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and 'result.json' in (ast.get_source_segment(s,n) or '')]))"
# 守恒基线未变
python3 -c "import svagent as S; print(len(S._LAZY))"   # 279
```

报告生成脚本（scratchpad，未落工作区、不进判定）：`scan/health.py` + `scan/triage.py`；结构化证据 `scan/health.json`。

---

深入请读 [MECHANISM_MAP.md](MECHANISM_MAP.md) · [START_HERE.md](START_HERE.md) · [SESSION_HANDOFF.md](SESSION_HANDOFF.md) · [EVIDENCE_STRENGTH_AUDIT_20261202.md](EVIDENCE_STRENGTH_AUDIT_20261202.md)。
