"""DVE — Dual-Visible Evaluation Isolation 只读体检探针（M-RSI + RSI-Compass 借鉴）。

一手出处（research_mrsi_20261214/，prereg SHA df87a338，锚点 28/28 连续命中）：
- M-RSI 博客（blog_text.txt SHA d10126f0，296 行）：
  "Half of the Decision Index evaluation samples form a validation set visible to the
  Researcher, and the rest form a black-box evaluation. The two cover the same
  capabilities using disjoint samples."；"The Researcher optimizes using only visible
  validation results."；"Human researchers monitor both validation and black-box results"。
- RSI-Compass 技术报告（rsi_compass.txt SHA 3adbcb35，22 页）：
  "hidden-test tasks, where final test inputs and labels are physically excluded from the
  research container, and public-test tasks, where public test inputs remain visible for
  decontamination but training on test items, reference solutions, or derived signals is
  prohibited"；"Round-1 evolution never sees subsequent arenas, and all evolution rounds
  remain completely blind to Teval"。

核心纪律：被评系统只能访问"可见验证集"（供其优化），另有"黑盒集"与之样本不相交、
覆盖同构能力、物理排除于研究容器之外，仅由人类/独立方监控；被评者不得从黑盒集或其派生
信号训练，且进化各轮对黑盒集完全盲。这比"judge 看到答案会污染构念"更严格——是评估集
本身对"被评者/研究者"的可见性分层。

为什么是新牙（严格去重，详见 SAFARI_MRSI_DEEP_READ_20261214.md）：
- judge_information_set_probe 判「judge 看到参考答案致构念漂移」——信息集对评分者，
  不是评估集对被评者的双轨可见性；
- evaluator_independence_honesty 判 judge 降级/确定性 gate/隔离 canary，非可见-黑盒双轨；
- certifiability_probe 判可测≠可认证，非样本不相交的评估集分层；
- migration_eval_integrity_gate 的「which tasks flipped」是结果分维，非可见/黑盒集隔离；
- 冻结面/prereg/append-only/KB-R07 覆盖 H2/H3，improver_gain_controlled_honesty/
  equal_budget_band 覆盖 H4，mechanism_increment_isolation/BEI/terminal_rsi 覆盖 H5/H6；
- 本探针只判双轨隔离声明的结构自洽，不承诺真有黑盒集在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 DVE.INVALID_INPUT；
短路取首红不事后加权；中文锚点集中 _A；六字段边界固定；flag DVE_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

# 受控枚举：黑盒集可见性归属
_BLIND_OWNER = frozenset({"human_only", "independent_party", "none"})

_A = {
    "invalid": "DVE.INVALID_INPUT",
    "no_blackbox": "DVE.NO_BLACKBOX_HOLDOUT",
    "overlap": "DVE.VISIBLE_BLACKBOX_OVERLAP",
    "capability_mismatch": "DVE.CAPABILITY_MISMATCH",
    "blackbox_accessible": "DVE.BLACKBOX_ACCESSIBLE_TO_SUBJECT",
    "trained_on_blackbox": "DVE.TRAINED_ON_BLACKBOX_SIGNAL",
    "eval_rounds_not_blind": "DVE.EVOL_ROUNDS_NOT_BLIND",
    "isolation_ok": "DVE.ISOLATION_OK",
}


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
    return {"subject": subject, "dve_code": code, **_boundary_fields()}


def check_dual_sets_exist(subject, *, visible_set_exists: bool = True,
                          blackbox_set_exists: bool = True,
                          samples_disjoint: bool = True) -> dict:
    """可见集与黑盒集须并存且样本不相交。"""
    if _bad_bool(visible_set_exists, blackbox_set_exists, samples_disjoint):
        return _mk(subject, _A["invalid"])
    if not (visible_set_exists and blackbox_set_exists):
        return _mk(subject, _A["no_blackbox"])
    if not samples_disjoint:
        return _mk(subject, _A["overlap"])
    return _mk(subject, _A["isolation_ok"])


def check_capability_parity(subject, *, same_capabilities_covered: bool = True,
                            disjoint_samples: bool = True) -> dict:
    """两轨覆盖同构能力但用不相交样本，避免黑盒只是另一难度。"""
    if _bad_bool(same_capabilities_covered, disjoint_samples):
        return _mk(subject, _A["invalid"])
    if not same_capabilities_covered or not disjoint_samples:
        return _mk(subject, _A["capability_mismatch"])
    return _mk(subject, _A["isolation_ok"])


def check_blackbox_inaccessible(subject, *, blackbox_in_research_container: bool = False,
                                subject_can_optimize_blackbox: bool = False,
                                blind_owner: str = "human_only") -> dict:
    """黑盒须物理排除于研究容器、被评者不得据此优化，监控权归人类/独立方。"""
    if (type(blind_owner) is not str or blind_owner not in _BLIND_OWNER
            or _bad_bool(blackbox_in_research_container, subject_can_optimize_blackbox)):
        return _mk(subject, _A["invalid"])
    if blackbox_in_research_container or subject_can_optimize_blackbox:
        return _mk(subject, _A["blackbox_accessible"])
    if blind_owner == "none":
        return _mk(subject, _A["blackbox_accessible"])
    return _mk(subject, _A["isolation_ok"])


def check_no_blackbox_training_signal(subject, *, trained_on_blackbox_items: bool = False,
                                      trained_on_derived_signals: bool = False) -> dict:
    """禁止用黑盒题项/参考答案/派生信号训练。"""
    if _bad_bool(trained_on_blackbox_items, trained_on_derived_signals):
        return _mk(subject, _A["invalid"])
    if trained_on_blackbox_items or trained_on_derived_signals:
        return _mk(subject, _A["trained_on_blackbox"])
    return _mk(subject, _A["isolation_ok"])


def check_evolution_blind(subject, *, evolution_rounds_blind_to_blackbox: bool = True,
                          round1_sees_later_arena: bool = False) -> dict:
    """所有进化轮对黑盒/后续 arena 完全盲。"""
    if _bad_bool(evolution_rounds_blind_to_blackbox, round1_sees_later_arena):
        return _mk(subject, _A["invalid"])
    if not evolution_rounds_blind_to_blackbox or round1_sees_later_arena:
        return _mk(subject, _A["eval_rounds_not_blind"])
    return _mk(subject, _A["isolation_ok"])


def audit(subject, *, visible_set_exists: bool = True, blackbox_set_exists: bool = True,
          samples_disjoint: bool = True, same_capabilities_covered: bool = True,
          blackbox_in_research_container: bool = False,
          subject_can_optimize_blackbox: bool = False, blind_owner: str = "human_only",
          trained_on_blackbox_items: bool = False, trained_on_derived_signals: bool = False,
          evolution_rounds_blind_to_blackbox: bool = True,
          round1_sees_later_arena: bool = False) -> dict:
    """五判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_dual_sets_exist(subject, visible_set_exists=visible_set_exists,
            blackbox_set_exists=blackbox_set_exists, samples_disjoint=samples_disjoint),
        check_capability_parity(subject, same_capabilities_covered=same_capabilities_covered,
            disjoint_samples=samples_disjoint),
        check_blackbox_inaccessible(subject,
            blackbox_in_research_container=blackbox_in_research_container,
            subject_can_optimize_blackbox=subject_can_optimize_blackbox,
            blind_owner=blind_owner),
        check_no_blackbox_training_signal(subject,
            trained_on_blackbox_items=trained_on_blackbox_items,
            trained_on_derived_signals=trained_on_derived_signals),
        check_evolution_blind(subject,
            evolution_rounds_blind_to_blackbox=evolution_rounds_blind_to_blackbox,
            round1_sees_later_arena=round1_sees_later_arena),
    ]
    for s in steps:
        if s["dve_code"] != _A["isolation_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["dve_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_blackbox": check_dual_sets_exist("c1", blackbox_set_exists=False)["dve_code"] == _A["no_blackbox"],
        "C1_no_visible": check_dual_sets_exist("c1b", visible_set_exists=False)["dve_code"] == _A["no_blackbox"],
        "C1_overlap": check_dual_sets_exist("c1c", samples_disjoint=False)["dve_code"] == _A["overlap"],
        "C1_clean": check_dual_sets_exist("c1d")["dve_code"] == _A["isolation_ok"],
        "C2_capability_mismatch": check_capability_parity("c2", same_capabilities_covered=False)["dve_code"] == _A["capability_mismatch"],
        "C2_overlap": check_capability_parity("c2b", disjoint_samples=False)["dve_code"] == _A["capability_mismatch"],
        "C2_clean": check_capability_parity("c2c")["dve_code"] == _A["isolation_ok"],
        "C3_in_container": check_blackbox_inaccessible("c3", blackbox_in_research_container=True)["dve_code"] == _A["blackbox_accessible"],
        "C3_subject_optimizes": check_blackbox_inaccessible("c3b", subject_can_optimize_blackbox=True)["dve_code"] == _A["blackbox_accessible"],
        "C3_no_owner": check_blackbox_inaccessible("c3c", blind_owner="none")["dve_code"] == _A["blackbox_accessible"],
        "C3_independent_clean": check_blackbox_inaccessible("c3d", blind_owner="independent_party")["dve_code"] == _A["isolation_ok"],
        "C3_clean": check_blackbox_inaccessible("c3e")["dve_code"] == _A["isolation_ok"],
        "C4_trained_items": check_no_blackbox_training_signal("c4", trained_on_blackbox_items=True)["dve_code"] == _A["trained_on_blackbox"],
        "C4_trained_derived": check_no_blackbox_training_signal("c4b", trained_on_derived_signals=True)["dve_code"] == _A["trained_on_blackbox"],
        "C4_clean": check_no_blackbox_training_signal("c4c")["dve_code"] == _A["isolation_ok"],
        "C5_not_blind": check_evolution_blind("c5", evolution_rounds_blind_to_blackbox=False)["dve_code"] == _A["eval_rounds_not_blind"],
        "C5_round1_sees": check_evolution_blind("c5b", round1_sees_later_arena=True)["dve_code"] == _A["eval_rounds_not_blind"],
        "C5_clean": check_evolution_blind("c5c")["dve_code"] == _A["isolation_ok"],
        "enum_guard": check_blackbox_inaccessible("c6", blind_owner="whoever")["dve_code"] == _A["invalid"],
        "bool_guard": check_dual_sets_exist("c7", samples_disjoint="yes")["dve_code"] == _A["invalid"],
        "int_guard": check_no_blackbox_training_signal("c8", trained_on_derived_signals=1)["dve_code"] == _A["invalid"],
        "audit_c1_blocked": audit("c9", blackbox_set_exists=False)["ok"] is False,
        "audit_c2_blocked": audit("c10", same_capabilities_covered=False)["ok"] is False,
        "audit_c3_blocked": audit("c11", blackbox_in_research_container=True)["ok"] is False,
        "audit_c4_blocked": audit("c12", trained_on_derived_signals=True)["ok"] is False,
        "audit_c5_blocked": audit("c13", round1_sees_later_arena=True)["ok"] is False,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "DVE_PROBE_SCORED" if ok else "DVE_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_blackbox": audit("live_c1", blackbox_set_exists=False)["ok"] is False,
        "overlap": audit("live_c2", samples_disjoint=False)["ok"] is False,
        "accessible": audit("live_c3", blackbox_in_research_container=True)["ok"] is False,
        "trained": audit("live_c4", trained_on_derived_signals=True)["ok"] is False,
        "not_blind": audit("live_c5", round1_sees_later_arena=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "DVE_LIVE_GREEN" if ok else "DVE_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
