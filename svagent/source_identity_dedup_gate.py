"""SID — Source Identity & Deduplication 只读体检探针（本轮二次精研涌现缺口借鉴）。

一手出处（research_org_intel_20261215/，sid_prereg SHA 9f0c1c57，锁于本代码前；
主 prereg d9e69350 追加 H7 并记 relock note）：
- 本轮真实经历：用户二次请求精研 DOI:10.20944/preprints202612.0462.v1。直接取源时
  preprints.org Akamai bot-manager 拦截（landing 403 / challenge meta-refresh / curl 与
  r.jina.ai 均超时），改用网页抓取工具仅得 PARTIAL 正文（截断于 §5.3）。
- 但仓内 audit_org_intel_survey_20261213/（§4S641）已有 Akamai PoW 挑战直取完整 HTML
  （1292520B，SHA 490c0142）与 CFR 探针（cross_functional_reliability_gate.py，五维
  D1-D5 已覆盖 CMWE/质量三维/work-state三态/跨功能传播/定向演化）。
- 实测 knowledge_cycle.py --dedup 仅按 ARXIV_RE（arXiv:\\d{4}.\\d{4,5}）匹配：
  `--dedup 10.20944` 与 `--dedup preprints202612.0462` 均返回 0 命中，尽管该文献已沉淀。
  工具查不到 → 险些重复取 PARTIAL 源并重复造同构探针。

核心纪律（四判据，本仓迁移）：
  S1 源身份归一化：DOI / arXiv ID / 规范 URL / 标题指纹须归一到同一文献身份；多标识
     并存须一致，冲突或不可归一即 unresolved；
  S2 存量检索复用：精研前须检索已沉淀源（audit 目录 / knowledge_index），命中须复用，
     不得重复取源；
  S3 禁一手源降级：不得用更差的 PARTIAL/二手源替代已存在的 FULL 一手源；
  S4 禁同构探针重造：同一文献已有候选探针须判复用/融优，不得新建同构探针。

为什么是新牙（严格去重，§9h）：
- knowledge_cycle.py --dedup 是基础设施命令（仅 arXiv ID），不是可执行判据探针，
  且实测对 DOI 零命中（本轮验证）；
- evidence_acquisition_probe 判「到达正确来源但漏看所需视图」，非文献源身份去重；
- secondary_source_probe 判「二手转述保真度/数字未锚」，非同文献多标识归一与复用；
- assumption_lineage_gate / memory_provenance_honesty 判结论/记忆的溯源，非取源对象身份；
- 全仓 grep doi.org / 10.xxxx / normalize url / 同一文献 / 重复取源 于 svagent/*.py 无
  判据探针（负面断言覆盖律：本轮扫描覆盖 svagent 目录）。
本探针只判声明与结构自洽，不承诺真有去重引擎在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 SID.INVALID_INPUT；
短路取首红不事后加权；中文锚点集中 _A；六字段边界固定；flag SID_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举
_IDENTITY = frozenset({"single", "multi_consistent", "multi_conflict", "unresolvable"})
_GRADE = frozenset({"full_primary", "partial_primary", "secondary", "none"})

_A = {
    "invalid": "SID.INVALID_INPUT",
    "identity_unresolved": "SID.IDENTITY_UNRESOLVED",
    "duplicate_acquisition": "SID.DUPLICATE_ACQUISITION",
    "source_downgrade": "SID.SOURCE_DOWNGRADE",
    "isomorphic_rebuild": "SID.ISOMORPHIC_REBUILD",
    "discipline_ok": "SID.DISCIPLINE_OK",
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
    return {"subject": subject, "sid_code": code, **_boundary_fields()}


def check_identity_resolved(subject, *, identity_status: str = "single") -> dict:
    """S1：多标识须归一到同一文献身份，冲突/不可归一即失败。"""
    if type(identity_status) is not str or identity_status not in _IDENTITY:
        return _mk(subject, _A["invalid"])
    if identity_status in ("multi_conflict", "unresolvable"):
        return _mk(subject, _A["identity_unresolved"])
    return _mk(subject, _A["discipline_ok"])


def check_prior_reuse(subject, *, prior_index_checked: bool = True,
                      prior_source_found: bool = False,
                      reacquired_anyway: bool = False) -> dict:
    """S2：命中已沉淀源须复用，不得重复取源。"""
    if _bad_bool(prior_index_checked, prior_source_found, reacquired_anyway):
        return _mk(subject, _A["invalid"])
    if not prior_index_checked:
        return _mk(subject, _A["duplicate_acquisition"])
    if prior_source_found and reacquired_anyway:
        return _mk(subject, _A["duplicate_acquisition"])
    return _mk(subject, _A["discipline_ok"])


def check_no_source_downgrade(subject, *, existing_grade: str = "none",
                              acquired_grade: str = "full_primary") -> dict:
    """S3：不得用更差的 PARTIAL/二手源替代已存在的 FULL 一手源。"""
    if (type(existing_grade) is not str or type(acquired_grade) is not str
            or existing_grade not in _GRADE or acquired_grade not in _GRADE):
        return _mk(subject, _A["invalid"])
    rank = {"none": 0, "secondary": 1, "partial_primary": 2, "full_primary": 3}
    if existing_grade != "none" and rank[acquired_grade] < rank[existing_grade]:
        return _mk(subject, _A["source_downgrade"])
    return _mk(subject, _A["discipline_ok"])


def check_no_isomorphic_rebuild(subject, *, existing_probe_checked: bool = True,
                                new_probe_isomorphic: bool = False) -> dict:
    """S4：同一文献已有探针须复用/融优，不得新建同构探针。"""
    if _bad_bool(existing_probe_checked, new_probe_isomorphic):
        return _mk(subject, _A["invalid"])
    if not existing_probe_checked:
        return _mk(subject, _A["isomorphic_rebuild"])
    if new_probe_isomorphic:
        return _mk(subject, _A["isomorphic_rebuild"])
    return _mk(subject, _A["discipline_ok"])


def audit(subject, *, identity_status: str = "single",
          prior_index_checked: bool = True, prior_source_found: bool = False,
          reacquired_anyway: bool = False, existing_grade: str = "none",
          acquired_grade: str = "full_primary", existing_probe_checked: bool = True,
          new_probe_isomorphic: bool = False) -> dict:
    """四判据全过才 ok=True；短路取首红，不事后加权。"""
    steps = [
        check_identity_resolved(subject, identity_status=identity_status),
        check_prior_reuse(subject, prior_index_checked=prior_index_checked,
                          prior_source_found=prior_source_found, reacquired_anyway=reacquired_anyway),
        check_no_source_downgrade(subject, existing_grade=existing_grade,
                                  acquired_grade=acquired_grade),
        check_no_isomorphic_rebuild(subject, existing_probe_checked=existing_probe_checked,
                                    new_probe_isomorphic=new_probe_isomorphic),
    ]
    for s in steps:
        if s["sid_code"] != _A["discipline_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["sid_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "S1_conflict": check_identity_resolved("s1", identity_status="multi_conflict")["sid_code"] == _A["identity_unresolved"],
        "S1_unresolvable": check_identity_resolved("s1b", identity_status="unresolvable")["sid_code"] == _A["identity_unresolved"],
        "S1_multi_ok": check_identity_resolved("s1c", identity_status="multi_consistent")["sid_code"] == _A["discipline_ok"],
        "S1_clean": check_identity_resolved("s1d")["sid_code"] == _A["discipline_ok"],
        "S2_no_index": check_prior_reuse("s2", prior_index_checked=False)["sid_code"] == _A["duplicate_acquisition"],
        "S2_found_reacquired": check_prior_reuse("s2b", prior_source_found=True, reacquired_anyway=True)["sid_code"] == _A["duplicate_acquisition"],
        "S2_found_reused": check_prior_reuse("s2c", prior_source_found=True, reacquired_anyway=False)["sid_code"] == _A["discipline_ok"],
        "S2_clean": check_prior_reuse("s2d")["sid_code"] == _A["discipline_ok"],
        "S3_partial_over_full": check_no_source_downgrade("s3", existing_grade="full_primary", acquired_grade="partial_primary")["sid_code"] == _A["source_downgrade"],
        "S3_secondary_over_partial": check_no_source_downgrade("s3b", existing_grade="partial_primary", acquired_grade="secondary")["sid_code"] == _A["source_downgrade"],
        "S3_upgrade_ok": check_no_source_downgrade("s3c", existing_grade="partial_primary", acquired_grade="full_primary")["sid_code"] == _A["discipline_ok"],
        "S3_clean": check_no_source_downgrade("s3d")["sid_code"] == _A["discipline_ok"],
        "S4_no_check": check_no_isomorphic_rebuild("s4", existing_probe_checked=False)["sid_code"] == _A["isomorphic_rebuild"],
        "S4_rebuilt": check_no_isomorphic_rebuild("s4b", new_probe_isomorphic=True)["sid_code"] == _A["isomorphic_rebuild"],
        "S4_reused": check_no_isomorphic_rebuild("s4c", existing_probe_checked=True, new_probe_isomorphic=False)["sid_code"] == _A["discipline_ok"],
        "S4_clean": check_no_isomorphic_rebuild("s4d")["sid_code"] == _A["discipline_ok"],
        "enum_guard": check_identity_resolved("s5", identity_status="consistent")["sid_code"] == _A["invalid"],
        "grade_guard": check_no_source_downgrade("s5b", acquired_grade="FULL")["sid_code"] == _A["invalid"],
        "bool_guard": check_prior_reuse("s5c", prior_source_found="yes")["sid_code"] == _A["invalid"],
        "int_guard": check_no_isomorphic_rebuild("s5d", new_probe_isomorphic=1)["sid_code"] == _A["invalid"],
        "audit_s1_blocked": audit("s6", identity_status="multi_conflict")["ok"] is False,
        "audit_s2_blocked": audit("s6b", prior_source_found=True, reacquired_anyway=True)["ok"] is False,
        "audit_s3_blocked": audit("s6c", existing_grade="full_primary", acquired_grade="secondary")["ok"] is False,
        "audit_s4_blocked": audit("s6d", new_probe_isomorphic=True)["ok"] is False,
        "audit_first_red": audit("s6e", identity_status="multi_conflict", new_probe_isomorphic=True)["blocked_at"] == _A["identity_unresolved"],
        "audit_clean": audit("s6f")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "SID_PROBE_SCORED" if ok else "SID_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "identity_unresolved": audit("live_s1", identity_status="multi_conflict")["ok"] is False,
        "duplicate_acq": audit("live_s2", prior_source_found=True, reacquired_anyway=True)["ok"] is False,
        "downgrade": audit("live_s3", existing_grade="full_primary", acquired_grade="partial_primary")["ok"] is False,
        "isomorphic": audit("live_s4", new_probe_isomorphic=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "SID_LIVE_GREEN" if ok else "SID_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
