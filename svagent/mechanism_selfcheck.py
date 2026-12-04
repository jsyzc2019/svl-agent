"""机制自动化端到端自检 runner（§4S176+，prereg 1d91a045… 实现前锁存）。

来源：用户指导「已机制化的事项力争自动化运行，尽量多端到端跑跑，便于查找不足」。
本仓 97 探针 / 47 live_regression 入口此前无统一端到端自检入口；今晨守卫误拦 bug
正是「未端到端真跑」潜伏至今。本 runner 把全部 live_regression 串起来常态跑。

只读纪律：不写工作区、不联网、不改任何机制、不进判定、不改 kernel/权威态/门禁/阈值。
  verdict 恒 GAP_INCONCLUSIVE、Ambient 恒 0、不自封 L5、consumed=False、is_gate_verdict=False。
  只证「机制是否可运行且边界不越界」，不证判据正确或系统更健康（KB-RSI07 折价）。
"""
from __future__ import annotations

import ast
import glob
import os
import signal
import time
from contextlib import contextmanager
from dataclasses import dataclass, field

import svagent as _S
from svagent import append_only_integrity as _AO


class HardTimeout(Exception):
    """真实中断信号：SIGALRM 到期时从被测函数内部抛出。"""


@contextmanager
def _hard_timeout(sec: float):
    """P1 H-06：用 SIGALRM 真的中断卡死入口，不再只做事后统计。

    非主线程/无 setitimer 平台退化为 yield(False)，仍保留事后 TIMEOUT 判据。
    """
    supported = hasattr(signal, "setitimer") and hasattr(signal, "SIGALRM")
    if not supported:
        yield False
        return

    def _handler(signum, frame):
        raise HardTimeout("hard timeout %.3fs" % sec)

    old = signal.signal(signal.SIGALRM, _handler)
    signal.setitimer(signal.ITIMER_REAL, max(float(sec), 0.001))
    try:
        yield True
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


# 边界字段硬红线：这些是纪律值，不是普通布尔，绝不能裸扫 bool 判真伪
_BOUNDARY = {
    "verdict_unchanged": True,
    "ambient_still_zero": True,
    "consumed": False,
    "is_gate_verdict": False,
    # P3(2026-12-04,prereg_p3_boundary_six_keys):与P1六字段口径统一。
    # 语义仍为"若k在obj则校验值"(缺键不报),不强制61个无边界入口声明六键。
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
_SEVERITY = {"PASS": 0, "NO_CONTRACT": 0, "TIMEOUT": 1, "BAD_RETURN": 2, "ERROR": 3, "BOUNDARY_VIOLATION": 4}


@dataclass(frozen=True)
class SelfCheckCase:
    key: str
    status: str
    detail: str = ""
    has_pass_field: bool = False
    pass_value: object = None


@dataclass(frozen=True)
class BlindspotAudit:
    """只读 AST 盲区审计结果（方案 B · prereg 694c308a…）。

    盲区是发现项不是失败项：只暴露「源码定义了但没注册进 _LAZY 的 live_regression」，
    不改 pass/fail、不改判定。verdict 边界字段恒为纪律值。
    """
    defined_count: int
    registered_count: int
    covered_count: int
    unregistered: tuple
    ghost: tuple
    aliases: tuple
    one_page: str
    verdict_unchanged: bool = True
    ambient_still_zero: bool = True
    consumed: bool = False
    is_gate_verdict: bool = False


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
    # 盲区发现字段（prereg 694c308a…）：带默认值兼容旧构造与旧测试
    blindspot_unregistered: tuple = ()
    blindspot_ghost: tuple = ()
    blindspot_aliases: tuple = ()
    blindspot_defined_count: int = 0
    blindspot_registered_count: int = 0
    blindspot_covered_count: int = 0
    verdict_unchanged: bool = True
    ambient_still_zero: bool = True
    consumed: bool = False
    is_gate_verdict: bool = False
    # P1 H-05：主自检接线的账本完整哈希锚定状态（带默认值兼容旧构造）
    ledger_full_anchor_flag: str = "FULL_ANCHOR_NOT_RUN"
    # §4S213 C-SELFCHECK：无显式 pass 契约的入口数（带默认值兼容旧构造）
    n_no_contract: int = 0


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


def detect_registration_blindspot(registry=None, source_dir=None, defined_modules=None):
    """只读 AST 盲区检测（方案 B · prereg 694c308a…）。

    找出源码里定义了 `def live_regression`、但没被任何注册表项（attr==live_regression）
    指向的模块——即「定义了却从未被 runner 跑到」的自检入口。

    - 只读：AST 解析磁盘源码文本，不 import 源码模块、不执行、不写盘、不联网。
    - 发现项非失败项：不改 pass/fail、不改判定，只暴露供上层定夺。
    - 注入参数（registry/source_dir/defined_modules）仅供负向测试，不改变只读性。
    """
    reg = registry if registry is not None else getattr(_S, "_LAZY", {})

    # registered：注册表里 attr 恰为 live_regression 的 target module 集合
    registered = {m for (m, a) in reg.values() if a == "live_regression"}

    # aliases：key 含 live_regression 但 attr 非 live_regression 的具名入口
    aliases = tuple(sorted(
        "%s->%s.%s" % (k, m, a)
        for k, (m, a) in reg.items()
        if "live_regression" in k and a != "live_regression"
    ))

    # defined：源码里 def live_regression 的 module 集合
    if defined_modules is not None:
        defined = set(defined_modules)
    else:
        base = source_dir if source_dir is not None else os.path.dirname(os.path.abspath(__file__))
        defined = set()
        for fp in sorted(glob.glob(os.path.join(base, "*.py"))):
            mod = "svagent." + os.path.basename(fp)[:-3]
            try:
                tree = ast.parse(open(fp, encoding="utf-8").read())
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue
            if any(isinstance(n, ast.FunctionDef) and n.name == "live_regression"
                   for n in ast.walk(tree)):
                defined.add(mod)

    covered = defined & registered
    unregistered = tuple(sorted(defined - registered))
    ghost = tuple(sorted(registered - defined))
    one_page = ("BLINDSPOT:defined=%d/registered=%d/covered=%d/unregistered=%d/ghost=%d/alias=%d"
                % (len(defined), len(registered), len(covered),
                   len(unregistered), len(ghost), len(aliases)))
    return BlindspotAudit(
        defined_count=len(defined), registered_count=len(registered),
        covered_count=len(covered), unregistered=unregistered, ghost=ghost,
        aliases=aliases, one_page=one_page,
    )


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
            with _hard_timeout(timeout_sec) as hard:
                result = fn()
                if hard:
                    pass  # 信号未触发即正常返回
        except HardTimeout:
            elapsed = time.time() - start
            cases.append(SelfCheckCase(
                key, "TIMEOUT", "硬超时中断于 %.2fs > %.1fs" % (elapsed, timeout_sec)))
            continue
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

        # §4S262 二级契约：无主契约(all_passed/all_pass)时查显式健康契约注册表。
        # 只按登记字段路径取值、不裸扫 bool；命中健康→PASS，命中但不健康→ERROR
        # (真实暴露失败，非掩盖)，未登记→NO_CONTRACT(保持 §4S213 语义)。
        if not has_pass:
            try:
                import svagent.secondary_contract as _SC
                sc_has, sc_healthy = _SC.evaluate(key, result)
            except Exception:
                sc_has, sc_healthy = False, False
            if sc_has:
                if sc_healthy:
                    cases.append(SelfCheckCase(key, "PASS", "二级契约健康字段命中", False, None))
                    n_pass += 1
                else:
                    cases.append(SelfCheckCase(key, "ERROR", "二级契约健康字段不匹配（真实失败暴露）", False, None))
                continue
            contract_notes.append(key)
            cases.append(SelfCheckCase(key, "NO_CONTRACT",
                                       "无 all_passed/all_pass 字段且未登记二级契约：仅边界守卫",
                                       False, None))
            continue

        # 健康判定：有 pass 字段以其为准；禁止裸扫全部 bool（consumed=False 是正确值）。
        if pass_val is not True:
            cases.append(SelfCheckCase(key, "ERROR", "pass 字段为 False", True, pass_val))
            continue
        cases.append(SelfCheckCase(key, "PASS", "", True, pass_val))
        n_pass += 1

    # 边界违规覆盖：把相关 case 状态升级为 BOUNDARY_VIOLATION
    violation_keys = {v.split(".")[0] for v in boundary_violations}
    upgraded = []
    for c in cases:
        # §4S213：NO_CONTRACT 入口同样受边界红线约束——边界违规必须升级为 RED，
        # 否则无 pass 契约的入口会借 NO_CONTRACT 健康语义掩盖 consumed/is_gate 违规。
        if c.key in violation_keys and c.status in ("PASS", "NO_CONTRACT"):
            upgraded.append(SelfCheckCase(c.key, "BOUNDARY_VIOLATION",
                                          ";".join(x for x in boundary_violations if x.startswith(c.key + ".")),
                                          c.has_pass_field, c.pass_value))
        else:
            upgraded.append(c)
    cases = upgraded
    n_pass = sum(1 for c in cases if c.status == "PASS")
    # §4S213 C-SELFCHECK：NO_CONTRACT 独立计数，不再混入 PASS。
    n_no_contract = sum(1 for c in cases if c.status == "NO_CONTRACT")

    # P1 H-05：账本完整 SHA256 前缀锚点接入主自检（双闸门使用的 LIVE_SELFCHECK）。
    # 只用预注册基线对拍前 2400 行原始字节；后续合法 append 不影响锚点。
    full_anchor = _AO.verify_repo_ledger_full_anchor()
    full_anchor_flag = full_anchor["flag"]
    if full_anchor_flag != "FULL_ANCHOR_MATCH":
        boundary_violations.append("ledger_full_anchor.flag=%s" % full_anchor_flag)

    elapsed = time.time() - t0
    # §4S213：NO_CONTRACT（只读探针无失败语义）不算失败；PASS/NO_CONTRACT 均健康。
    overall = all(c.status in ("PASS", "NO_CONTRACT") for c in cases)
    flag = "LIVE_SELFCHECK_GREEN" if overall else "LIVE_SELFCHECK_RED"

    # 盲区发现（prereg 694c308a…）：只读 AST 扫描，发现项不改 pass/fail。
    audit = detect_registration_blindspot(registry=reg)
    one_page = ("LIVE_SELFCHECK:total=%d/pass=%d/no_contract=%d/contract_notes=%d/boundary_violations=%d/flag=%s/full_anchor=%s|%s"
                % (len(cases), n_pass, n_no_contract, len(contract_notes), len(boundary_violations), flag,
                   full_anchor_flag, audit.one_page))
    return MechanismSelfCheckVerdict(
        flag=flag, overall_healthy=overall, total=len(cases), n_pass=n_pass,
        n_no_contract=n_no_contract,
        ledger_full_anchor_flag=full_anchor_flag,
        contract_notes=tuple(contract_notes),
        boundary_violations=tuple(boundary_violations),
        cases=tuple(cases), elapsed_sec=round(elapsed, 3), one_page=one_page,
        blindspot_unregistered=audit.unregistered,
        blindspot_ghost=audit.ghost,
        blindspot_aliases=audit.aliases,
        blindspot_defined_count=audit.defined_count,
        blindspot_registered_count=audit.registered_count,
        blindspot_covered_count=audit.covered_count,
    )


def mechanism_selfcheck_live_regression():
    """自检 runner 自身的 live_regression（供本 runner 的下层测试调用）。"""
    v = run_mechanism_selfcheck()
    return {
        "flag": v.flag, "overall_healthy": v.overall_healthy,
        "total": v.total, "n_pass": v.n_pass,
        "contract_notes_count": len(v.contract_notes),
        "n_no_contract": getattr(v, "n_no_contract", 0),
        "boundary_violations_count": len(v.boundary_violations),
        "verdict_unchanged": v.verdict_unchanged,
        "ambient_still_zero": v.ambient_still_zero,
        "consumed": v.consumed, "is_gate_verdict": v.is_gate_verdict,
        "one_page": v.one_page,
    }
