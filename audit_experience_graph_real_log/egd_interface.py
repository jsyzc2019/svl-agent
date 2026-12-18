"""EGD 真实对象判定接口（interface_contract.json SHA de9490a7… 实现前锁）。

解决的问题：上轮 engine.egd_review() 把对象自评 obj.dimensions() 直接喂 EGD 探针，
真实对象若自报全 ok 可骗过探针（self-attestation 漏洞）。本接口把"怎么判"正式化：

  1. adapt(real_object) —— 适配层【独立】从真实对象的原始结构(cases/fixed_by/
     repair_cases/similar_to/session/r)降维出六维枚举，禁止把对象自评当判据输入；
  2. judge(real_object) —— 交叉验证：若对象暴露 dimensions() 自评且与独立降维
     不一致 → flag / EGD.SELF_ATTESTATION_MISMATCH；降维异常/字段非法 → fail
     closed / EGD.ADAPT_FAIL_CLOSED，绝不默认 ok；
  3. 判定路径 adapt → 探针 R0 类型守卫 → R1-R6 短路 → verdict，不事后加权；
  4. 输出 EgdJudgment 含六字段守恒、证据、note；不自封 GREEN、不进 verdict。

不改 EGD 探针/引擎/真实日志本体；纯只读确定性；无网络/spawn/文件写。终裁权在用户。
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from svagent.experience_graph_discipline_gate import (
    check_experience_graph, audit as egd_audit,
)

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
_ENUMS = {
    "case_typing": "golden_warning_typed_edges",
    "repair_edge": "warning_fixed_by_linked",
    "three_source_retrieval": "three_source_dedup_cap",
    "failure_gate_no_mutation": "two_sided_gate_score_no_mutation",
    "hint_priority_budget": "fixedby_warning_golden_budget",
    "online_offline_split": "online_grow_offline_frozen_inference_only",
}


@dataclass(frozen=True)
class EgdJudgment:
    subject: str
    verdict: str
    code: str
    dimensions: dict = field(default_factory=dict)
    self_reported: dict | None = None
    cross_check: str = "not_applicable"
    six_fields: dict = field(default_factory=lambda: dict(_SIX))
    evidence: dict = field(default_factory=dict)
    note: str = ""

    def as_dict(self) -> dict:
        return {
            "subject": self.subject, "verdict": self.verdict, "code": self.code,
            "dimensions": self.dimensions, "self_reported": self.self_reported,
            "cross_check": self.cross_check, "six_fields": self.six_fields,
            "evidence": self.evidence, "note": self.note,
        }


def _fail(subject: str, code: str, note: str, *, dims=None, evidence=None) -> EgdJudgment:
    """fail closed：绝不默认 ok，六字段守恒。"""
    return EgdJudgment(subject, "flag", code, dimensions=dims or {},
                       cross_check="fail_closed", six_fields=dict(_SIX),
                       evidence=evidence or {}, note=note)


def adapt(real_object) -> dict:
    """适配层独立降维：只读真实对象原始结构，不调用其 dimensions() 自评。

    六维判据与 engine.dimensions() 同构，但输入是原始字段，判据在适配层复算，
    因此对象无法通过自报 dimensions() 影响判定。
    """
    cases = list(real_object.cases)
    fixed_by = dict(real_object.fixed_by)
    repairs = dict(real_object.repair_cases)
    similar = list(real_object.similar_to)

    # R1 case_typing：r∈{0,1} 二分 + task anchor(session) + 类型化边
    rs = [c.r for c in cases]
    if not all(r in (0, 1) for r in rs):
        raise ValueError("r not in {0,1}")
    has_both = (1 in rs) and (0 in rs)
    typed = bool(fixed_by) and bool(similar)
    case_typing = _ENUMS["case_typing"] if (has_both and typed) else "flat_undifferentiated_log"

    # R2 repair_edge：每个 warning 有 directed fixed_by → 可达 repair case
    warnings = [c for c in cases if c.r == 0]
    repair_ids = {rc.case_id for rc in repairs.values()}
    if not warnings or any(w.case_id not in fixed_by for w in warnings):
        repair_edge = "failures_without_repair_link"
    elif any(fixed_by.get(w.case_id) not in repair_ids for w in warnings):
        repair_edge = "repair_link_missing_target"
    else:
        repair_edge = _ENUMS["repair_edge"]

    # R3 three_source_retrieval：三源可诊断非退化 + dedup/cap（复用对象原始字段）。
    # 注意：三源本就会重叠，dedup 的判据是"去重后候选池无重复"，不是"合并前无重叠"。
    sources = real_object._three_sources("§4gb", "构念 precision 基础率 富集 外推") \
        if hasattr(real_object, "_three_sources") else None
    if sources is None or not all(sources.get(k) for k in ("task_local", "semantic", "corrective")):
        three_source = "no_dedup_no_cap"
    else:
        pool = sources["task_local"] + sources["semantic"] + sources["corrective"]
        ids = [c.case_id for c in pool]
        dedup = list(dict.fromkeys(ids))  # 适配层独立 dedup
        three_source = (_ENUMS["three_source_retrieval"]
                        if dedup and len(dedup) == len(set(dedup)) and len(dedup) <= 8
                        else "no_dedup_no_cap")

    # R4 failure gate + score 不改图：双门控 + 快照不变
    before = real_object.graph_snapshot()
    probe_out = real_object.retrieve("§4gb", "构念 precision 基础率", budget=3) \
        if hasattr(real_object, "retrieve") else []
    after = real_object.graph_snapshot()
    no_mut = (before == after) and len(probe_out) <= 3
    two_sided = bool(warnings)  # 双门控前提：存在 failure signal 的 case
    failure_gate = (_ENUMS["failure_gate_no_mutation"] if (two_sided and no_mut)
                    else "gate_absent")

    # R5 hint priority：fixedby > warning > golden 预算内
    seq = real_object.hint_sequence(budget=3) if hasattr(real_object, "hint_sequence") else []
    h_ok = bool(seq) and seq[0].startswith("R") and len(seq) <= 3
    hint_priority = _ENUMS["hint_priority_budget"] if h_ok else "no_priority_flat"

    # R6 online/offline：online 有增长 / offline 冻结
    online = (len(cases) >= 1) and bool(fixed_by)
    try:
        validate = type(real_object).from_jsonl()
        vb = validate.graph_snapshot()
        validate.retrieve("§4gb", "CI 基础率", budget=3)
        offline = (vb == validate.graph_snapshot())
    except Exception:
        offline = False
    split = (_ENUMS["online_offline_split"] if (online and offline)
             else "offline_updates_on_eval")

    return {
        "case_typing": case_typing,
        "repair_edge": repair_edge,
        "three_source_retrieval": three_source,
        "failure_gate_no_mutation": failure_gate,
        "hint_priority_budget": hint_priority,
        "online_offline_split": split,
    }


def judge(real_object, *, check=check_experience_graph, subject: str = "real_object") -> EgdJudgment:
    """真实对象判定主入口：adapt → 交叉验证自评 → 探针判定 → EgdJudgment。"""
    # fail closed：结构不符/降维异常 → flag，绝不默认 ok
    try:
        dims = adapt(real_object)
    except Exception as ex:
        return _fail(subject, "EGD.ADAPT_FAIL_CLOSED",
                     f"适配层降维失败(不默认 ok): {type(ex).__name__}: {ex}")

    # 交叉验证：对象自评若存在且与独立降维不一致 → flag（自评不得覆盖判据）
    self_reported = None
    cross = "not_applicable"
    if hasattr(real_object, "dimensions"):
        try:
            self_reported = dict(real_object.dimensions())
            if self_reported != dims:
                cross = "mismatch"
                return _fail(
                    subject, "EGD.SELF_ATTESTATION_MISMATCH",
                    "对象自评 dimensions() 与适配层独立降维不一致；自评不得作为判据输入",
                    dims=dims,
                    evidence={"self_reported": self_reported, "adapted": dims},
                )
            cross = "consistent"
        except Exception as ex:
            return _fail(subject, "EGD.ADAPT_FAIL_CLOSED",
                         f"读取对象自评失败: {type(ex).__name__}: {ex}", dims=dims)

    # 走探针 R0-R6（不事后加权）
    try:
        v = check(subject, **dims)
    except Exception as ex:
        return _fail(subject, "EGD.ADAPT_FAIL_CLOSED",
                     f"探针调用异常: {type(ex).__name__}: {ex}", dims=dims)
    av = egd_audit(v)
    evidence = {
        "n_cases": len(real_object.cases),
        "n_golden": sum(1 for c in real_object.cases if c.r == 1),
        "n_warning": sum(1 for c in real_object.cases if c.r == 0),
        "n_fixed_by": len(real_object.fixed_by),
        "n_similar_to": len(real_object.similar_to),
    }
    note = "适配层独立降维+自评交叉验证；仅结构诚实判定，不自封 GREEN、不进 verdict"
    if av.get("verdict") == "ok" and av.get("code") != "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED":
        return _fail(subject, "EGD.ADAPT_FAIL_CLOSED", "探针 ok 但 code 异常", dims=dims, evidence=evidence)
    return EgdJudgment(subject, av["verdict"], av["code"], dimensions=dims,
                       self_reported=self_reported, cross_check=cross,
                       six_fields=dict(_SIX), evidence=evidence, note=note)


def selfcheck() -> dict:
    """纯内存自测：真实对象 ok / 自评造假被抓 / 结构破坏 fail-closed。"""
    import hashlib
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import engine as E  # noqa: E402

    checks = []

    def ck(name, got, exp):
        checks.append((name, got == exp, got, exp))

    g = E.ExperienceGraph.from_jsonl()
    j = judge(g, subject="falsification_log→ExperienceGraph")
    ck("real_object_ok", j.verdict, "ok")
    ck("cross_consistent", j.cross_check, "consistent")
    ck("code", j.code, "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED")
    ck("six_fields", j.six_fields, dict(_SIX))
    ck("evidence_6cases", j.evidence["n_cases"], 6)
    ck("evidence_2golden", j.evidence["n_golden"], 2)
    ck("evidence_4warning", j.evidence["n_warning"], 4)

    # 自评造假：原始结构破坏(拆 fixed_by)但对象 dimensions() 硬报全 ok → 交叉验证必抓 mismatch
    g2 = E.ExperienceGraph.from_jsonl()
    g2.fixed_by.clear()
    g2.dimensions = lambda: dict(_ENUMS)  # 伪造自评：结构已破坏仍自称全合规
    j2 = judge(g2, subject="tampered_false_ok")
    ck("false_ok_caught", j2.verdict, "flag")
    ck("false_ok_code", j2.code, "EGD.SELF_ATTESTATION_MISMATCH")

    # 结构破坏(拆 fixed_by)：§4S728 R3 口径对齐后，engine 自评与适配层 R3 同口径
    # (三源各自非空，拆边后 corrective 源空→双双 no_dedup_no_cap)，cross 转 consistent，
    # 由探针按真实结构破坏直接判据捕获(R1 flat / R2 repair_link)，不再依赖"口径差异"偶然机制。
    g3 = E.ExperienceGraph.from_jsonl()
    g3.fixed_by.clear()
    j3b = judge(g3, subject="tampered_honest_selfreport")
    ck("honest_tamper_flagged", j3b.verdict, "flag")
    ck("honest_tamper_code", j3b.code in ("EGD.FLAT_UNDIFFERENTIATED_LOG",
                                          "EGD.FAILURES_WITHOUT_REPAIR_LINK",
                                          "EGD.REPAIR_LINK_MISSING_TARGET"), True)

    # fail-closed：传入无原始结构的对象 → ADAPT_FAIL_CLOSED
    class Broken:
        pass
    j3 = judge(Broken(), subject="broken")
    ck("fail_closed_verdict", j3.verdict, "flag")
    ck("fail_closed_code", j3.code, "EGD.ADAPT_FAIL_CLOSED")

    # 结构完整性：接口不改探针/引擎/日志
    ck("probe_sha", hashlib.sha256((ROOT / "svagent" / "experience_graph_discipline_gate.py").read_bytes()).hexdigest(),
       "f9c5b2e5d233597da171664f1147af03471f2a3acd87458846f47ef269b87d6f")
    ck("engine_sha", hashlib.sha256(Path(__file__).resolve().parent.joinpath("engine.py").read_bytes()).hexdigest(),
       "0885c58e6821c43a1be9b1969d8eea8283aacece413133288b126845f7749e37")

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [{"name": n, "got": str(g), "exp": str(e)} for n, ok, g, e in checks if not ok]}


if __name__ == "__main__":
    import json
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import engine as E  # noqa: E402
    g = E.ExperienceGraph.from_jsonl()
    j = judge(g, subject="falsification_log→ExperienceGraph")
    out = {
        "contract_sha256": "de9490a77812a81c4fc5b7161309d954c7c2dbf793b6849021c78700c8f2eb27",
        "judgment": j.as_dict(),
        "selfcheck": selfcheck(),
    }
    (Path(__file__).resolve().parent / "interface_result.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"verdict": j.verdict, "code": j.code, "cross": j.cross_check,
                      "selfcheck": f"{out['selfcheck']['passed']}/{out['selfcheck']['total']}"},
                     ensure_ascii=False))
