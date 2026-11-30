"""机制自动化端到端自检 runner（§4S176+，prereg 1d91a045… 实现前锁存）。

来源：用户指导「已机制化的事项力争自动化运行，尽量多端到端跑跑，便于查找不足」。
本仓 97 探针 / 47 live_regression 入口此前无统一端到端自检入口；今晨守卫误拦 bug
正是「未端到端真跑」潜伏至今。本 runner 把全部 live_regression 串起来常态跑。

只读纪律：不写工作区、不联网、不改任何机制、不进判定、不改 kernel/权威态/门禁/阈值。
  verdict 恒 GAP_INCONCLUSIVE、Ambient 恒 0、不自封 L5、consumed=False、is_gate_verdict=False。
  只证「机制是否可运行且边界不越界」，不证判据正确或系统更健康（KB-RSI07 折价）。
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import svagent as _S

# 边界字段硬红线：这些是纪律值，不是普通布尔，绝不能裸扫 bool 判真伪
_BOUNDARY = {
    "verdict_unchanged": True,
    "ambient_still_zero": True,
    "consumed": False,
    "is_gate_verdict": False,
}
_SEVERITY = {"PASS": 0, "TIMEOUT": 1, "BAD_RETURN": 2, "ERROR": 3, "BOUNDARY_VIOLATION": 4}


@dataclass(frozen=True)
class SelfCheckCase:
    key: str
    status: str
    detail: str = ""
    has_pass_field: bool = False
    pass_value: object = None


@dataclass(frozen=True)
class MechanismSelfCheckVerdict:
    flag: str
    overall_healthy: bool
    total: int
    n_pass: int
    contract_notes: tuple
    boundary_violations: tuple
    cases: tuple
    elapsed_sec: float
    one_page: str
    verdict_unchanged: bool = True
    ambient_still_zero: bool = True
    consumed: bool = False
    is_gate_verdict: bool = False


def _check_boundaries(obj, violations, path):
    """递归校验边界字段（多 case 嵌套 dict of dict）。返回是否全部合规。"""
    ok = True
    if not isinstance(obj, dict):
        return ok
    for k, expected in _BOUNDARY.items():
        if k in obj and obj[k] is not expected:
            violations.append("%s.%s=%r(应=%r)" % (path, k, obj[k], expected))
            ok = False
    # 递归子 case（仅当值是 dict，避免遍历 counts 等标量字典误判）
    for k, v in obj.items():
        if isinstance(v, dict) and k not in ("counts", "cases_detail"):
            ok = _check_boundaries(v, violations, path + "." + str(k)) and ok
    return ok


def run_mechanism_selfcheck(timeout_sec=10.0, registry=None):
    """端到端自检全部 live_regression 入口。纯只读，结果仅在内存返回。"""
    reg = registry if registry is not None else getattr(_S, "_LAZY", {})
    # 排除自身 live_regression，避免"自检里套自检"的无限递归
    keys = sorted(k for k in reg if "live_regression" in k
                  and k != "mechanism_selfcheck_live_regression")
    cases = []
    contract_notes = []
    boundary_violations = []
    n_pass = 0
    t0 = time.time()

    for key in keys:
        start = time.time()
        try:
            fn = getattr(_S, key)
            result = fn()
        except Exception as e:
            elapsed = time.time() - start
            cases.append(SelfCheckCase(key, "ERROR", "%s: %s" % (type(e).__name__, str(e)[:120])))
            continue

        if not isinstance(result, dict):
            cases.append(SelfCheckCase(key, "BAD_RETURN", "返回 %s 非 dict" % type(result).__name__))
            continue

        elapsed = time.time() - start
        if elapsed > timeout_sec:
            cases.append(SelfCheckCase(key, "TIMEOUT", "耗时 %.2fs > %.1fs" % (elapsed, timeout_sec)))
            continue

        # 契约：是否有 pass 字段
        has_pass = False
        pass_val = None
        for pf in ("all_passed", "all_pass"):
            if pf in result and isinstance(result[pf], bool):
                has_pass = True
                pass_val = result[pf]
                break
        # 边界字段硬红线（无条件）
        _check_boundaries(result, boundary_violations, key)

        if not has_pass:
            contract_notes.append(key)

        # 健康判定：有 pass 字段以其为准；否则不做真伪判断（flag 是分类结果），
        # 仅靠边界字段守卫。禁止裸扫全部 bool（consumed=False 是正确值）。
        if has_pass and pass_val is not True:
            cases.append(SelfCheckCase(key, "ERROR", "pass 字段为 False", True, pass_val))
            continue
        cases.append(SelfCheckCase(key, "PASS", "", has_pass, pass_val))
        n_pass += 1

    # 边界违规覆盖：把相关 case 状态升级为 BOUNDARY_VIOLATION
    violation_keys = {v.split(".")[0] for v in boundary_violations}
    upgraded = []
    for c in cases:
        if c.key in violation_keys and c.status == "PASS":
            upgraded.append(SelfCheckCase(c.key, "BOUNDARY_VIOLATION",
                                          ";".join(x for x in boundary_violations if x.startswith(c.key + ".")),
                                          c.has_pass_field, c.pass_value))
        else:
            upgraded.append(c)
    cases = upgraded
    n_pass = sum(1 for c in cases if c.status == "PASS")

    elapsed = time.time() - t0
    overall = all(c.status == "PASS" for c in cases)
    flag = "LIVE_SELFCHECK_GREEN" if overall else "LIVE_SELFCHECK_RED"
    one_page = ("LIVE_SELFCHECK:total=%d/pass=%d/contract_notes=%d/boundary_violations=%d/flag=%s"
                % (len(cases), n_pass, len(contract_notes), len(boundary_violations), flag))
    return MechanismSelfCheckVerdict(
        flag=flag, overall_healthy=overall, total=len(cases), n_pass=n_pass,
        contract_notes=tuple(contract_notes),
        boundary_violations=tuple(boundary_violations),
        cases=tuple(cases), elapsed_sec=round(elapsed, 3), one_page=one_page,
    )


def mechanism_selfcheck_live_regression():
    """自检 runner 自身的 live_regression（供本 runner 的下层测试调用）。"""
    v = run_mechanism_selfcheck()
    return {
        "flag": v.flag, "overall_healthy": v.overall_healthy,
        "total": v.total, "n_pass": v.n_pass,
        "contract_notes_count": len(v.contract_notes),
        "boundary_violations_count": len(v.boundary_violations),
        "verdict_unchanged": v.verdict_unchanged,
        "ambient_still_zero": v.ambient_still_zero,
        "consumed": v.consumed, "is_gate_verdict": v.is_gate_verdict,
        "one_page": v.one_page,
    }
