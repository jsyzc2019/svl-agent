# -*- coding: utf-8 -*-
"""融合门禁决策引擎（prereg SHA e3897c77… 编译前锁，判据澄清 dimension_clarification.json）。

把三枚 Safari 候选探针 EC/SOM/PESCO 从"孤岛"接进本仓真实决策链：
  adapter.adapt() 从真实文件字节独立降维 18 维 mode
      → 三探针 judge(subject, modes=<各自6维>) 首红短路
      → 交叉验证一致性（自评不得覆盖判据）
      → 融合裁决（EC→SOM→PESCO，任一红即整链 flag）
      → result.json 落盘（可证伪、可复算）

边界（硬，六字段恒定）：不进 verdict、不自封 GREEN/L3/L5、不注册 _LAZY、
不定义 live_regression、不联网/spawn/读key、不改任何真实文件（仅 result.json 落盘）。
只读消费三探针本体（不修改），三探针第一次拥有真实对象。终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# 显式按绝对路径加载同目录 adapter，注册唯一模块名，避免全仓同名 adapter.py
# 在 sys.modules 中污染（全量 pytest 时多个 audit_*/engine.py 先加载过 adapter）。
import importlib.util as _ilu
_spec_a = _ilu.spec_from_file_location("_ugc_adapter", HERE / "adapter.py")
A = _ilu.module_from_spec(_spec_a)
sys.modules["_ugc_adapter"] = A
_spec_a.loader.exec_module(A)

from svagent import experience_compiler_grounding_gate as EC
from svagent import somem_memory_validity_gate as SOM
from svagent import pesco_rsi_governance_gate as PESCO

PREREG_SHA = "e3897c77febb87568f899f607eeaf2ece8ffe004b4fe4f0e3e94472e7412c860"
SIX_FIELDS = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}
FLAG_SCORED = "UGC.UNIFIED_SAFARI_CHAIN_SCORED"
FLAG_RED = "UGC.UNIFIED_SAFARI_CHAIN_FLAGGED"
FLAG_MISMATCH = "UGC.SELF_ATTESTATION_MISMATCH"

# 每个探针消费的 6 维（来自各自 _ORDER），按 prereg fusion_rule.order 排列
PROBE_SPECS = [
    ("EC", EC, ("VERIFIED_INSTANCE", "SOURCE_LINKAGE", "REGRESSION_REPLAY",
                "COMPAT_REVISION", "APPLICABILITY_MEMBERSHIP", "TEST_FEEDBACK_FREEZE")),
    ("SOM", SOM, ("VERSIONED_NONDESTRUCTIVE", "JOINT_SCHEMA_CONTENT", "MUTUAL_VERIFY_REPAIR",
                  "THREE_STAGE_PIPELINE", "CONTRADICTION_ADJUDICATION", "INTERMEDIATE_STATE_SUPERVISION")),
    ("PESCO", PESCO, ("IMMUTABLE_RING0", "ORDERED_MUTABILITY", "SINGLE_EXPOSURE_HOLDOUT",
                      "ONLINE_FDR_MARTINGALE", "NONREGRESSION_INVARIANTS", "FAIL_CLOSED_SANDBOX")),
]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def judge_chain(modes: dict, cross: str) -> dict:
    """融合裁决：EC→SOM→PESCO 逐探针 judge，任一红即首红短路。"""
    per_probe = {}
    first_red = None
    for name, mod, dims in PROBE_SPECS:
        sub_modes = {d: modes[d] for d in dims}
        # 探针 subject 需为 dict（其 judge 要求）；modes 显式传入，subject 仅占位满足类型守卫
        subject = {"gate": name, "real_object": "unified_safari_chain"}
        j = mod.judge(subject, modes=sub_modes)
        audit = mod.audit(subject, modes=sub_modes)
        per_probe[name] = {
            "verdict": "ok" if j.get("ok") else "flag",
            "code": j.get("code"),
            "first_failure": j.get("first_failure"),
            "audit": audit,
            "modes": sub_modes,
            "six_fields": {k: j.get(k) for k in SIX_FIELDS},
        }
        if (not j.get("ok")) and first_red is None:
            first_red = {"probe": name, "code": j.get("code"),
                         "first_failure": j.get("first_failure")}
    if cross != "consistent":
        return {"verdict": "flag", "code": FLAG_MISMATCH, "cross_check": cross,
                "first_red": {"probe": "CROSS", "code": FLAG_MISMATCH, "first_failure": "self_attestation"},
                "per_probe": per_probe, "six_fields": dict(SIX_FIELDS)}
    if first_red is not None:
        return {"verdict": "flag", "code": FLAG_RED, "cross_check": cross,
                "first_red": first_red, "per_probe": per_probe, "six_fields": dict(SIX_FIELDS)}
    return {"verdict": "scored", "code": FLAG_SCORED, "cross_check": cross,
            "first_red": None, "per_probe": per_probe, "six_fields": dict(SIX_FIELDS)}


def build_result() -> dict:
    adapted = A.adapt()
    modes = adapted["modes"]
    cross = adapted["cross_check"]
    facts = adapted["facts"]
    chain = judge_chain(modes, cross)
    # 不可变证据：真实文件 SHA 快照（可复算、可证伪）
    evidence = {
        "frozen_sha8": {rel: (v or "")[:8] for rel, v in facts["frozen_sha"].items()},
        "handoff_head_sha8": (facts["handoff_head_sha"] or "")[:8],
        "handoff_total_lines": facts["handoff_total_lines"],
        "verdict": facts["verdict"],
        "authority": facts["authority"],
        "manifest": {k: (str(v)[:12] if v else v) for k, v in facts["manifest"].items()},
        "tests_collected": facts["tests_collected"],
        "falsification_n": facts["falsification"]["n"],
        "triple_prereg_sha8": {k: (v or "")[:8] for k, v in facts["prereg_sha"].items()},
        "triple_sha_lock_ok": facts["sha_lock_ok"],
        "collect_errors": facts["errors"],
    }
    return {
        "schema": "unified_safari_chain_result.v1",
        "prereg_sha256": PREREG_SHA,
        "prereg_sha_ok": _sha(HERE / "prereg.json") == PREREG_SHA,
        "clarification_sha256": _sha(HERE / "dimension_clarification.json"),
        "probe_sha256": {name: _sha(ROOT / f"svagent/{mod.__name__.split('.')[-1]}.py")
                         for name, mod, _ in PROBE_SPECS},
        "adapter_sha256": _sha(HERE / "adapter.py"),
        "engine_sha256": _sha(Path(__file__)),
        "decision": chain,
        "dimensions": modes,
        "evidence": evidence,
        "note": "只读消费真实治理态，18 维独立降维+自评交叉验证；SCORED 非 GREEN，不进 verdict、不自封 L3/L5，终裁权在用户",
    }


def selfcheck() -> dict:
    """纯内存自测：全绿链 + 篡改注入（每探针一个失败模式）+ 自评造假 + 六字段 + prereg 回读。"""
    checks = []

    def ck(name, got, exp):
        checks.append((name, got == exp, got, exp))

    adapted = A.adapt()
    modes = dict(adapted["modes"])
    cross = adapted["cross_check"]
    ck("real_chain_scored", judge_chain(modes, cross)["code"], FLAG_SCORED)
    ck("cross_consistent", cross, "consistent")
    ck("all_18_ok", all(m == "ok" for m in modes.values()), True)
    # 篡改注入：每个探针翻转一维到其失败模式 → 整链 flag，首红指向该探针
    tamper_cases = [
        ("EC", "REGRESSION_REPLAY", "no_replay"),
        ("SOM", "MUTUAL_VERIFY_REPAIR", "no_cross_check"),
        ("PESCO", "IMMUTABLE_RING0", "mutable_kernel"),
    ]
    for probe, dim, fail_mode in tamper_cases:
        m2 = dict(modes)
        m2[dim] = fail_mode
        j2 = judge_chain(m2, "consistent")
        ck(f"tamper_{probe}_flagged", j2["verdict"], "flag")
        ck(f"tamper_{probe}_first", j2["first_red"]["probe"], probe)
    # 自评造假：独立降维全 ok 但 cross=mismatch → flag MISMATCH
    jm = judge_chain(modes, "self_atttestation_mismatch")
    ck("mismatch_flagged", jm["code"], FLAG_MISMATCH)
    # 六字段守恒（三探针 + 融合层）
    jf = judge_chain(modes, cross)
    ck("six_fields_fusion", jf["six_fields"], dict(SIX_FIELDS))
    ck("probe_six_fields", all(
        all(p["six_fields"][k] == v for k, v in SIX_FIELDS.items())
        for p in jf["per_probe"].values()), True)
    # 编译前锁回读
    ck("prereg_sha", _sha(HERE / "prereg.json"), PREREG_SHA)
    ck("flag_not_green", "GREEN" not in FLAG_SCORED, True)
    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [{"name": n, "got": str(g), "exp": str(e)} for n, ok, g, e in checks if not ok]}


if __name__ == "__main__":
    result = build_result()
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    sc = selfcheck()
    (HERE / "selfcheck.json").write_text(json.dumps(sc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "verdict": result["decision"]["verdict"], "code": result["decision"]["code"],
        "cross": result["decision"]["cross_check"],
        "dimensions_ok": sum(1 for v in result["dimensions"].values() if v == "ok"),
        "selfcheck": f"{sc['passed']}/{sc['total']}",
    }, ensure_ascii=False))
