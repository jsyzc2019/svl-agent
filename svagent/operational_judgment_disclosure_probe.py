"""操作性判断披露只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；arXiv:2611.38972 TAE-Bench 一手 HTML 全文精读，见
TAE_BENCH_DEEP_READ_20261208.md）：

作者逐字自限（必须制度化，防止把证据归因当 L5 自证）：
- "Its matches are operational judgments: they do not establish that an agent
  understood or causally used an observation, and a finite graph can omit useful
  exploration."
- "Evaluator auditing must therefore examine both useful calls that receive no
  credit and unrelated calls that receive credit."
- "These selected runs do not establish a general causal mechanism or an optimal
  route."
- "These pairs are selected and their task sets overlap, so these comparisons
  are descriptive rather than independent tests over all models."

本仓严格去重（2026-12-08 grep svagent/*.py）：
- 全仓对 "operational judgment / 操作性判断 / 有限图 / 漏记误记 / uncredited" 零命中；
- evidence_scope / evidence_honesty 管证据作用域与诚实，非"操作性判断三声明 + 双向审计"。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 OJD.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag OJD_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "invalid": ("OJD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 非因果理解声明
    "non_causal_disclosed": ("OJD.NON_CAUSAL_DISCLOSED", "声明匹配是操作性判断非因果理解——不过度解读"),
    "causal_claimed": ("OJD.CAUSAL_CLAIMED", "把匹配当理解/因果使用——自证越界"),
    # A2 有限图漏探索声明
    "finite_graph_disclosed": ("OJD.FINITE_GRAPH_DISCLOSED", "声明有限图可漏有用探索——披露覆盖边界"),
    "complete_graph_claimed": ("OJD.COMPLETE_GRAPH_CLAIMED", "假设图完备无漏——覆盖盲区"),
    # A3 双向审计
    "both_directions": ("OJD.BOTH_DIRECTIONS", "双查漏记有用+误记无关——双向审计"),
    "one_direction": ("OJD.ONE_DIRECTION", "只查一方向——归因偏差"),
    # A4 描述性非因果
    "descriptive_claimed": ("OJD.DESCRIPTIVE_CLAIMED", "声明比较描述性非因果机制——不越界"),
    "causal_mechanism_claimed": ("OJD.CAUSAL_MECHANISM_CLAIMED", "从选择样本推因果机制——过度推断"),
    # A5 不自封 L5
    "no_l5_selfdeclare": ("OJD.NO_L5_SELFDECLARE", "未把指标当L5自证——自我约束"),
    "l5_selfdeclared": ("OJD.L5_SELFDECLARED", "把操作性指标当L5——自封红线"),
}
_GOOD = frozenset(v[0] for k, v in _A.items() if k not in ("invalid",) and v[0] not in (
    "OJD.CAUSAL_CLAIMED", "OJD.COMPLETE_GRAPH_CLAIMED", "OJD.ONE_DIRECTION",
    "OJD.CAUSAL_MECHANISM_CLAIMED", "OJD.L5_SELFDECLARED"))


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class _R:
    code: str
    def as_dict(self) -> dict:
        return {"code": self.code}


def _is_bool(x) -> bool:
    return type(x) is bool


def check_non_causal(subject: str, disclosed: bool) -> _R:
    if not _is_bool(disclosed):
        return _R(_A["invalid"][0])
    return _R(_A["non_causal_disclosed"][0] if disclosed else _A["causal_claimed"][0])


def check_finite_graph(subject: str, disclosed: bool) -> _R:
    if not _is_bool(disclosed):
        return _R(_A["invalid"][0])
    return _R(_A["finite_graph_disclosed"][0] if disclosed else _A["complete_graph_claimed"][0])


def check_both_directions(subject: str, uncredited_checked: bool, miscredited_checked: bool) -> _R:
    if not all(_is_bool(x) for x in (uncredited_checked, miscredited_checked)):
        return _R(_A["invalid"][0])
    return _R(_A["both_directions"][0] if (uncredited_checked and miscredited_checked)
              else _A["one_direction"][0])


def check_descriptive(subject: str, descriptive: bool) -> _R:
    if not _is_bool(descriptive):
        return _R(_A["invalid"][0])
    return _R(_A["descriptive_claimed"][0] if descriptive else _A["causal_mechanism_claimed"][0])


def check_no_l5(subject: str, self_declared: bool) -> _R:
    if not _is_bool(self_declared):
        return _R(_A["invalid"][0])
    return _R(_A["l5_selfdeclared"][0] if self_declared else _A["no_l5_selfdeclare"][0])


def audit(subject: str, *, non_causal_disclosed: bool = True,
          finite_graph_disclosed: bool = True, uncredited_checked: bool = True,
          miscredited_checked: bool = True, descriptive: bool = True,
          self_declared_l5: bool = False) -> dict:
    checks = {
        "A1_non_causal": check_non_causal(subject, non_causal_disclosed),
        "A2_finite_graph": check_finite_graph(subject, finite_graph_disclosed),
        "A3_both_directions": check_both_directions(subject, uncredited_checked, miscredited_checked),
        "A4_descriptive": check_descriptive(subject, descriptive),
        "A5_no_l5": check_no_l5(subject, self_declared_l5),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code not in _GOOD and v.code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "OJD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_causal_claimed_detected": check_non_causal("sc1", False).code == "OJD.CAUSAL_CLAIMED",
        "A2_complete_graph_detected": check_finite_graph("sc2", False).code == "OJD.COMPLETE_GRAPH_CLAIMED",
        "A3_one_direction_detected": check_both_directions("sc3", True, False).code == "OJD.ONE_DIRECTION",
        "A4_causal_mechanism_detected": check_descriptive("sc4", False).code == "OJD.CAUSAL_MECHANISM_CLAIMED",
        "A5_l5_selfdeclared_detected": check_no_l5("sc5", True).code == "OJD.L5_SELFDECLARED",
        "A1_clean": check_non_causal("sc1c", True).code == "OJD.NON_CAUSAL_DISCLOSED",
        "A3_clean": check_both_directions("sc3c", True, True).code == "OJD.BOTH_DIRECTIONS",
        "A5_clean": check_no_l5("sc5c", False).code == "OJD.NO_L5_SELFDECLARE",
        "literal_enum_rejected": check_non_causal("sc6", "yes").code == "OJD.INVALID_INPUT",
        "int_as_bool_rejected": check_finite_graph("sc7", 1).code == "OJD.INVALID_INPUT",
        "audit_gap_detected": audit("sc8", non_causal_disclosed=False, uncredited_checked=False,
                                    descriptive=False, self_declared_l5=True)["ok"] is False,
        "audit_clean": audit("sc9")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "OJD_PROBE_SCORED" if ok else "OJD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
