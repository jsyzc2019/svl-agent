# -*- coding: utf-8 -*-
"""§4S841 流程型 skill 工作流门（Δ>0 消融证据 skill 引入本仓工作流）。

一手源：audit_skill_ablation26_20261228/summary_20261228.json（真实 LLM 两臂
对照消融，judge Δ 为 deepseek-chat advisor-only 评分）；一手材料落盘
audit_skill_ablation26_20261228/agent_skills_evidence/（逐文件 .sha256）。

用户裁定（2026-12-29）：「把 Δ>0 的流程型 skill 引入本仓工作流」。

引入名单（delta_judge_mean > 0 且属过程纪律类流程型，7 项）：
  constraint-driven-development  +0.7111 (3W/0T/0L)
  using-agent-skills             +0.3333 (1W/0T/0L)  ← 元技能：路由
  source-driven-development      +0.3333 (1W/0T/0L)
  documentation-and-adrs         +0.2411 (3W/1T/0L)
  test-driven-development        +0.1583 (2W/2T/1L)
  spec-driven-development        +0.1000 (1W/1T/0L)
  shipping-and-launch            +0.0833 (2W/2T/0L)
不引入：performance-optimization(+0.5)/idea-refine(+0.375) 单 eval 弱证据且
非流程型；api-design/code-simplification/security Δ<0 反降；Δ=0 平局项。

严格去重（不重造既有门）：
  - svagent/shift_left_gate.py（§4S839）：红→绿见证本体；本模块 TDD 门只做
    桥接调用，不复制其判据；
  - PUSH_POLICY.md 双闸门 / tools/status.py：发版守卫本体；shipping 门只做
    清单编排，不放宽不重复判定；
  - 本仓 handoff append-only 纪律：ADR 门的 append-only 检查是通用化实现，
    不改动 handoff 任何历史行。

边界（advisor-only）：
  - 全部函数为确定性纯函数（stdlib-only，不联网、不 spawn、不写盘）；
  - 输出默认不进判定链、不自动采纳、不碰冻结面、不翻 verdict；
  - 本模块是工作流提示与结构检查层，终局裁定权归用户。

七个确定性纯函数 / 元函数：
  1. route_task           —— 任务→流程路由（using-agent-skills 元技能机制化）
  2. check_constraints_declared —— 方案须先列约束清单（constraint-driven）
  3. check_spec_before_impl    —— 实现前须有含验收判据的 spec（spec-driven）
  4. check_tdd_witness         —— 红→绿见证桥接（test-driven）
  5. check_adr_entry / check_append_only —— 决策三段落账+只增不改（documentation-and-adrs）
  6. check_source_citations    —— 外部断言须带一手源引用（source-driven）
  7. launch_checklist          —— 发版前清单编排（shipping-and-launch）
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# 元数据：引入名单与一手消融证据（summary_20261228.json 抄录，逐字不改数字）
# ---------------------------------------------------------------------------

WORKFLOWS: Dict[str, dict] = {
    "constraint-driven": {
        "skill": "constraint-driven-development",
        "delta_judge_mean": 0.7111,
        "delta_lex_mean": 0.2602,
        "wins": 3, "ties": 0, "losses": 0,
        "trigger": "启动项目/重大功能且无成文质量底线；Agent 为达标静默降低检查",
        "contract": "方案/任务产物必须先列约束清单（红线/判据/阈值），再谈实现",
    },
    "using-agent-skills": {
        "skill": "using-agent-skills",
        "delta_judge_mean": 0.3333,
        "delta_lex_mean": 0.2223,
        "wins": 1, "ties": 0, "losses": 0,
        "trigger": "每次任务启动决定适用流程（元技能）",
        "contract": "任务先路由到流程再动手；默认假设须显式声明（Surface Assumptions）",
    },
    "source-driven": {
        "skill": "source-driven-development",
        "delta_judge_mean": 0.3333,
        "delta_lex_mean": -0.3254,
        "wins": 1, "ties": 0, "losses": 0,
        "trigger": "对外部库/框架/文献做出断言或实现",
        "contract": "每个外部断言须带一手源引用（路径+SHA / URL / 官方文档）",
    },
    "documentation-and-adrs": {
        "skill": "documentation-and-adrs",
        "delta_judge_mean": 0.2411,
        "delta_lex_mean": 0.1275,
        "wins": 3, "ties": 1, "losses": 0,
        "trigger": "做出难逆转的技术/治理决策",
        "contract": "决策落 ADR 三段（背景/决定/后果+状态），落账 append-only",
    },
    "test-driven": {
        "skill": "test-driven-development",
        "delta_judge_mean": 0.1583,
        "delta_lex_mean": 0.1219,
        "wins": 2, "ties": 2, "losses": 1,
        "trigger": "实现逻辑/修缺陷/改行为",
        "contract": "红→绿见证（桥接 svagent.shift_left_gate.validate_witness）",
    },
    "spec-driven": {
        "skill": "spec-driven-development",
        "delta_judge_mean": 0.1000,
        "delta_lex_mean": 0.2369,
        "wins": 1, "ties": 1, "losses": 0,
        "trigger": "新项目/新功能/重大变更且需求尚不成文",
        "contract": "实现前须有成文 spec 并含验收判据；未验证不进下一阶段",
    },
    "shipping-and-launch": {
        "skill": "shipping-and-launch",
        "delta_judge_mean": 0.0833,
        "delta_lex_mean": 0.0827,
        "wins": 2, "ties": 2, "losses": 0,
        "trigger": "发版/推送/交付前",
        "contract": "发版前逐项过清单（测试/manifest/双闸门/回源对拍），不全绿不推",
    },
}

# 评审/路由用展示顺序：按 delta 降序
WORKFLOW_ORDER: List[str] = sorted(
    WORKFLOWS, key=lambda k: -WORKFLOWS[k]["delta_judge_mean"]
)

# ---------------------------------------------------------------------------
# 1. route_task —— using-agent-skills 元技能机制化（词面路由，advisor-only）
# ---------------------------------------------------------------------------

_ROUTE_TABLE: List[dict] = [
    # (workflow_id, 关键词组；命中任意即候选)
    ("shipping-and-launch", ("发版", "推送", "上线", "交付", "release", "push", "deploy", "launch")),
    ("documentation-and-adrs", ("决策", "裁定", "adr", "架构选择", "方案取舍", "为什么选")),
    ("test-driven", ("修", "缺陷", "bug", "修复", "改行为", "实现", "重构")),
    ("spec-driven", ("新功能", "新项目", "立项", "重大变更", "需求不明", "设计新")),
    ("constraint-driven", ("质量底线", "约束", "门禁", "阈值", "标准", "红线", "判据")),
    ("source-driven", ("外部", "第三方", "官方文档", "文献", "框架", "依赖", "引用")),
]


def route_task(task_text: str) -> List[dict]:
    """把任务描述路由到候选流程（按命中关键词数排序，advisor-only 建议）。

    返回 [{"workflow": id, "hits": [词...]}, ...]；空输入返回空表。
    """
    if not task_text or not task_text.strip():
        return []
    low = task_text.lower()
    scored = []
    for wf_id, kws in _ROUTE_TABLE:
        hits = [kw for kw in kws if kw in low]
        if hits:
            scored.append({"workflow": wf_id, "hits": hits})
    scored.sort(key=lambda r: -len(r["hits"]))
    return scored


def declare_assumptions(assumptions: List[str]) -> str:
    """using-agent-skills 核心行为「Surface Assumptions」的格式化器。

    非平凡任务动手前必须显式声明假设；本函数只产出文本，不做判定。
    """
    lines = ["ASSUMPTIONS I'M MAKING:"]
    for i, a in enumerate(assumptions, 1):
        lines.append(f"{i}. {a}")
    lines.append("→ Correct me now or I'll proceed with these.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 2. check_constraints_declared —— constraint-driven 机制化
# ---------------------------------------------------------------------------

_CONSTRAINT_KEYWORDS = ("约束", "红线", "判据", "阈值", "纪律", "底线",
                        "constraint", "red line", "threshold")
_LIST_MARKER = re.compile(r"^\s*(?:[-*·]|\d+[.、)])\s+")


def check_constraints_declared(plan_text: str) -> dict:
    """方案/任务书必须含成文约束清单：约束关键词段落 + 至少 2 个列表条目。

    对应 constraint-driven-development 的核心主张：质量底线必须写成可机械
    检查的文字（"prose the agent may or may not follow" → written record）。
    """
    findings: List[str] = []
    if not plan_text or not plan_text.strip():
        return {"ok": False, "findings": ["产物为空，无约束清单"]}
    lines = plan_text.splitlines()
    kw_lines = [i for i, ln in enumerate(lines)
                if any(kw in ln.lower() for kw in _CONSTRAINT_KEYWORDS)]
    if not kw_lines:
        findings.append("未发现任何约束类关键词（约束/红线/判据/阈值/纪律/底线）")
    # 关键词行或其后 5 行内须出现列表条目（约束须枚举成清单，不是一句口号）
    listed = 0
    for i in kw_lines:
        j = i
        while j < len(lines) and j <= i + 5:
            if _LIST_MARKER.match(lines[j]):
                listed += 1
            j += 1
    if listed < 2:
        findings.append(f"约束清单条目不足：枚举条目 {listed} < 2（约束须列成清单）")
    return {"ok": not findings, "findings": findings}


# ---------------------------------------------------------------------------
# 3. check_spec_before_impl —— spec-driven 机制化
# ---------------------------------------------------------------------------

_SPEC_ACCEPT_MARKERS = ("验收判据", "验收", "acceptance", "判据", "done 判定", "完成判据")
_SPEC_SCOPE_MARKERS = ("目标", "范围", "scope", "objective")


def check_spec_before_impl(spec_text: Optional[str], impl_started: bool = True) -> dict:
    """实现开始前须有成文 spec，且 spec 含目标/范围与验收判据。

    impl_started=False 且 spec 缺失 → 放行（尚未动工）；一旦有实现产物，
    无 spec 即 FAIL（"Code without a spec is guessing"）。
    """
    findings: List[str] = []
    if spec_text is None or not spec_text.strip():
        if impl_started:
            return {"ok": False, "findings": ["实现已开始但无成文 spec"]}
        return {"ok": True, "findings": ["尚未动工，spec 可后补（advisor 提示）"]}
    low = spec_text.lower()
    if not any(m in low for m in _SPEC_SCOPE_MARKERS):
        findings.append("spec 缺目标/范围段")
    if not any(m in low for m in _SPEC_ACCEPT_MARKERS):
        findings.append("spec 缺验收判据段（无判据 = 无法判定完成）")
    return {"ok": not findings, "findings": findings}


# ---------------------------------------------------------------------------
# 4. check_tdd_witness —— test-driven 桥接（复用 §4S839 见证判据，不复制）
# ---------------------------------------------------------------------------


def check_tdd_witness(witness: dict) -> dict:
    """红→绿见证校验：直接委托 svagent.shift_left_gate.validate_witness。

    witness 结构：{"without_fix": "failed", "with_fix": "passed", ...}
    """
    try:
        from svagent.shift_left_gate import validate_witness
    except ImportError:  # pragma: no cover - 仓内恒可用，防御性兜底
        return {"ok": False, "findings": ["shift_left_gate 不可用"]}
    res = validate_witness(witness)
    ok = bool(res.get("witness_proven"))
    findings = [] if ok else [
        f"红→绿见证不成立（{res.get('status')}：{res.get('reason')}）"
    ]
    return {"ok": ok, "findings": findings}


# ---------------------------------------------------------------------------
# 5. check_adr_entry / check_append_only —— documentation-and-adrs 机制化
# ---------------------------------------------------------------------------

_ADR_SECTION_ALTS = {
    "背景": ("背景", "context"),
    "决定": ("决定", "决策", "decision"),
    "后果": ("后果", "影响", "consequences"),
}
_ADR_STATUS = ("proposed", "accepted", "superseded", "deprecated",
               "已裁定", "裁定", "生效", "已采纳")


def check_adr_entry(adr_text: str) -> dict:
    """决策落账须含 背景/决定/后果 三段 + 状态字段（MADR 最小核心）。"""
    findings: List[str] = []
    if not adr_text or not adr_text.strip():
        return {"ok": False, "findings": ["ADR 为空"]}
    low = adr_text.lower()
    for name, alts in _ADR_SECTION_ALTS.items():
        if not any(a in low for a in alts):
            findings.append(f"ADR 缺「{name}」段")
    if not any(s in low for s in _ADR_STATUS):
        findings.append("ADR 缺状态字段（Proposed/Accepted/…）")
    return {"ok": not findings, "findings": findings}


def check_append_only(old_text: str, new_text: str) -> dict:
    """落账只增不改：new 必须以 old 为前缀（历史行逐字保留）。

    本仓 handoff 纪律的通用化；不改 handoff 本身。
    """
    if not new_text.startswith(old_text):
        return {"ok": False, "findings": ["落账违反 append-only：历史文本被改动"]}
    added = new_text[len(old_text):]
    return {"ok": True, "findings": [f"append-only 成立，新增 {len(added)} 字符"]}


# ---------------------------------------------------------------------------
# 6. check_source_citations —— source-driven 机制化
# ---------------------------------------------------------------------------

_SHA8 = re.compile(r"\b[0-9a-f]{8}\b", re.IGNORECASE)
_URL = re.compile(r"https?://\S+")
_CITED = ("一手源", "一手材料", "官方文档", "引用来源", "来源：", "primary source",
          ".sha256", "官方", "docs")


def check_source_citations(text: str, external_claims: bool = True) -> dict:
    """外部断言必须带一手源引用：8 位 SHA / URL / 一手源标记，至少 1 处。

    external_claims=False（纯内部逻辑，不涉外部事实）→ 放行。
    """
    if not external_claims:
        return {"ok": True, "findings": ["无外部断言，无需引用"]}
    findings: List[str] = []
    if not text or not text.strip():
        return {"ok": False, "findings": ["产物为空却含外部断言"]}
    cited = (
        _SHA8.search(text) is not None
        or _URL.search(text) is not None
        or any(m in text for m in _CITED)
    )
    if not cited:
        findings.append("外部断言无一手源引用（须 SHA8 / URL / 一手源标记其一）")
    return {"ok": not findings, "findings": findings}


# ---------------------------------------------------------------------------
# 7. launch_checklist —— shipping-and-launch 机制化（编排既有守卫，不重判）
# ---------------------------------------------------------------------------

_LAUNCH_ITEMS = ("tests_green", "manifest_ok", "push_gates_green", "post_push_verified")


def launch_checklist(results: Dict[str, bool]) -> dict:
    """发版前四项清单全绿才放行；输入为本仓既有守卫的实测结果。

    tests_green=全量 pytest / manifest_ok=release manifest verify /
    push_gates_green=PUSH_POLICY 双闸门 / post_push_verified=推后独立回源对拍。
    本函数只编排，不代替任何守卫本体。
    """
    missing = [k for k in _LAUNCH_ITEMS if k not in results]
    if missing:
        return {"ok": False, "findings": [f"清单缺项未实测：{', '.join(missing)}"]}
    failed = [k for k in _LAUNCH_ITEMS if not results[k]]
    findings = [f"{k} 未绿" for k in failed]
    findings.append("四项全绿，可进入推送（仍受 PUSH_POLICY 双闸门实闸约束）"
                    if not failed else "存在未绿项，禁止推送")
    return {"ok": not failed, "findings": findings}


# ---------------------------------------------------------------------------
# CLI 侧加载辅助（tools/skill_workflow.py 使用；纯读盘）
# ---------------------------------------------------------------------------


def load_target(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="replace")


def load_json_target(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
