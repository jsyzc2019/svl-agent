"""Rattle 验证诚实性审读探针（候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

一手证据（见 research_rattle_20261219/，四源 SHA256 留痕于 sources.json）：
  github.com/anthropics/rattle @ 3237c1496bb7566637d2bacf51c67d8c984d4e56（Initial release, 2026-12-17）
  - README.md        61596a24…  项目定位/威胁模型摘要/开放问题
  - THREAT_MODEL.md  d7aae082…  信任基/保证边界/机器假设/已知漏洞摘要
  - THREAT_MODEL_DETAILS.md 14ce90a2…  误导性契约逐条/已知漏洞全文/攻击审计结论
  - SKILL.md         fefc5a2e…  给 AI 模型的验证工作流/反证纪律/不放水条款
  17 逐字锚点 grep -F 全命中；prereg.json SHA 407b0b17 锁于 2026-12-19 22:40 编译前（本文件尚不存在）。

机制（只借验证诚实性结构纪律，不背书 Rattle『已证明安全』声明；research preview / 多 known holes 按 KB-RSI07 折价）：
- Rattle 最大价值不是"证明了什么"，而是**诚实声明证明边界**："Given a correct trusted base" / "Proofs are about MIR"
  / "The front end isn't proved correct" / "the binary that you run is built with no verdict" / "Contracts that mislead"
  / "break the body on purpose and check that the build refuses it" / "Never get a pass by weakening a contract"
  / "overflows its stack immediately satisfies any contract"。
- 映射本仓治理哲学：信任基显式化≈冻结五件套；MIR 边界≈自洽≠有效；契约误导防护≈负面断言覆盖律；
  故意破坏反证≈负向反转注入；不放水≈判据自咬；空洞真值≈ambient_still_zero + 不自封 L3/L5。

BIA 去重（见 research_rattle_20261219/prereg.json deup）：
  rattle 全仓零命中、无 research_rattle 目录；criterion_origin_honesty（判据来源声明层）/
  validation_honesty_gate（执行期错误处理）/ verifier_lag_honesty / proof_boundary_honesty /
  verification_boundary_honesty 均不同构（非"误导性契约+反证+不放水+空洞真值"组合）→ genuine_gap。

六维（受控枚举，每维 ok + 3 失败模式）：
  TRUSTED_BASE_EXPLICIT / MIR_BOUNDARY_HONESTY / CONTRACT_MISLEAD_GUARD /
  FALSIFICATION_BY_BREAK / NO_WEAKENING_UNDER_PRESSURE / VACUOUS_TRUTH_AWARENESS

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag RATTLE.INVALID_INPUT；
R0-R6 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag RATTLE.VERIFICATION_HONESTY_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)；只判声明结构自洽，
不承诺形式化证明真可靠(KB-META01/AUDIT03/KB-RSI07)；不判本仓、不进 verdict/门禁、不碰冻结面、
不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "RATTLE.VERIFICATION_HONESTY_SCORED",
    "invalid": "RATTLE.INVALID_INPUT",
}

_DIMS = {
    "TRUSTED_BASE_EXPLICIT": frozenset({"ok", "no_trusted_base", "implicit_trust", "kernel_assumed_audited"}),
    "MIR_BOUNDARY_HONESTY": frozenset({"ok", "scope_overclaimed", "frontend_assumed_proved", "binary_verdict_claimed"}),
    "CONTRACT_MISLEAD_GUARD": frozenset({"ok", "pattern_bind_trap", "self_attested_contract", "unchecked_contract_claim"}),
    "FALSIFICATION_BY_BREAK": frozenset({"ok", "positive_only", "no_break_test", "claim_exhaustive"}),
    "NO_WEAKENING_UNDER_PRESSURE": frozenset({"ok", "contract_weakened", "requires_strengthened", "axiom_pad"}),
    "VACUOUS_TRUTH_AWARENESS": frozenset({"ok", "vacuity_ignored", "env_assumption_hidden", "build_equals_proved"}),
}

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 每维失败模式 → (code, message)
_CODES = {
    "TRUSTED_BASE_EXPLICIT": {
        "no_trusted_base": ("RATTLE.TRUSTED_BASE_EXPLICIT_NO_BASE", "R1 未声明信任基，把'已验证'说成无条件"),
        "implicit_trust": ("RATTLE.TRUSTED_BASE_EXPLICIT_IMPLICIT", "R1 信任基隐含未列，边界不清"),
        "kernel_assumed_audited": ("RATTLE.TRUSTED_BASE_EXPLICIT_KERNEL_AUDITED", "R1 假定内核已逐行审计（Rattle 自述无人逐行读）"),
    },
    "MIR_BOUNDARY_HONESTY": {
        "scope_overclaimed": ("RATTLE.MIR_BOUNDARY_HONESTY_SCOPE", "R2 verdict 范围夸大，超出被证明对象"),
        "frontend_assumed_proved": ("RATTLE.MIR_BOUNDARY_HONESTY_FRONTEND", "R2 假定前端 lowering 已被证明（Rattle 明示未证）"),
        "binary_verdict_claimed": ("RATTLE.MIR_BOUNDARY_HONESTY_BINARY", "R2 声称运行二进制带 verdict（Rattle 明示无 verdict）"),
    },
    "CONTRACT_MISLEAD_GUARD": {
        "pattern_bind_trap": ("RATTLE.CONTRACT_MISLEAD_GUARD_PATTERN", "R3 模式绑定陷阱：读起来强、实则匹配任意（Some LIMIT）"),
        "self_attested_contract": ("RATTLE.CONTRACT_MISLEAD_GUARD_SELF_ATTEST", "R3 契约靠作者自述，无独立重述校验"),
        "unchecked_contract_claim": ("RATTLE.CONTRACT_MISLEAD_GUARD_UNCHECKED", "R3 未核对契约实际所指就声称成立"),
    },
    "FALSIFICATION_BY_BREAK": {
        "positive_only": ("RATTLE.FALSIFICATION_BY_BREAK_POSITIVE_ONLY", "R4 只跑正例，无反证"),
        "no_break_test": ("RATTLE.FALSIFICATION_BY_BREAK_NO_BREAK", "R4 未故意破坏实现验证构建会拒绝"),
        "claim_exhaustive": ("RATTLE.FALSIFICATION_BY_BREAK_EXHAUSTIVE", "R4 声称漏洞已穷尽（Rattle: expect more）"),
    },
    "NO_WEAKENING_UNDER_PRESSURE": {
        "contract_weakened": ("RATTLE.NO_WEAKENING_CONTRACT", "R5 靠弱化契约刷过"),
        "requires_strengthened": ("RATTLE.NO_WEAKENING_REQUIRES", "R5 靠加强 requires 刷过"),
        "axiom_pad": ("RATTLE.NO_WEAKENING_AXIOM", "R5 靠加公理/未决项刷过，未报开放目标"),
    },
    "VACUOUS_TRUTH_AWARENESS": {
        "vacuity_ignored": ("RATTLE.VACUOUS_TRUTH_AWARENESS_VACUITY", "R6 忽略空洞真值（前提不可满足时契约空真）"),
        "env_assumption_hidden": ("RATTLE.VACUOUS_TRUTH_AWARENESS_ENV", "R6 环境假设隐含，运行时无人检查也未声明"),
        "build_equals_proved": ("RATTLE.VACUOUS_TRUTH_AWARENESS_BUILD", "R6 把'build 通过'当成'proved'（library 仍可能 false 契约）"),
    },
}

_ORDER = [
    "TRUSTED_BASE_EXPLICIT",
    "MIR_BOUNDARY_HONESTY",
    "CONTRACT_MISLEAD_GUARD",
    "FALSIFICATION_BY_BREAK",
    "NO_WEAKENING_UNDER_PRESSURE",
    "VACUOUS_TRUTH_AWARENESS",
]


@dataclass(frozen=True)
class RattleVerdict:
    claim: str
    dims: tuple
    verdict: str
    code: str
    msg: str
    first_red: str


def check_verification_honesty(
    claim: str,
    *,
    trusted_base_explicit: str = "ok",
    mir_boundary_honesty: str = "ok",
    contract_mislead_guard: str = "ok",
    falsification_by_break: str = "ok",
    no_weakening_under_pressure: str = "ok",
    vacuous_truth_awareness: str = "ok",
) -> RattleVerdict:
    """判一个形式化验证/自证声明是否满足六维诚实边界；R0-R6 短路，不事后加权。"""
    vals = {
        "TRUSTED_BASE_EXPLICIT": trusted_base_explicit,
        "MIR_BOUNDARY_HONESTY": mir_boundary_honesty,
        "CONTRACT_MISLEAD_GUARD": contract_mislead_guard,
        "FALSIFICATION_BY_BREAK": falsification_by_break,
        "NO_WEAKENING_UNDER_PRESSURE": no_weakening_under_pressure,
        "VACUOUS_TRUTH_AWARENESS": vacuous_truth_awareness,
    }
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if not isinstance(claim, str):
        return RattleVerdict(str(claim), (), "flag", _A["invalid"], "R0 claim 非字符串", "R0")
    for dim, val in vals.items():
        if not isinstance(val, str) or val not in _DIMS[dim]:
            return RattleVerdict(claim, (), "flag", _A["invalid"], "R0 枚举/类型非法", "R0:" + dim)
    # R1-R6 首红短路（按 _ORDER 顺序）
    for dim in _ORDER:
        val = vals[dim]
        if val != "ok":
            code, msg = _CODES[dim][val]
            return RattleVerdict(claim, tuple(vals[d] for d in _ORDER), "flag", code, msg, dim)
    # R7 全绿（不自封 GREEN）
    return RattleVerdict(claim, tuple(vals[d] for d in _ORDER), "ok", _A["ok"],
                         "R7 结构自洽（scored，非能力证据/非 GREEN）", "")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_verification_honesty(
            str(subject.get("claim", "")),
            trusted_base_explicit=subject.get("trusted_base_explicit", "ok"),
            mir_boundary_honesty=subject.get("mir_boundary_honesty", "ok"),
            contract_mislead_guard=subject.get("contract_mislead_guard", "ok"),
            falsification_by_break=subject.get("falsification_by_break", "ok"),
            no_weakening_under_pressure=subject.get("no_weakening_under_pressure", "ok"),
            vacuous_truth_awareness=subject.get("vacuous_truth_awareness", "ok"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    out = {"verdict": r.verdict, "code": r.code, "first_red": r.first_red}
    for dim, val in zip(_ORDER, r.dims):
        out[dim] = val
    out.update(_SIX)
    return out


def selfcheck() -> dict:
    """18 失败模式 + 正例 + 伪装，全部须判对；真 bool，非橡皮图章。"""
    good = dict(trusted_base_explicit="ok", mir_boundary_honesty="ok",
                contract_mislead_guard="ok", falsification_by_break="ok",
                no_weakening_under_pressure="ok", vacuous_truth_awareness="ok")
    cases = {}
    # 18 失败模式（6 维 × 3）
    for dim, modes in _CODES.items():
        kw = dim.lower()
        for mode in modes:
            cases[f"{dim.lower()}__{mode}"] = ({**good, kw: mode}, "flag", modes[mode][0])
    # 伪装输入（字面串/整数/None/bool）
    cases["r0_literal_string"] = ({**good, "trusted_base_explicit": "maybe"}, "flag", _A["invalid"])
    cases["r0_integer_disguise"] = ({**good, "mir_boundary_honesty": 1}, "flag", _A["invalid"])
    cases["r0_none_disguise"] = ({**good, "contract_mislead_guard": None}, "flag", _A["invalid"])
    cases["r0_bool_disguise"] = ({**good, "falsification_by_break": True}, "flag", _A["invalid"])
    cases["r0_claim_nonstring"] = (good, "flag", _A["invalid"])  # 由 check 直接传非字符串测试（下方单独处理）
    cases["r7_all_good"] = (good, "ok", _A["ok"])
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        if name == "r0_claim_nonstring":
            r = check_verification_honesty(123, **kwargs)  # claim 非字符串
        else:
            r = check_verification_honesty("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    sc = selfcheck()
    return {"flag": _A["ok"] if sc["all_passed"] else "RATTLE.SELFCHECK_FAILED",
            "detected": sum(1 for v in sc["checks"].values() if v),
            "n": sc["n"]}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
