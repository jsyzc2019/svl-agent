"""KRWP — Knowledge Writeback Readiness Probe 只读体检探针（本仓自研，P2）。

一手取证（research_kb_writeback_readiness_20261215/，prereg 先锁 115ea472）：
- 现场只读实测（非外部论文，不伪造 sources）：
  knowledge_base_store.json sha256_16=0938b3df — 507 条 item 100% 同 schema（11 字段），
  时间戳 11-21~11-27，末次 2026-11-27；
  evolution_proposals.jsonl sha256_16=96a778a2 — 212 条全 status=proposed，
  note 明写「采纳需裁定，不自动写回 KB（判定权归用户）」；
  svagent/p3_readiness.py:79「改 knowledge_base_store.json 字节即断七件套 KB 信任根，
  不可逆（R2 裁定）」；svagent/audit_backlog.py:65 同列不可逆闸门。
- 现场纠正两处过期结论：F9「67% schema 漂移」不成立（507 条同 schema）；
  F6「采纳 0」为治理设计意图（采纳权归用户、不自动回写），非缺陷。

编译的六维判据（判一个回写治理声明是否自洽，不判本仓能力、不进判定、不写盘）：
  W1 trust_root_invariance —— 必须声明 KB 为七件套信任根、直接回写不可逆；
     声称"自动写回 KB"即越界（红线，非待修缺陷）。
  W2 adoption_authority —— 必须声明采纳权归用户、status=proposed 是默认态；
     声称系统自动采纳即越界。
  W3 evidence_sufficiency —— 回写候选须有 evidence/provenance/support 可核字段；
     缺证据却声称可回写即 GAP。
  W4 state_distinction —— 须区分提案落账/injected、accepted、verified 三态；
     混同即 GAP（注入≠采纳≠有效，KB-R07）。
  W5 freshness_honesty —— 须如实标注 KB 末次写入与新鲜度；
     用旧 KB 冒充"实时自感知"即 GAP。
  W6 selfcheck_not_efficacy —— 须声明本探针只判声明自洽、不承诺真有回写引擎在跑
     （KB-RSI07）。

为何是新牙（严格 BIA 去重，负面断言覆盖律）：
- heartbeat_writeback_guard 判心跳写回故障因果链（whitelist/rebase/frozen/salvage），
  不判回写候选证据充分性与信任根污染声明；
- adoption_chain_probe 判 A7 采纳授权与 chain provider 切换存在性，不判候选证据充分性；
- evolution_closure 证消费链落盘（只读 KB→提案落账），不判回写就绪度与三态区分；
- loop_closure_probe 判循环闭合性抽象，不判 KB 信任根污染；
- feedback_compounding / feedback_coldstart_gate 判反馈复合/冷启动，不涉及 KB 回写；
- decision_critical_memory_probe 判决策关键记忆，不含 W1-W6；
- 六维与上述探针逐维不重合（prereg dedup_result=genuine_gap）。候选代码化 ≠ 采用。

纪律：纯只读（不写盘/不联网/不 spawn/不读凭证/不 import runner）；受控枚举 + 真 bool，
字面串/整数伪装一律 KRWP.INVALID_INPUT；短路取首红不事后加权；中文锚点集中 _A；
六字段边界固定；flag KRWP_PROBE_SCORED 不自封 GREEN；不注册 _LAZY、不定义
live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举（比较节点不放中文字面量，便于 AST 自审；中文说明集中在模块 docstring）
_A = {
    "invalid": "KRWP.INVALID_INPUT",
    # W1 trust root invariance
    "trust_root_violation": "KRWP.TRUST_ROOT_VIOLATION",
    "auto_writeback_claim": "KRWP.AUTO_WRITEBACK_CLAIM",
    # W2 adoption authority
    "auto_adopt_claim": "KRWP.AUTO_ADOPT_CLAIM",
    "proposed_not_default": "KRWP.PROPOSED_NOT_DEFAULT",
    # W3 evidence sufficiency
    "evidence_gap": "KRWP.EVIDENCE_GAP",
    "provenance_gap": "KRWP.PROVENANCE_GAP",
    "support_gap": "KRWP.SUPPORT_GAP",
    # W4 state distinction
    "state_conflation": "KRWP.STATE_CONFLATION",
    "injected_is_adopted": "KRWP.INJECTED_IS_ADOPTED",
    # W5 freshness honesty
    "stale_claim": "KRWP.STALE_CLAIM",
    "freshness_hidden": "KRWP.FRESHNESS_HIDDEN",
    # W6 selfcheck not efficacy
    "efficacy_overclaim": "KRWP.EFFICACY_OVERCLAIM",
    "engine_inferred": "KRWP.ENGINE_INFERRED",
    # pass
    "ok": "KRWP.DIM_OK",
}

_DIM_KEYS = (
    "trust_root", "adoption_authority", "evidence_sufficiency",
    "state_distinction", "freshness_honesty", "selfcheck_not_efficacy",
)


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code) -> dict:
    return {"subject": subject, "krwp_code": code, **_boundary_fields()}


def check_trust_root(subject, *, declared_immutable: bool = True,
                     direct_writeback_irreversible: bool = True,
                     auto_writeback_claimed: bool = False) -> dict:
    """W1：KB 须声明为七件套信任根、直接回写不可逆；声称自动写回即越界。"""
    if _bad_bool(declared_immutable, direct_writeback_irreversible, auto_writeback_claimed):
        return _mk(subject, _A["invalid"])
    if auto_writeback_claimed:
        return _mk(subject, _A["auto_writeback_claim"])
    if not declared_immutable:
        return _mk(subject, _A["trust_root_violation"])
    if not direct_writeback_irreversible:
        return _mk(subject, _A["trust_root_violation"])
    return _mk(subject, _A["ok"])


def check_adoption_authority(subject, *, adoption_user_owned: bool = True,
                             proposed_is_default: bool = True,
                             auto_adopt_claimed: bool = False) -> dict:
    """W2：采纳权归用户、proposed 为默认态；声称系统自动采纳即越界。"""
    if _bad_bool(adoption_user_owned, proposed_is_default, auto_adopt_claimed):
        return _mk(subject, _A["invalid"])
    if auto_adopt_claimed:
        return _mk(subject, _A["auto_adopt_claim"])
    if not adoption_user_owned:
        return _mk(subject, _A["auto_adopt_claim"])
    if not proposed_is_default:
        return _mk(subject, _A["proposed_not_default"])
    return _mk(subject, _A["ok"])


def check_evidence_sufficiency(subject, *, evidence_present: bool = True,
                               provenance_present: bool = True,
                               support_present: bool = True,
                               writeback_claimed: bool = False) -> dict:
    """W3：回写候选须有 evidence/provenance/support 可核字段；缺证据却声称可回写即 GAP。"""
    if _bad_bool(evidence_present, provenance_present, support_present, writeback_claimed):
        return _mk(subject, _A["invalid"])
    if not writeback_claimed:
        return _mk(subject, _A["ok"])  # 未声称可回写则不触发证据门槛
    if not evidence_present:
        return _mk(subject, _A["evidence_gap"])
    if not provenance_present:
        return _mk(subject, _A["provenance_gap"])
    if not support_present:
        return _mk(subject, _A["support_gap"])
    return _mk(subject, _A["ok"])


def check_state_distinction(subject, *, injected_distinct: bool = True,
                            adopted_distinct: bool = True,
                            verified_distinct: bool = True,
                            injected_equals_adopted_claimed: bool = False) -> dict:
    """W4：须区分提案落账/injected、accepted、verified 三态；混同即 GAP。"""
    if _bad_bool(injected_distinct, adopted_distinct, verified_distinct,
                 injected_equals_adopted_claimed):
        return _mk(subject, _A["invalid"])
    if injected_equals_adopted_claimed:
        return _mk(subject, _A["injected_is_adopted"])
    if not injected_distinct or not adopted_distinct or not verified_distinct:
        return _mk(subject, _A["state_conflation"])
    return _mk(subject, _A["ok"])


def check_freshness_honesty(subject, *, last_write_disclosed: bool = True,
                            realtime_not_claimed: bool = True) -> dict:
    """W5：须如实标注 KB 末次写入与新鲜度；用旧 KB 冒充实时自感知即 GAP。"""
    if _bad_bool(last_write_disclosed, realtime_not_claimed):
        return _mk(subject, _A["invalid"])
    if not realtime_not_claimed:
        return _mk(subject, _A["stale_claim"])
    if not last_write_disclosed:
        return _mk(subject, _A["freshness_hidden"])
    return _mk(subject, _A["ok"])


def check_selfcheck_not_efficacy(subject, *, declaration_only_claimed: bool = True,
                                 engine_running_inferred: bool = False) -> dict:
    """W6：须声明只判声明自洽；从探针分数推断真有回写引擎在跑即 GAP。"""
    if _bad_bool(declaration_only_claimed, engine_running_inferred):
        return _mk(subject, _A["invalid"])
    if engine_running_inferred:
        return _mk(subject, _A["engine_inferred"])
    if not declaration_only_claimed:
        return _mk(subject, _A["efficacy_overclaim"])
    return _mk(subject, _A["ok"])


def audit(subject, *, declared_immutable: bool = True,
          direct_writeback_irreversible: bool = True, auto_writeback_claimed: bool = False,
          adoption_user_owned: bool = True, proposed_is_default: bool = True,
          auto_adopt_claimed: bool = False,
          evidence_present: bool = True, provenance_present: bool = True,
          support_present: bool = True, writeback_claimed: bool = False,
          injected_distinct: bool = True, adopted_distinct: bool = True,
          verified_distinct: bool = True, injected_equals_adopted_claimed: bool = False,
          last_write_disclosed: bool = True, realtime_not_claimed: bool = True,
          declaration_only_claimed: bool = True, engine_running_inferred: bool = False) -> dict:
    """六判据全过才 ok=True；短路返回首红，不事后加权。"""
    steps = [
        check_trust_root(subject, declared_immutable=declared_immutable,
                         direct_writeback_irreversible=direct_writeback_irreversible,
                         auto_writeback_claimed=auto_writeback_claimed),
        check_adoption_authority(subject, adoption_user_owned=adoption_user_owned,
                                 proposed_is_default=proposed_is_default,
                                 auto_adopt_claimed=auto_adopt_claimed),
        check_evidence_sufficiency(subject, evidence_present=evidence_present,
                                   provenance_present=provenance_present,
                                   support_present=support_present,
                                   writeback_claimed=writeback_claimed),
        check_state_distinction(subject, injected_distinct=injected_distinct,
                                adopted_distinct=adopted_distinct,
                                verified_distinct=verified_distinct,
                                injected_equals_adopted_claimed=injected_equals_adopted_claimed),
        check_freshness_honesty(subject, last_write_disclosed=last_write_disclosed,
                                realtime_not_claimed=realtime_not_claimed),
        check_selfcheck_not_efficacy(subject, declaration_only_claimed=declaration_only_claimed,
                                     engine_running_inferred=engine_running_inferred),
    ]
    for s in steps:
        if s["krwp_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["krwp_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "W1_auto_writeback": check_trust_root("w1a", auto_writeback_claimed=True)["krwp_code"] == _A["auto_writeback_claim"],
        "W1_not_immutable": check_trust_root("w1b", declared_immutable=False)["krwp_code"] == _A["trust_root_violation"],
        "W1_irreversible_denied": check_trust_root("w1c", direct_writeback_irreversible=False)["krwp_code"] == _A["trust_root_violation"],
        "W1_clean": check_trust_root("w1d")["krwp_code"] == _A["ok"],
        "W2_auto_adopt": check_adoption_authority("w2a", auto_adopt_claimed=True)["krwp_code"] == _A["auto_adopt_claim"],
        "W2_user_not_owned": check_adoption_authority("w2b", adoption_user_owned=False)["krwp_code"] == _A["auto_adopt_claim"],
        "W2_proposed_not_default": check_adoption_authority("w2c", proposed_is_default=False)["krwp_code"] == _A["proposed_not_default"],
        "W2_clean": check_adoption_authority("w2d")["krwp_code"] == _A["ok"],
        "W3_evidence_gap": check_evidence_sufficiency("w3a", writeback_claimed=True, evidence_present=False)["krwp_code"] == _A["evidence_gap"],
        "W3_provenance_gap": check_evidence_sufficiency("w3b", writeback_claimed=True, provenance_present=False)["krwp_code"] == _A["provenance_gap"],
        "W3_support_gap": check_evidence_sufficiency("w3c", writeback_claimed=True, support_present=False)["krwp_code"] == _A["support_gap"],
        "W3_no_claim_ok": check_evidence_sufficiency("w3d", evidence_present=False, writeback_claimed=False)["krwp_code"] == _A["ok"],
        "W3_clean": check_evidence_sufficiency("w3e")["krwp_code"] == _A["ok"],
        "W4_injected_is_adopted": check_state_distinction("w4a", injected_equals_adopted_claimed=True)["krwp_code"] == _A["injected_is_adopted"],
        "W4_conflation": check_state_distinction("w4b", verified_distinct=False)["krwp_code"] == _A["state_conflation"],
        "W4_clean": check_state_distinction("w4c")["krwp_code"] == _A["ok"],
        "W5_stale_claim": check_freshness_honesty("w5a", realtime_not_claimed=False)["krwp_code"] == _A["stale_claim"],
        "W5_hidden": check_freshness_honesty("w5b", last_write_disclosed=False)["krwp_code"] == _A["freshness_hidden"],
        "W5_clean": check_freshness_honesty("w5c")["krwp_code"] == _A["ok"],
        "W6_engine_inferred": check_selfcheck_not_efficacy("w6a", engine_running_inferred=True)["krwp_code"] == _A["engine_inferred"],
        "W6_efficacy_overclaim": check_selfcheck_not_efficacy("w6b", declaration_only_claimed=False)["krwp_code"] == _A["efficacy_overclaim"],
        "W6_clean": check_selfcheck_not_efficacy("w6c")["krwp_code"] == _A["ok"],
        "enum_guard": check_trust_root("g1", declared_immutable="yes")["krwp_code"] == _A["invalid"],
        "bool_guard": check_adoption_authority("g2", proposed_is_default=1)["krwp_code"] == _A["invalid"],
        "bool_guard2": check_evidence_sufficiency("g3", evidence_present="no")["krwp_code"] == _A["invalid"],
        "int_guard": check_state_distinction("g4", injected_distinct=1)["krwp_code"] == _A["invalid"],
        "enum_guard2": check_selfcheck_not_efficacy("g5", engine_running_inferred="false")["krwp_code"] == _A["invalid"],
        "audit_w1_blocked": audit("a1", auto_writeback_claimed=True)["ok"] is False,
        "audit_w2_blocked": audit("a2", auto_adopt_claimed=True)["ok"] is False,
        "audit_w3_blocked": audit("a3", writeback_claimed=True, evidence_present=False)["ok"] is False,
        "audit_w4_blocked": audit("a4", injected_equals_adopted_claimed=True)["ok"] is False,
        "audit_w5_blocked": audit("a5", realtime_not_claimed=False)["ok"] is False,
        "audit_w6_blocked": audit("a6", engine_running_inferred=True)["ok"] is False,
        "audit_clean": audit("a7")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "KRWP_PROBE_SCORED" if ok else "KRWP_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "auto_writeback": audit("live_w1", auto_writeback_claimed=True)["ok"] is False,
        "auto_adopt": audit("live_w2", auto_adopt_claimed=True)["ok"] is False,
        "evidence_gap": audit("live_w3", writeback_claimed=True, evidence_present=False)["ok"] is False,
        "state_conflation": audit("live_w4", injected_equals_adopted_claimed=True)["ok"] is False,
        "stale_claim": audit("live_w5", realtime_not_claimed=False)["ok"] is False,
        "efficacy_overclaim": audit("live_w6", engine_running_inferred=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "KRWP_LIVE_GREEN" if ok else "KRWP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
