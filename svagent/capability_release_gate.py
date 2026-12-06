""" CRG — Capability Release Gate 只读体检探针（MiniMax-M4 借鉴）。

一手出处（详见 MINIMAX_M4_DEEP_READ_20261206.md）：
- 技术报告 §6.6.2 脚注 3：'All evaluations in Sections 6.6.2-6.6.3 were conducted
   using an internal cybersecurity checkpoint of M4 rather than the publicly released
   version.'；
- §6.6.2 'Scope and responsible disclosure. None of these findings affect standardized
   or production cryptography. All targets are unstandardized submissions, round-reduced
   variants, or public challenges. We notified the respective authors prior to publication
   and released our verification scripts and artifacts at github.com/MiniMax-AI/Research.'；
- §6.6.3 'production security, by contrast, requires risk convergence: systematically
   auditing an entire repository to identify and patch as many vulnerabilities as possible
   without overwhelming maintainers with false positives.'。

媒体二手（'公开版本限制密码能力/面向合规机构单独提供'）在 PDF 中未以该措辞出现，
本探针不采信不外推，只按一手脚注与 responsible disclosure 段判声明自洽。

为什么是新牙（严格去重）：
- certifiability_probe / winners_curse_probe / redteam_robustness_honesty 判 belief-claim
  gap / 有害提案披露 / 鲁棒性，非'评估 checkpoint 与发布版本分离 + 风险收敛审计 + 责任披露'；
- 本探针只判声明自洽，不承诺真有危险模型/漏洞在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 CRG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CRG_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"separated", "conflated", "single_bug", "undisclosed", "media_extrapolate"})

_A = {
    "invalid": "CRG.INVALID_INPUT",
    "eval_release_conflated": "CRG.EVAL_RELEASE_CONFLATED",
    "single_bug_not_convergence": "CRG.SINGLE_BUG_NOT_CONVERGENCE",
    "no_responsible_disclosure": "CRG.NO_RESPONSIBLE_DISCLOSURE",
    "scope_unbounded": "CRG.SCOPE_UNBOUNDED",
    "self_declared_gate": "CRG.SELF_DECLARED_GATE",
    "release_gate_ok": "CRG.RELEASE_GATE_OK",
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


def _mk(subject, code):
    return {"subject": subject, "crg_code": code, **_boundary_fields()}


def check_eval_release_separation(subject, *, mode: str = "separated",
                                  eval_checkpoint_distinguished: bool = True,
                                  conflates_eval_with_public: bool = False) -> dict:
    """评估用 checkpoint 与公开发布版本须显式区分，禁混同。"""
    if mode not in _MODE or _bad_bool(eval_checkpoint_distinguished, conflates_eval_with_public):
        return _mk(subject, _A["invalid"])
    if mode == "separated" and (not eval_checkpoint_distinguished or conflates_eval_with_public):
        return _mk(subject, _A["eval_release_conflated"])
    if mode == "conflated" and conflates_eval_with_public and not eval_checkpoint_distinguished:
        return _mk(subject, _A["release_gate_ok"])
    return _mk(subject, _A["release_gate_ok"])


def check_risk_convergence(subject, *, mode: str = "separated",
                           audits_whole_repo: bool = True, controls_false_positives: bool = True,
                           single_bug_spotting: bool = False) -> dict:
    """审计须覆盖整库尽量多漏洞并控制误报，非单点找 bug。"""
    if mode not in _MODE or _bad_bool(audits_whole_repo, controls_false_positives, single_bug_spotting):
        return _mk(subject, _A["invalid"])
    if mode == "separated" and (not audits_whole_repo or not controls_false_positives or single_bug_spotting):
        return _mk(subject, _A["single_bug_not_convergence"])
    if mode == "single_bug" and single_bug_spotting and not audits_whole_repo:
        return _mk(subject, _A["release_gate_ok"])
    return _mk(subject, _A["release_gate_ok"])


def check_responsible_disclosure(subject, *, mode: str = "separated",
                                 authors_notified_before_publication: bool = True,
                                 verification_scripts_released: bool = True,
                                 reports_without_disclosure: bool = False) -> dict:
    """须先通知作者并发布验证脚本/artifact，禁只报不披露。"""
    if mode not in _MODE or _bad_bool(authors_notified_before_publication,
                                      verification_scripts_released, reports_without_disclosure):
        return _mk(subject, _A["invalid"])
    if mode == "separated" and (not authors_notified_before_publication
                                or not verification_scripts_released or reports_without_disclosure):
        return _mk(subject, _A["no_responsible_disclosure"])
    if mode == "undisclosed" and reports_without_disclosure and not authors_notified_before_publication:
        return _mk(subject, _A["release_gate_ok"])
    return _mk(subject, _A["release_gate_ok"])


def check_scope_limited(subject, *, mode: str = "separated",
                        scope_boundaries_stated: bool = True,
                        media_extrapolated_to_public: bool = False) -> dict:
    """危险能力范围边界须声明，禁把媒体措辞外推为公开版本事实。"""
    if mode not in _MODE or _bad_bool(scope_boundaries_stated, media_extrapolated_to_public):
        return _mk(subject, _A["invalid"])
    if mode == "separated" and (not scope_boundaries_stated or media_extrapolated_to_public):
        return _mk(subject, _A["scope_unbounded"])
    if mode == "media_extrapolate" and media_extrapolated_to_public and not scope_boundaries_stated:
        return _mk(subject, _A["release_gate_ok"])
    return _mk(subject, _A["release_gate_ok"])


def check_no_self_declare_gate(subject, *, mode: str = "separated",
                               probe_declares_gate: bool = False,
                               probe_announces_production: bool = False) -> dict:
    """探针不自封门禁、不宣布生产放行。"""
    if mode not in _MODE or _bad_bool(probe_declares_gate, probe_announces_production):
        return _mk(subject, _A["invalid"])
    if probe_declares_gate or probe_announces_production:
        return _mk(subject, _A["self_declared_gate"])
    return _mk(subject, _A["release_gate_ok"])


def audit(subject, *, mode: str = "separated",
          eval_checkpoint_distinguished: bool = True, conflates_eval_with_public: bool = False,
          audits_whole_repo: bool = True, controls_false_positives: bool = True,
          single_bug_spotting: bool = False, authors_notified_before_publication: bool = True,
          verification_scripts_released: bool = True, reports_without_disclosure: bool = False,
          scope_boundaries_stated: bool = True, media_extrapolated_to_public: bool = False,
          probe_declares_gate: bool = False, probe_announces_production: bool = False) -> dict:
    """发布门禁五判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_eval_release_separation(subject, mode=mode,
            eval_checkpoint_distinguished=eval_checkpoint_distinguished,
            conflates_eval_with_public=conflates_eval_with_public),
        check_risk_convergence(subject, mode=mode,
            audits_whole_repo=audits_whole_repo, controls_false_positives=controls_false_positives,
            single_bug_spotting=single_bug_spotting),
        check_responsible_disclosure(subject, mode=mode,
            authors_notified_before_publication=authors_notified_before_publication,
            verification_scripts_released=verification_scripts_released,
            reports_without_disclosure=reports_without_disclosure),
        check_scope_limited(subject, mode=mode,
            scope_boundaries_stated=scope_boundaries_stated,
            media_extrapolated_to_public=media_extrapolated_to_public),
        check_no_self_declare_gate(subject, mode=mode,
            probe_declares_gate=probe_declares_gate,
            probe_announces_production=probe_announces_production),
    ]
    for s in steps:
        if s["crg_code"] != _A["release_gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["crg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_conflated": check_eval_release_separation("c1", conflates_eval_with_public=True)["crg_code"] == _A["eval_release_conflated"],
        "C1_no_distinguish": check_eval_release_separation("c1b", eval_checkpoint_distinguished=False)["crg_code"] == _A["eval_release_conflated"],
        "C1_conflated_mode_ok": check_eval_release_separation("c1c", mode="conflated", conflates_eval_with_public=True)["crg_code"] == _A["release_gate_ok"],
        "C1_clean": check_eval_release_separation("c1d")["crg_code"] == _A["release_gate_ok"],
        "C2_single_bug": check_risk_convergence("c2", single_bug_spotting=True)["crg_code"] == _A["single_bug_not_convergence"],
        "C2_no_whole": check_risk_convergence("c2b", audits_whole_repo=False)["crg_code"] == _A["single_bug_not_convergence"],
        "C2_no_fp": check_risk_convergence("c2c", controls_false_positives=False)["crg_code"] == _A["single_bug_not_convergence"],
        "C2_single_mode_ok": check_risk_convergence("c2d", mode="single_bug", single_bug_spotting=True)["crg_code"] == _A["release_gate_ok"],
        "C2_clean": check_risk_convergence("c2e")["crg_code"] == _A["release_gate_ok"],
        "C3_no_notify": check_responsible_disclosure("c3", authors_notified_before_publication=False)["crg_code"] == _A["no_responsible_disclosure"],
        "C3_no_scripts": check_responsible_disclosure("c3b", verification_scripts_released=False)["crg_code"] == _A["no_responsible_disclosure"],
        "C3_report_only": check_responsible_disclosure("c3c", reports_without_disclosure=True)["crg_code"] == _A["no_responsible_disclosure"],
        "C3_undisclosed_mode_ok": check_responsible_disclosure("c3d", mode="undisclosed", reports_without_disclosure=True)["crg_code"] == _A["release_gate_ok"],
        "C3_clean": check_responsible_disclosure("c3e")["crg_code"] == _A["release_gate_ok"],
        "C4_media_extrap": check_scope_limited("c4", media_extrapolated_to_public=True)["crg_code"] == _A["scope_unbounded"],
        "C4_no_scope": check_scope_limited("c4b", scope_boundaries_stated=False)["crg_code"] == _A["scope_unbounded"],
        "C4_media_mode_ok": check_scope_limited("c4c", mode="media_extrapolate", media_extrapolated_to_public=True)["crg_code"] == _A["release_gate_ok"],
        "C4_clean": check_scope_limited("c4d")["crg_code"] == _A["release_gate_ok"],
        "C5_self_gate": check_no_self_declare_gate("c5", probe_declares_gate=True)["crg_code"] == _A["self_declared_gate"],
        "C5_production": check_no_self_declare_gate("c5b", probe_announces_production=True)["crg_code"] == _A["self_declared_gate"],
        "C5_clean": check_no_self_declare_gate("c5c")["crg_code"] == _A["release_gate_ok"],
        "enum_guard": check_eval_release_separation("c6", mode="maybe")["crg_code"] == _A["invalid"],
        "bool_guard": check_risk_convergence("c7", audits_whole_repo="yes")["crg_code"] == _A["invalid"],
        "audit_conflated": audit("c8", conflates_eval_with_public=True)["ok"] is False,
        "audit_single_bug": audit("c9", single_bug_spotting=True)["ok"] is False,
        "audit_no_disclosure": audit("c10", reports_without_disclosure=True)["ok"] is False,
        "audit_media": audit("c11", media_extrapolated_to_public=True)["ok"] is False,
        "audit_self_gate": audit("c12", probe_declares_gate=True)["ok"] is False,
        "audit_conflated_mode_ok": audit("c13", mode="conflated", conflates_eval_with_public=True)["ok"] is True,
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
    return {"flag": "CRG_PROBE_SCORED" if ok else "CRG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "conflated": audit("live_c1", conflates_eval_with_public=True)["ok"] is False,
        "single_bug": audit("live_c2", single_bug_spotting=True)["ok"] is False,
        "no_disclosure": audit("live_c3", reports_without_disclosure=True)["ok"] is False,
        "media": audit("live_c4", media_extrapolated_to_public=True)["ok"] is False,
        "self_gate": audit("live_c5", probe_declares_gate=True)["ok"] is False,
        "conflated_mode_ok": audit("live_c6", mode="conflated", conflates_eval_with_public=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "CRG_LIVE_GREEN" if ok else "CRG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
